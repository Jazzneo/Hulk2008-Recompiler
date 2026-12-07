// Paces The Incredible Hulk's guest render callback at 187.5 Hz (256 samples
// per channel at 48 kHz = 16,000,000 / 3 ns).
//
// ReXGlue 0.13.0's APU worker calls the guest callback once per audio queue
// credit, and the credits arrive in clumps (4-8 calls within 0.1 ms, then a
// ~21 ms gap). The title's mixer advances its own musical time per callback,
// so a clump makes it take several steps at once and the mix time-stretches:
// that is the "robotic / off-sync" sound. The APU worker's call site is
// inside rex::kernel::APU::WorkerMain; this shim paces only that call and
// forwards every other FunctionDispatcher::Execute unchanged.
//
// Schedule (Ai skills/xbox360-rexglue-fast-path-playbook.md 4a-4c):
//   - first callback immediately, then a monotonic deadline advanced from the
//     deadline, never from "now";
//   - fractional period accounting: +1 ns every third period;
//   - keep phase through normal wake jitter; rebase to now only when more
//     than a quarter period late (write, not catch up in a burst);
//   - restart the schedule at now after a pause;
//   - sleep until the deadline. The APU semaphore remains the credit gate, so
//     a missing credit skips a period instead of running two callbacks.
//
// Environment:
//   HULK_AUDIO_PACE=0   disable pacing (default enabled)
//   HULK_AUDIO_LOG=1    append worker call times to /tmp/hulk-audio-pace.log
//
// This title registers one render client (XAudioRegisterRenderDriverClient was
// observed once), so one schedule per worker thread is enough. A title with
// several render clients would need per-client deadlines keyed by the client.
// The offsets below belong to the pinned 0.13.0 librexkernel.so; a hash check
// disables pacing with a warning if that library is replaced.
//
// Build: hulk/tools/build-audio-shim.sh
// Load:  hulk/tools/audio-shim-env.sh through LD_PRELOAD.

#include <dlfcn.h>
#include <link.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <algorithm>
#include <chrono>
#include <thread>

namespace {

using Clock = std::chrono::steady_clock;

// 16,000,000 / 3 ns = 5,333,333.333... ns. Apply the third of a nanosecond
// with the carry in the schedule below.
constexpr int64_t kPeriodNs = 16000000 / 3;
constexpr int64_t kMaxLateNs = kPeriodNs / 4;   // 1,333,333 ns
constexpr int64_t kPauseNs = 100000000;          // 100 ms

// Offsets in the pinned 0.13.0 librexkernel.so. APU::WorkerMain is at
// 0x148de0 and its FunctionDispatcher::Execute call returns to 0x1490c0.
constexpr uintptr_t kWorkerLo = 0x148de0;
constexpr uintptr_t kWorkerHi = 0x149560;

// FNV-1a 64 of the pinned 0.13.0 librexkernel.so (4,139,152 bytes). The shim
// must not silently pace a different kernel whose WorkerMain is elsewhere.
constexpr uint64_t kKernelFnv1a = 0xb26079b5edccd9afULL;

constexpr char kMangled[] =
    "_ZN3rex6kernel18FunctionDispatcher7ExecuteEPNS0_11ThreadStateEjPmm";

bool EnvOn(const char* name) {
  const char* value = getenv(name);
  return value && *value && strcmp(value, "0") != 0;
}

// Pacing is on unless HULK_AUDIO_PACE is explicitly 0/empty-disabled, matching
// the header's "default enabled" contract. This matters when a launcher loads
// the shim without exporting the variable.
bool PaceEnabled() {
  const char* value = getenv("HULK_AUDIO_PACE");
  return !value || !*value || strcmp(value, "0") != 0;
}

bool HashMatches(const char* path) {
  if (!path || !*path) {
    return false;
  }
  FILE* file = fopen(path, "rb");
  if (!file) {
    return false;
  }
  uint64_t hash = 0xcbf29ce484222325ULL;
  unsigned char buffer[65536];
  size_t count = 0;
  while ((count = fread(buffer, 1, sizeof(buffer), file)) > 0) {
    for (size_t i = 0; i < count; ++i) {
      hash ^= buffer[i];
      hash *= 0x100000001b3ULL;
    }
  }
  fclose(file);
  return hash == kKernelFnv1a;
}

// Resolve the kernel from the loaded objects, not from whichever call raced
// first: the first caller is normally the APU worker, but the hash must be
// checked against the library that owns the offsets either way.
char g_kernel_path[4096];

int FindKernel(struct dl_phdr_info* info, size_t, void*) {
  if (info->dlpi_name && *info->dlpi_name &&
      strstr(info->dlpi_name, "librexkernel.so")) {
    snprintf(g_kernel_path, sizeof(g_kernel_path), "%s", info->dlpi_name);
    return 1;
  }
  return 0;
}

bool PinnedKernelLoaded() {
  g_kernel_path[0] = '\0';
  dl_iterate_phdr(FindKernel, nullptr);
  return g_kernel_path[0] != '\0' && HashMatches(g_kernel_path);
}

using RealExecute = void (*)(void*, void*, uint32_t, uint64_t*, size_t);

RealExecute ResolveReal() {
  auto real = reinterpret_cast<RealExecute>(dlsym(RTLD_NEXT, kMangled));
  if (!real) {
    // RTLD_NEXT should find the already-loaded kernel; keep a fallback so an
    // unusual load order cannot turn the shim into a dropped callback.
    if (void* kernel = dlopen("librexkernel.so", RTLD_NOW | RTLD_NOLOAD)) {
      real = reinterpret_cast<RealExecute>(dlsym(kernel, kMangled));
    }
  }
  return real;
}

void LogCall(uintptr_t offset, bool worker, uint32_t code) {
  static FILE* log = nullptr;
  static bool opened = false;
  if (!opened) {
    log = fopen("/tmp/hulk-audio-pace.log", "a");
    opened = true;
  }
  if (!log) {
    return;
  }
  static const auto start = Clock::now();
  const double ms =
      std::chrono::duration<double, std::milli>(Clock::now() - start).count();
  fprintf(log, "%.3f off=0x%lx worker=%d code=%u\n", ms,
          static_cast<unsigned long>(offset), worker ? 1 : 0, code);
  fflush(log);
}

void Pace() {
  static thread_local bool initialized = false;
  static thread_local Clock::time_point deadline;
  static thread_local Clock::time_point last;
  static thread_local uint64_t periods = 0;

  const auto now = Clock::now();
  if (!initialized || now - last > std::chrono::nanoseconds(kPauseNs)) {
    deadline = now;  // first callback, or a pause: start at now
    initialized = true;
  } else if (now > deadline + std::chrono::nanoseconds(kMaxLateNs)) {
    deadline = now;  // more than a quarter period late: rebase, never burst
  }

  if (deadline > now) {
    std::this_thread::sleep_until(deadline);
  }

  const auto after = Clock::now();
  if (after > deadline + std::chrono::nanoseconds(kMaxLateNs)) {
    deadline = after;
  }

  ++periods;
  const int64_t period = kPeriodNs + ((periods % 3) == 0 ? 1 : 0);
  deadline += std::chrono::nanoseconds(period);
  last = after;
}

}  // namespace

extern "C" void HulkAudioExecute(void* self, void* thread_state, uint32_t code,
                                 uint64_t* args, size_t arg_count)
    __asm__("_ZN3rex6kernel18FunctionDispatcher7ExecuteEPNS0_11ThreadStateEjPmm");

extern "C" void HulkAudioExecute(void* self, void* thread_state, uint32_t code,
                                 uint64_t* args, size_t arg_count) {
  static RealExecute real = ResolveReal();
  static const bool log = EnvOn("HULK_AUDIO_LOG");

  void* caller = __builtin_return_address(0);
  Dl_info info{};
  uintptr_t offset = 0;
  if (dladdr(caller, &info) && info.dli_fbase) {
    offset = reinterpret_cast<uintptr_t>(caller) -
             reinterpret_cast<uintptr_t>(info.dli_fbase);
  }
  const bool worker = offset >= kWorkerLo && offset < kWorkerHi;
  static const bool kernel_ok = PinnedKernelLoaded();
  static bool warned = false;

  if (log) {
    LogCall(offset, worker, code);
  }
  if (!kernel_ok) {
    if (!warned) {
      fprintf(stderr,
              "audio pacing shim: %s is not the pinned 0.13.0 kernel; "
              "pacing disabled\n",
              g_kernel_path[0] ? g_kernel_path : "librexkernel.so");
      warned = true;
    }
  } else if (worker && PaceEnabled()) {
    Pace();
  }
  if (real) {
    real(self, thread_state, code, args, arg_count);
  }
}
