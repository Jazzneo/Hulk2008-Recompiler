#!/usr/bin/env python3
"""hulk2008 Recompiler - a one-window recompiler for The Incredible Hulk (2008).

Put ``Incredible Hulk, The (USA) (En,Fr).iso`` in ``iso/`` (or next to this
folder), or choose its folder in the window, run ``./Recompiler.sh``, and
press Recompile.  The pipeline is:

    XDVDFS extraction -> Default.xex pin check -> UKENGLISH preparation
    -> ReXGlue codegen -> native C++ build -> audio pacing shim

Only the Python standard library is used.  The GUI is a native Tk window
(``native_gui.py``), not a web page; ``--headless`` runs the same pipeline
from a terminal.

The folder deliberately ships no game data and no saves.  The ISO stays where
it is, the extracted data goes to ``work/game`` and saves/logs to
``work/user``; both are created locally on first use.
"""

from __future__ import annotations

import argparse
import datetime as _datetime
import hashlib
import json
import os
import platform
import queue
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
import traceback
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional

# Never leave a __pycache__ in the tool folder: a clone that ran --check or
# --headless must still pass `Check.sh --assembly`.
sys.dont_write_bytecode = True

from xdvdfs import ExtractionCancelled, XdvdfsError, XdvdfsVolume

APP_NAME = "hulk2008 Recompiler"

# Where each pipeline stage sits in the single 0-1 bar RecompLauncher shows.
STAGE_BANDS: dict[str, tuple[float, float]] = {
    "Checking this computer": (0.00, 0.02),
    "Reading the disc": (0.02, 0.30),
    "Verifying the disc": (0.30, 0.34),
    "Preparing the game data": (0.34, 0.38),
    "Using the extracted game data": (0.02, 0.38),
    "Generating C++ from Default.xex": (0.38, 0.46),
    "Configuring the build": (0.46, 0.50),
    "Compiling the native Linux game": (0.50, 0.96),
    "Finishing": (0.96, 1.00),
}

ISO_NAME = "Incredible Hulk, The (USA) (En,Fr).iso"
ISO_BYTES = 7_835_492_352

# The port targets one executable revision.  A different disc must be refused
# instead of producing a binary that faults later.
TITLE_ID = "534507F1"
MEDIA_ID = "347A80F6"
XEX_BYTES = 17_055_744
XEX_SHA256 = "0d99a3df3d4947d2af0c85971e9ffe894fc4aa96d115c41c8b3226f139a8d5ad"

# The prepared game tree the title asks for: 115 disc files plus the 27
# UKENGLISH links/copies.
GAME_FILES = 142
GAME_BYTES = 6_913_703_776

BYTES_PER_GIB = 1024**3
EXTRACT_SPACE = int(6.5 * BYTES_PER_GIB)
BUILD_SPACE = int(1.5 * BYTES_PER_GIB)
LOG_LINES = 3000
STATUS_LOG_LINES = 260


class RecompilerError(Exception):
    """A user-facing error (bad input, busy, not ready)."""


class JobCancelled(Exception):
    """The running job was asked to stop."""


class JobFailed(Exception):
    """A pipeline step failed; the message is safe to show in the GUI."""


class WrongInput(Exception):
    """The player's file is not the copy this build can use."""


@dataclass(frozen=True)
class Disc:
    path: Path
    bytes: int
    mtime_ns: int


def utc_now() -> str:
    return _datetime.datetime.now(_datetime.timezone.utc).isoformat(timespec="seconds")


def human_bytes(value: int) -> str:
    value = int(value)
    if value >= BYTES_PER_GIB:
        return f"{value / BYTES_PER_GIB:.2f} GiB"
    if value >= 1024**2:
        return f"{value / 1024**2:.1f} MiB"
    if value >= 1024:
        return f"{value / 1024:.1f} KiB"
    return f"{value} B"


def human_seconds(value: float) -> str:
    value = int(max(0, value))
    if value >= 3600:
        return f"{value // 3600}h {(value % 3600) // 60:02d}m"
    if value >= 60:
        return f"{value // 60}m {value % 60:02d}s"
    return f"{value}s"


def sha256_file(path: Path, chunk: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def count_tree(root: Path) -> tuple[int, int]:
    files = 0
    total = 0
    for _dirpath, _dirnames, names in os.walk(root):
        for name in names:
            try:
                info = os.stat(os.path.join(_dirpath, name))
            except OSError:
                continue
            files += 1
            total += info.st_size
    return files, total


class Recompiler:
    """Owns the workspace, the pipeline and its observable state."""

    def __init__(self, root: Path, data: Optional[Path] = None):
        self.root = root.resolve()
        # --data (or RECOMPLAUNCHER_DATA) puts everything this tool writes in one
        # folder, so a launcher can update the release folder under the game
        # without losing the extraction, the build or the saves.
        self.data = data.resolve() if data is not None else None
        self.work = self.data if self.data is not None else self.root / "work"
        self.iso_dir = self.root / "iso"
        self.settings_file = self.work / "settings.json"
        self.game = self.work / "game"
        self.build = self.work / "build"
        self.user = self.work / "user"
        self.logs = self.work / "logs"
        self.project_source = self.root / "project"
        self.project = (self.work / "project") if self.data is not None else self.project_source
        self.sdk = self.root / "sdk"
        self.lib = self.root / "lib"
        self.shim_dir = (self.work / "shim") if self.data is not None else self.lib
        self.toolchain = self.root / "toolchain" / "gcc13" / "include" / "c++" / "13"
        self.manifest = self.project / "hulk_manifest.toml"
        self.source_file = self.work / "source.json"
        self.build_file = self.work / "BUILD.json"
        self.log_file = self.logs / "recompile.log"
        self.launch_log = self.logs / "launch.log"

        self.search_path = self._tool_search_path()
        self.state = "idle"
        self.stage = "Ready."
        self.detail = ""
        self.progress: Optional[dict] = None
        self.error: Optional[str] = None
        self.running = False
        self.started: Optional[float] = None
        self.finished: Optional[float] = None
        self.selected_iso: Optional[str] = None
        self.iso_folder = self._load_iso_folder()
        self._iso_cache: Optional[tuple[float, list[Path], dict[str, str]]] = None
        self._iso_origins: dict[str, str] = {}
        self._iso_generation = 0
        self.log_lines: deque[str] = deque(maxlen=LOG_LINES)

        self._lock = threading.Lock()
        self._job_lock = threading.Lock()
        self._cancel = threading.Event()
        self._process: Optional[subprocess.Popen] = None
        self._log_handle = None
        self._play_process: Optional[subprocess.Popen] = None
        self._play_started: Optional[float] = None
        self._cache: dict[str, tuple[float, dict]] = {}
        self.progress_sink: Optional[Callable[[float, str], None]] = None
        self._stage_fraction = 0.0
        self._last_progress = -1.0
        self._last_progress_text = ""
        self._prepare_lock = None
        self._progress_band = (0.0, 1.0)

    # -- environment ---------------------------------------------------------

    @staticmethod
    def _tool_search_path() -> str:
        candidates = [
            os.environ.get("PATH", ""),
            "/home/linuxbrew/.linuxbrew/bin",
            "/usr/local/bin",
            "/usr/bin",
            "/bin",
            str(Path.home() / ".local" / "bin"),
        ]
        seen: list[str] = []
        for entry in ":".join(candidates).split(":"):
            if entry and entry not in seen:
                seen.append(entry)
        return ":".join(seen)

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["PATH"] = self.search_path
        # A shim in the caller's environment must never leak into compilers.
        env.pop("LD_PRELOAD", None)
        return env

    def which(self, name: str) -> Optional[str]:
        return shutil.which(name, path=self.search_path)

    # -- disc discovery ------------------------------------------------------

    def _load_iso_folder(self) -> Optional[Path]:
        """Read the folder chosen in a previous session, if it is still usable."""
        try:
            data = json.loads(self.settings_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        raw = data.get("iso_folder") if isinstance(data, dict) else None
        if not isinstance(raw, str) or not raw.strip():
            return None
        try:
            return Path(raw).expanduser().resolve()
        except (OSError, RuntimeError):
            return None

    def set_iso_folder(self, requested: str) -> Path:
        """Add a folder on this PC to the ISO search and remember it."""
        try:
            folder = Path(requested).expanduser().resolve()
        except (OSError, RuntimeError) as exc:
            raise RecompilerError(f"cannot use that folder: {exc}") from exc
        if not folder.is_dir():
            raise RecompilerError(f"{folder} is not a folder.")
        try:
            self._write_atomic(
                self.settings_file,
                json.dumps({"iso_folder": str(folder)}, indent=2) + "\n",
            )
        except OSError as exc:
            raise RecompilerError(f"cannot save the folder choice in work/: {exc}") from exc
        self.iso_folder = folder
        self.selected_iso = None
        self._iso_generation += 1
        self._iso_cache = None
        self._iso_origins = {}
        return folder

    def _folder_isos(self, folder: Path) -> list[Path]:
        """ISOs directly in one folder, with the pinned name first."""
        try:
            entries = sorted(folder.iterdir(), key=lambda item: item.name.lower())
        except OSError:
            return []
        result: list[Path] = []
        for entry in entries:
            try:
                if entry.is_file() and entry.suffix.lower() == ".iso":
                    result.append(entry)
            except OSError:
                continue
        result.sort(key=lambda item: (item.name != ISO_NAME, item.name.lower()))
        return result

    def scan_isos(self, force: bool = False) -> list[Path]:
        now = time.monotonic()
        generation = self._iso_generation
        cached = self._iso_cache
        if cached and not force and now - cached[0] < 2.0:
            return list(cached[1])

        found: dict[str, Path] = {}
        origins: dict[str, str] = {}

        def add(entries: list[Path], source: str) -> None:
            for entry in entries:
                try:
                    key = str(entry.resolve())
                except OSError:
                    continue
                if key not in found:
                    found[key] = entry
                    origins[key] = source

        # A folder the user chose is authoritative: if it has an ISO, that ISO
        # wins even when iso/ also holds a copy.  Within a folder the pinned
        # name is preferred; other .iso files are the fallback.
        if self.iso_folder is not None:
            add(self._folder_isos(self.iso_folder), "chosen")
        if not found:
            add(self._folder_isos(self.iso_dir), "iso")
        if not found:
            nearby = self.root.parent / ISO_NAME
            try:
                if nearby.is_file():
                    add([nearby], "nearby")
            except OSError:
                pass

        paths = list(found.values())
        # A status read that began before the folder changed must not revive
        # the old folder's list after set_iso_folder cleared it.
        if generation == self._iso_generation:
            self._iso_cache = (now, paths, origins)
            self._iso_origins = origins
        return list(paths)

    def select_iso(
        self, requested: Optional[str] = None, allow_arbitrary: bool = False, force: bool = False
    ) -> Optional[Disc]:
        # Only headless may pass a file that the scanner did not find.  The
        # window never passes a path: it asks for the current scan so a chosen
        # folder is authoritative even if an ISO was added after the last poll.
        if requested and allow_arbitrary:
            candidate = Path(requested).expanduser()
            try:
                is_file = candidate.is_file()
            except OSError:
                is_file = False
            if is_file:
                info = candidate.stat()
                return Disc(candidate.resolve(), info.st_size, info.st_mtime_ns)
        available = self.scan_isos(force=force)
        if not available:
            return None
        chosen: Optional[Path] = None
        if requested:
            try:
                wanted = Path(requested).expanduser().resolve()
            except (OSError, RuntimeError):
                wanted = None
            for entry in available:
                if wanted is not None and entry.resolve() == wanted:
                    chosen = entry
                    break
                if entry.name == requested:
                    chosen = entry
                    break
        if chosen is None:
            # scan_isos already orders by source (chosen folder first) and by
            # the pinned name within each folder.
            chosen = available[0]
        try:
            info = chosen.stat()
        except OSError:
            return None
        return Disc(chosen.resolve(), info.st_size, info.st_mtime_ns)

    @staticmethod
    def _discs_payload(paths: Iterable[Path]) -> list[Disc]:
        payload: list[Disc] = []
        for path in paths:
            try:
                info = path.stat()
            except OSError:
                continue
            payload.append(Disc(path.resolve(), info.st_size, info.st_mtime_ns))
        return payload

    def iso_folder_status(self) -> Optional[dict]:
        folder = self.iso_folder
        if folder is None:
            return None
        try:
            present = folder.is_dir()
        except OSError:
            present = False
        return {"path": str(folder), "present": present}

    @staticmethod
    def disc_label(disc: Optional[Disc]) -> Optional[dict]:
        if disc is None:
            return None
        return {
            "name": disc.path.name,
            "path": str(disc.path),
            "bytes": disc.bytes,
            "supported_name": disc.path.name == ISO_NAME,
            "expected_bytes": disc.bytes == ISO_BYTES,
            "size_label": human_bytes(disc.bytes),
        }

    # -- inspection ----------------------------------------------------------

    def _xex_status(self, force: bool = False) -> dict:
        xex = self.game / "default.xex"
        try:
            info = xex.stat()
        except OSError:
            return {"present": False, "ok": False, "bytes": 0, "sha256": None}
        key = f"xex:{info.st_size}:{info.st_mtime_ns}:{info.st_ino}"
        cached = self._cache.get(key)
        if cached and not force:
            return cached[1]
        digest = sha256_file(xex)
        result = {
            "present": True,
            "ok": info.st_size == XEX_BYTES and digest == XEX_SHA256,
            "bytes": info.st_size,
            "sha256": digest,
        }
        self._cache[key] = (time.time(), result)
        return result

    def game_status(self, force: bool = False) -> dict:
        now = time.time()
        cached = self._cache.get("game")
        if cached and not force and now - cached[0] < 2.0:
            return cached[1]
        xex = self._xex_status(force=force)
        files, total = (0, 0)
        if xex["present"]:
            files, total = count_tree(self.game)
        result = {
            "present": (self.game / "default.xex").is_file(),
            "verified": bool(
                xex["ok"] and files == GAME_FILES and total == GAME_BYTES
            ),
            "files": files,
            "bytes": total,
            "bytes_label": human_bytes(total),
            "default_xex": xex,
        }
        self._cache["game"] = (now, result)
        return result

    def build_status(self) -> dict:
        release = self.build / "Release"
        binary = release / "hulk"
        kernel = release / "librexkernel.so"
        if not binary.is_file() or not kernel.is_file():
            return {"present": False, "binary": None, "bytes": 0, "built_utc": None, "modules": 0}
        try:
            info = binary.stat()
        except OSError:
            return {"present": False, "binary": None, "bytes": 0, "built_utc": None, "modules": 0}
        modules = len(list(release.glob("*.so")))
        built = _datetime.datetime.fromtimestamp(info.st_mtime, _datetime.timezone.utc)
        record = {}
        try:
            record = json.loads(self.build_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        return {
            "present": True,
            "binary": str(binary),
            "bytes": info.st_size,
            "bytes_label": human_bytes(info.st_size),
            "built_utc": built.isoformat(timespec="seconds"),
            "modules": modules,
            "binary_sha256": record.get("binary", {}).get("sha256"),
            "build_utc": record.get("built_utc"),
        }

    def play_status(self) -> dict:
        process = self._play_process
        if process is None:
            return {"running": False, "pid": None, "exit": None, "seconds": 0}
        code = process.poll()
        seconds = 0
        if self._play_started is not None:
            seconds = time.time() - self._play_started
        return {
            "running": code is None,
            "pid": process.pid,
            "exit": code,
            "seconds": int(seconds),
        }

    def status(self) -> dict:
        discs = self.scan_isos()
        selected = self.select_iso(self.selected_iso) or (self.select_iso() if discs else None)
        game = self.game_status()
        build = self.build_status()
        play = self.play_status()
        with self._lock:
            state = self.state
            stage = self.stage
            detail = self.detail
            progress = dict(self.progress) if self.progress else None
            error = self.error
            running = self.running
            started = self.started
            finished = self.finished
            log_tail = list(self.log_lines)[-STATUS_LOG_LINES:]
        elapsed = 0.0
        if started:
            elapsed = (finished or time.time()) - started
        can_play = bool(
            game["verified"] and build["present"] and not running and not play["running"]
        )
        return {
            "app": APP_NAME,
            "folder": str(self.root),
            "state": state,
            "stage": stage,
            "detail": detail,
            "progress": progress,
            "error": error,
            "running": running,
            "elapsed": int(elapsed),
            "elapsed_label": human_seconds(elapsed),
            "iso": self.disc_label(selected),
            "iso_source": self._iso_origins.get(str(selected.path)) if selected else None,
            "iso_folder": self.iso_folder_status(),
            "isos": [self.disc_label(disc) for disc in self._discs_payload(discs)],
            "game": game,
            "build": build,
            "play": play,
            "can_play": can_play,
            "can_recompile": bool(selected and not running),
            "title_id": TITLE_ID,
            "media_id": MEDIA_ID,
            "log": "\n".join(log_tail),
        }

    # -- logging -------------------------------------------------------------

    def _log(self, line: str) -> None:
        line = line.rstrip("\r\n")
        with self._lock:
            self.log_lines.append(line)
            handle = self._log_handle
        if handle is not None:
            try:
                handle.write(line + "\n")
            except (OSError, ValueError):
                pass
        print(f"[{APP_NAME}] {line}", flush=True)

    def _stage(self, stage: str, detail: str = "") -> None:
        with self._lock:
            self.stage = stage
            self.detail = detail
            self.progress = None
        self._progress_band = STAGE_BANDS.get(stage, (0.0, 1.0))
        self._stage_fraction = 0.0
        self._log(f"==> {stage}" + (f" — {detail}" if detail else ""))
        self._emit_progress(stage)

    def _set_progress(self, value: Optional[float], label: str) -> None:
        with self._lock:
            if value is None:
                self.progress = None
            else:
                self.progress = {"value": max(0.0, min(1.0, value)), "label": label}
        if value is None:
            return
        self._stage_fraction = max(0.0, min(1.0, float(value)))
        self._emit_progress(label)

    def _emit_progress(self, text: str) -> None:
        """One `progress <0-1> <text>` line, the way RecompLauncher reads it.

        A stage reports how far it is through its own work; this maps that
        fraction into the stage's slice of the whole build, so the bar only
        moves forward.
        """
        sink = self.progress_sink
        if sink is None:
            return
        low, high = self._progress_band
        sink(low + (high - low) * self._stage_fraction, " ".join(str(text).split()))

    def _prepare_progress(self, value: float, text: str) -> None:
        text = " ".join(str(text).split())
        if not text:
            return
        if abs(value - self._last_progress) < 0.005 and text == self._last_progress_text:
            return
        self._last_progress = value
        self._last_progress_text = text
        print(f"progress {value:.2f} {text}", flush=True)

    # -- job plumbing --------------------------------------------------------

    def _open_job_log(self) -> None:
        self.logs.mkdir(parents=True, exist_ok=True)
        self._log_handle = open(self.log_file, "w", encoding="utf-8", buffering=1)

    def _close_job_log(self) -> None:
        handle = self._log_handle
        self._log_handle = None
        if handle is not None:
            try:
                handle.close()
            except OSError:
                pass

    def start_recompile(self, requested_iso: Optional[str] = None) -> dict:
        disc = self.select_iso(requested_iso, force=True)
        if disc is None:
            raise RecompilerError(
                f"No ISO found. Put {ISO_NAME} in {self.iso_dir}, put it next to "
                "this folder, or press Choose folder… in the window."
            )
        if not self._job_lock.acquire(blocking=False):
            raise RecompilerError("A recompile is already running.")
        with self._lock:
            self.state = "running"
            self.stage = "Starting"
            self.detail = ""
            self.progress = None
            self.error = None
            self.running = True
            self.started = time.time()
            self.finished = None
            self.log_lines.clear()
            self.selected_iso = str(disc.path)
        try:
            self._open_job_log()
        except OSError as exc:
            with self._lock:
                self.running = False
                self.state = "error"
                self.error = f"cannot write the build log: {exc}"
            self._job_lock.release()
            raise RecompilerError(self.error) from exc
        self._log(f"{APP_NAME} — {utc_now()}")
        self._log(f"folder: {self.root}")
        self._log(f"disc:   {disc.path} ({human_bytes(disc.bytes)})")
        threading.Thread(target=self._job_entry, args=(disc,), daemon=True).start()
        return {"iso": str(disc.path), "name": disc.path.name}

    def run_headless(self, requested_iso: Optional[str]) -> int:
        disc = self.select_iso(requested_iso, allow_arbitrary=True)
        if disc is None:
            print(
                f"error: no ISO found; put {ISO_NAME} in {self.iso_dir}, "
                "use --iso PATH, or choose a folder in the window",
                file=sys.stderr,
            )
            return 2
        if not self._job_lock.acquire(blocking=False):
            print("error: a recompile is already running", file=sys.stderr)
            return 2
        with self._lock:
            self.state = "running"
            self.stage = "Starting"
            self.detail = ""
            self.progress = None
            self.error = None
            self.running = True
            self.started = time.time()
            self.finished = None
            self.log_lines.clear()
            self.selected_iso = str(disc.path)
        try:
            self._open_job_log()
        except OSError as exc:
            self._job_lock.release()
            print(f"error: cannot write the build log: {exc}", file=sys.stderr)
            return 2
        self._log(f"{APP_NAME} — {utc_now()}")
        self._log(f"folder: {self.root}")
        self._log(f"disc:   {disc.path} ({human_bytes(disc.bytes)})")
        self._job_entry(disc)
        with self._lock:
            return 0 if self.state == "done" else 1

    def _job_entry(self, disc: Disc) -> None:
        started = time.time()
        try:
            self._job(disc)
        except JobCancelled:
            with self._lock:
                self.state = "idle"
                self.stage = "Cancelled"
                self.detail = ""
                self.progress = None
                self.error = None
            self._log("cancelled")
        except JobFailed as exc:
            with self._lock:
                self.state = "error"
                self.stage = "Failed"
                self.detail = ""
                self.progress = None
                self.error = str(exc)
            self._log(f"ERROR: {exc}")
        except Exception as exc:  # noqa: BLE001 - surfaced to the UI with a traceback
            with self._lock:
                self.state = "error"
                self.stage = "Failed"
                self.detail = ""
                self.progress = None
                self.error = f"{type(exc).__name__}: {exc}"
            self._log(f"ERROR: {type(exc).__name__}: {exc}")
            self._log(traceback.format_exc())
        finally:
            with self._lock:
                self.running = False
                self.finished = time.time()
                if self.state == "running":
                    self.state = "done"
                    self.stage = "Ready to play"
            if self.state == "done":
                self._log(f"finished in {human_seconds(time.time() - started)}")
            self._close_job_log()
            self._process = None
            try:
                self._job_lock.release()
            except RuntimeError:
                pass

    def cancel(self) -> bool:
        with self._lock:
            if not self.running:
                return False
            self._cancel.set()
        self._terminate_current()
        self._log("cancel requested")
        return True

    def _terminate_current(self) -> None:
        process = self._process
        if process is None or process.poll() is not None:
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            try:
                process.terminate()
            except OSError:
                return
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                try:
                    process.kill()
                except OSError:
                    pass
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass

    # -- pipeline ------------------------------------------------------------

    def _job(self, disc: Optional[Disc]) -> None:
        self._cancel.clear()
        self._sync_project()
        self._preflight(disc)
        if disc is not None:
            self._extract(disc)
        elif not self.game_status(force=True)["verified"]:
            raise JobFailed("no extracted game data: choose your disc image again.")
        # Only now, with the copy read and checked, is the finished marker
        # stale: a wrong or unreadable copy leaves the last build usable.
        self._forget_build()
        self._prepare_build_dir()
        self._codegen()
        self._configure()
        self._build()
        self._finish(disc)

    def _sync_project(self) -> None:
        """With --data, build from a copy of project/ inside the data folder."""
        if self.data is None:
            return
        self.project.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.project_source / "CMakeLists.txt", self.project / "CMakeLists.txt")
        # Replace src/ instead of merging it, so a file removed from the release
        # does not stay behind in an old data folder and get compiled.
        shutil.rmtree(self.project / "src", ignore_errors=True)
        shutil.copytree(self.project_source / "src", self.project / "src")
        manifest = (self.project_source / "hulk_manifest.toml").read_text(encoding="utf-8")
        roots = {
            "game_root": str(self.game),
            "file_path": str(self.game / "default.xex"),
        }
        for key, value in roots.items():
            manifest = re.sub(
                rf"(?m)^{key}\s*=.*$",
                lambda _match, line=f'{key} = "{value}"': line,
                manifest,
            )
        (self.project / "hulk_manifest.toml").write_text(manifest, encoding="utf-8")

    def _preflight(self, disc: Optional[Disc] = None) -> None:
        self._stage("Checking this computer")
        missing = [name for name in ("clang", "clang++", "cmake", "ninja") if not self.which(name)]
        if missing:
            raise JobFailed(
                "missing build tools: "
                + ", ".join(missing)
                + ". Install Clang, CMake and Ninja, or add them to PATH."
            )
        cmake = self.which("cmake")
        clangxx = self.which("clang++")
        try:
            version_text = subprocess.run(
                [cmake, "--version"], capture_output=True, text=True, env=self._env(), timeout=30
            ).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise JobFailed(f"cannot run {cmake}: {exc}") from exc
        match = re.search(r"version\s+(\d+)\.(\d+)", version_text)
        if not match or (int(match.group(1)), int(match.group(2))) < (3, 25):
            raise JobFailed("CMake 3.25 or newer is required.")
        try:
            clang_version = subprocess.run(
                [clangxx, "--version"], capture_output=True, text=True, env=self._env(), timeout=30
            ).stdout.splitlines()[0]
        except (OSError, subprocess.SubprocessError, IndexError) as exc:
            raise JobFailed(f"cannot run {clangxx}: {exc}") from exc

        for relative in ("vector", "backward", "x86_64-pc-linux-gnu/bits/c++config.h"):
            if not (self.toolchain / relative).exists():
                raise JobFailed(f"the bundled GCC 13 headers are incomplete: missing {relative}")
        rexglue = self.sdk / "bin" / "rexglue"
        if not rexglue.is_file():
            raise JobFailed(f"the ReXGlue SDK is incomplete: missing {rexglue}")
        if not os.access(rexglue, os.X_OK):
            try:
                rexglue.chmod(rexglue.stat().st_mode | stat.S_IXUSR)
            except OSError as exc:
                raise JobFailed(f"cannot restore the execute bit on {rexglue}: {exc}") from exc
        for relative in ("CMakeLists.txt", "src/main.cpp", "src/hulk_hooks.cpp", "hulk_manifest.toml"):
            if not (self.project / relative).is_file():
                raise JobFailed(f"the recompiler project is incomplete: missing project/{relative}")

        try:
            free = shutil.disk_usage(self.work if self.work.exists() else self.root).free
        except OSError as exc:
            raise JobFailed(f"cannot read free disk space: {exc}") from exc
        need = BUILD_SPACE if self.game_status(force=True)["verified"] else EXTRACT_SPACE
        if free < need:
            raise JobFailed(
                f"not enough free disk space: {human_bytes(free)} free, "
                f"{human_bytes(need)} needed for extraction and the build."
            )

        self._log(f"host:  {platform.platform()}")
        self._log(f"cmake: {cmake} ({version_text.splitlines()[0] if version_text else 'unknown'})")
        self._log(f"clang: {clangxx} ({clang_version})")
        self._log(f"ninja: {self.which('ninja')}")
        self._log(f"disk:  {human_bytes(free)} free")
        if disc is not None and disc.bytes != ISO_BYTES:
            self._log(
                f"warning: the ISO is {human_bytes(disc.bytes)}, the supported image is "
                f"{human_bytes(ISO_BYTES)}; Default.xex will decide."
            )

    def _source_matches(self, disc: Disc) -> bool:
        try:
            record = json.loads(self.source_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        iso = record.get("iso", {})
        return bool(
            iso.get("path") == str(disc.path)
            and iso.get("bytes") == disc.bytes
            and iso.get("mtime_ns") == disc.mtime_ns
            and record.get("default_xex_sha256") == XEX_SHA256
        )

    def _extract(self, disc: Disc) -> None:
        existing = self.game_status(force=True)
        if self._source_matches(disc) and existing["verified"]:
            self._stage("Using the extracted game data", "the ISO has not changed")
            self._log(
                f"game data: {existing['files']} files, {existing['bytes_label']} logical"
            )
            return

        self._stage("Reading the disc", disc.path.name)
        temporary = self.work / "game.tmp"
        if temporary.exists():
            shutil.rmtree(temporary)
        try:
            with XdvdfsVolume(disc.path) as volume:
                files = volume.files()
                total = sum(entry.size for entry in files)
                self._log(
                    f"XDVDFS: {len(files)} files, {human_bytes(total)}, "
                    f"descriptor 0x{volume.descriptor_offset:X}, data 0x{volume.partition_offset:X}"
                )
                volume.extract(
                    temporary,
                    progress=self._extract_progress,
                    cancelled=self._cancel.is_set,
                )
        except ExtractionCancelled as exc:
            if temporary.exists():
                shutil.rmtree(temporary)
            raise JobCancelled() from exc
        except (XdvdfsError, OSError) as exc:
            if temporary.exists():
                shutil.rmtree(temporary)
            raise JobFailed(f"cannot read the disc: {exc}") from exc

        self._stage("Verifying the disc")
        xex = temporary / "default.xex"
        if not xex.is_file():
            shutil.rmtree(temporary)
            raise JobFailed("the disc has no Default.xex; this is not the supported game.")
        size = xex.stat().st_size
        digest = sha256_file(xex)
        if size != XEX_BYTES or digest != XEX_SHA256:
            shutil.rmtree(temporary)
            raise JobFailed(
                "this ISO is not the supported disc. Expected The Incredible Hulk "
                f"(USA) (En,Fr), Default.xex {XEX_BYTES} bytes / {XEX_SHA256}; "
                f"found {size} bytes / {digest}."
            )
        self._log(f"Default.xex: {size} bytes, sha256 {digest}")

        self._stage("Preparing the game data")
        self._prepare_ukenglish(temporary)
        files, total = count_tree(temporary)
        if files != GAME_FILES or total != GAME_BYTES:
            shutil.rmtree(temporary)
            raise JobFailed(
                f"the extracted game data is incomplete: {files} files / {total} bytes, "
                f"expected {GAME_FILES} / {GAME_BYTES}."
            )

        if self.game.is_symlink():
            self.game.unlink()
        elif self.game.exists():
            shutil.rmtree(self.game)
        os.replace(temporary, self.game)
        self._cache.clear()
        record = {
            "iso": {
                "path": str(disc.path),
                "name": disc.path.name,
                "bytes": disc.bytes,
                "mtime_ns": disc.mtime_ns,
            },
            "default_xex_sha256": digest,
            "default_xex_bytes": size,
            "files": files,
            "bytes": total,
            "extracted_utc": utc_now(),
        }
        self._write_atomic(self.source_file, json.dumps(record, indent=2) + "\n")
        self._log(f"game data ready: {files} files, {human_bytes(total)} logical")

    def _extract_progress(self, done: int, total: int, done_bytes: int, total_bytes: int, path: str) -> None:
        fraction = done_bytes / total_bytes if total_bytes else 1.0
        self._set_progress(fraction, f"{done}/{total} files · {path}")
        if done == total:
            self._log(f"extracted {done} files, {human_bytes(done_bytes)}")

    def _prepare_ukenglish(self, game: Path) -> None:
        xenon = game / "data" / "xenon"
        if not xenon.is_dir():
            raise JobFailed("the disc has no data/xenon directory.")
        target_dir = xenon / "UKENGLISH"
        target_dir.mkdir(exist_ok=True)
        linked = copied = 0
        for child in sorted(xenon.iterdir()):
            if not child.is_file():
                continue
            target = target_dir / child.name
            if target.exists():
                continue
            try:
                os.link(child, target)
                linked += 1
            except OSError:
                shutil.copy2(child, target)
                copied += 1
        self._log(f"UKENGLISH: {linked} hard links, {copied} copies")
        if copied:
            self._log("warning: this filesystem has no hard links; the 27 English files were copied")

    def _prepare_build_dir(self) -> None:
        if self.build.exists():
            shutil.rmtree(self.build)
        if (self.project / "generated").exists():
            shutil.rmtree(self.project / "generated")
        self.build.mkdir(parents=True)

    def _configure(self) -> None:
        self._stage("Configuring the build")
        link = self._toolchain_link()
        flags = (
            "-nostdinc++ "
            f"-isystem {link} "
            f"-isystem {link}/x86_64-pc-linux-gnu "
            f"-isystem {link}/backward"
        )
        command = [
            self.which("cmake"),
            "-S",
            str(self.project),
            "-B",
            str(self.build),
            "-G",
            "Ninja Multi-Config",
            f"-DCMAKE_C_COMPILER={self.which('clang')}",
            f"-DCMAKE_CXX_COMPILER={self.which('clang++')}",
            f"-DCMAKE_PREFIX_PATH={self.sdk}",
            "-DCMAKE_CONFIGURATION_TYPES=Release",
            f"-DCMAKE_CXX_FLAGS={flags}",
        ]
        self._log(f"toolchain link: {link} -> {self.toolchain}")
        self._run(command, cwd=self.project)

    def _toolchain_link(self) -> Path:
        base = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
        if " " in str(base) or not os.access(base, os.W_OK):
            base = Path("/tmp")
        link = base / "hulk2008-recompiler-gcc13"
        try:
            if link.is_symlink() or link.is_file():
                link.unlink()
            elif link.exists():
                shutil.rmtree(link)
            link.symlink_to(self.toolchain)
        except OSError as exc:
            raise JobFailed(f"cannot link the GCC 13 headers into {base}: {exc}") from exc
        return link

    def _codegen(self) -> None:
        self._stage("Generating C++ from Default.xex")
        generated = self.project / "generated"
        command = [
            str(self.sdk / "bin" / "rexglue"),
            "codegen",
            str(self.manifest),
            "--depfile",
            str(self.build / "hulk_codegen.d"),
        ]
        self._run(command, cwd=self.project)
        sources = generated / "default" / "sources.cmake"
        if not sources.is_file():
            raise JobFailed("ReXGlue codegen finished without writing sources.cmake.")
        cpp_files = len(list(generated.rglob("*.cpp")))
        if cpp_files < 100:
            raise JobFailed(f"ReXGlue codegen produced only {cpp_files} C++ files.")
        self._log(f"codegen: {cpp_files} C++ files in {generated}")

    def _build(self) -> None:
        self._stage("Compiling the native Linux game")
        jobs = os.cpu_count() or 4
        command = [
            self.which("cmake"),
            "--build",
            str(self.build),
            "--config",
            "Release",
            "--parallel",
            str(jobs),
        ]
        self._run(command, cwd=self.project, progress=self._build_progress)
        binary = self.build / "Release" / "hulk"
        if not binary.is_file():
            raise JobFailed("the build finished but work/build/Release/hulk is missing.")
        if not (self.build / "Release" / "librexkernel.so").is_file():
            raise JobFailed("the build finished but the ReXGlue modules are missing.")
        self._log(f"binary: {binary} ({human_bytes(binary.stat().st_size)})")

    def _build_progress(self, line: str) -> None:
        match = re.search(r"\[(\d+)/(\d+)\]", line)
        if match:
            done, total = int(match.group(1)), int(match.group(2))
            # CMake's own one- or two-step helper targets are not build steps.
            if total >= 10:
                self._set_progress(done / total, f"{done} / {total} build steps")

    def _finish(self, disc: Optional[Disc] = None) -> None:
        self._stage("Finishing")
        self._build_audio_shim()
        release = self.build / "Release"
        binary = release / "hulk"
        modules = sorted(path.name for path in release.glob("*.so"))
        game = self.game_status(force=True)
        record = {
            "built_utc": utc_now(),
            "sdk": "ReXGlue 0.13.0",
            "title_id": TITLE_ID,
            "media_id": MEDIA_ID,
            "iso": self._iso_record(disc),
            "game": {
                "files": game["files"],
                "bytes": game["bytes"],
                "default_xex_sha256": game["default_xex"]["sha256"],
            },
            "binary": {
                "path": str(binary),
                "bytes": binary.stat().st_size,
                "sha256": sha256_file(binary),
            },
            "modules": modules,
            "codegen": {
                "path": str(self.project / "generated"),
                "cpp_files": len(list((self.project / "generated").rglob("*.cpp"))),
            },
        }
        self._write_atomic(self.build_file, json.dumps(record, indent=2) + "\n")
        with self._lock:
            self.state = "done"
            self.stage = "Ready to play"
            self.detail = ""
            self.progress = None
        self._log(f"module count: {len(modules)}")
        self._log("ready: press Play to launch the game")

    def _iso_record(self, disc: Optional[Disc]) -> dict:
        if disc is not None:
            return {"path": str(disc.path), "name": disc.path.name, "bytes": disc.bytes}
        try:
            record = json.loads(self.source_file.read_text(encoding="utf-8"))
            iso = record.get("iso")
        except (OSError, ValueError):
            iso = None
        return iso if isinstance(iso, dict) else {}

    def _build_audio_shim(self) -> None:
        source = self.lib / "audio_callback_dispatch_shim.cpp"
        self.shim_dir.mkdir(parents=True, exist_ok=True)
        output = self.shim_dir / "libaudio_callback_pacing.so"
        clangxx = self.which("clang++")
        if not source.is_file() or not clangxx:
            if not output.is_file():
                self._log("warning: no audio pacing shim; the game will run unpaced")
            return
        command = [
            clangxx,
            "-shared",
            "-fPIC",
            "-O2",
            "-std=c++20",
            "-Wall",
            "-Wextra",
            "-o",
            str(output),
            str(source),
            "-ldl",
        ]
        try:
            self._run(command, cwd=self.lib)
            self._log(f"audio shim: {output}")
        except JobFailed as exc:
            if output.is_file():
                self._log(f"warning: shim rebuild failed; keeping the bundled copy ({exc})")
            else:
                self._log(f"warning: shim build failed; audio will be unpaced ({exc})")

    def _run(
        self,
        command: Iterable[str],
        cwd: Path,
        progress=None,
    ) -> None:
        if self._cancel.is_set():
            raise JobCancelled()
        argv = [str(part) for part in command]
        self._log("$ " + " ".join(argv))
        try:
            process = subprocess.Popen(
                argv,
                cwd=str(cwd),
                env=self._env(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                start_new_session=True,
            )
        except OSError as exc:
            raise JobFailed(f"cannot start {argv[0]}: {exc}") from exc
        self._process = process
        output: queue.Queue[Optional[str]] = queue.Queue()

        def reader() -> None:
            try:
                assert process.stdout is not None
                for line in process.stdout:
                    output.put(line)
            finally:
                output.put(None)

        threading.Thread(target=reader, daemon=True).start()
        while True:
            try:
                line = output.get(timeout=0.2)
            except queue.Empty:
                if self._cancel.is_set():
                    self._terminate_current()
                continue
            if line is None:
                break
            message = line.rstrip("\r\n")
            if message:
                self._log(message)
                if progress is not None:
                    progress(message)
        code = process.wait()
        self._process = None
        if self._cancel.is_set():
            raise JobCancelled()
        if code != 0:
            raise JobFailed(f"{Path(argv[0]).name} failed (exit {code}); see the build log.")

    def _write_atomic(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, path)

    # -- playing -------------------------------------------------------------

    def start_play(self) -> dict:
        if self.running:
            raise RecompilerError("Wait for the recompile to finish.")
        if self.play_status()["running"]:
            raise RecompilerError("The game is already running.")
        if not self.game_status()["verified"]:
            raise RecompilerError("Recompile the game first.")
        binary = self.build / "Release" / "hulk"
        if not binary.is_file():
            raise RecompilerError("The game binary is missing; recompile first.")
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            raise RecompilerError("No graphical session (DISPLAY/WAYLAND_DISPLAY is not set).")
        self.logs.mkdir(parents=True, exist_ok=True)
        play_log = self.logs / "play.log"
        handle = open(play_log, "ab", buffering=0)
        try:
            process = subprocess.Popen(
                ["bash", str(self.root / "Play.sh")],
                cwd=str(self.root),
                env=self._play_env(),
                stdin=subprocess.DEVNULL,
                stdout=handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except OSError as exc:
            handle.close()
            raise RecompilerError(f"cannot launch the game: {exc}") from exc
        self._play_process = process
        self._play_started = time.time()
        self._log(f"launched game: pid {process.pid}; log {self.launch_log}")
        return {"pid": process.pid}

    def _play_env(self) -> dict[str, str]:
        """Play.sh reads these, so the game starts from this build and data folder."""
        env = os.environ.copy()
        if self.data is not None:
            # Without --data Play.sh keeps its work/ defaults, exactly as before.
            env["HULK_WORK"] = str(self.work)
            env["HULK_SHIM"] = str(self.shim_dir / "libaudio_callback_pacing.so")
            env["HULK_CACHE_ROOT"] = str(self.work / "cache")
        return env

    def _launch_problem(self) -> Optional[str]:
        if self.running:
            return "a recompile is still running"
        if not self.game_status(force=True)["verified"]:
            return "the extracted game data is missing; set the game up again"
        if not (self.build / "Release" / "hulk").is_file():
            return "the game is not built yet; run the setup first"
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            return "no graphical session (DISPLAY/WAYLAND_DISPLAY is not set)"
        return None

    def play(self, foreground: bool = True) -> int:
        """Start the built game; in the foreground this process becomes it."""
        error = self._launch_problem()
        if error is not None:
            print(f"error: {error}", file=sys.stderr)
            return 2
        self.logs.mkdir(parents=True, exist_ok=True)
        command = ["bash", str(self.root / "Play.sh")]
        env = self._play_env()
        if foreground:
            os.chdir(self.root)
            os.execvpe("bash", command, env)
        try:
            process = subprocess.Popen(
                command,
                cwd=str(self.root),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as exc:
            print(f"error: cannot launch the game: {exc}", file=sys.stderr)
            return 2
        print(f"started the game: pid {process.pid}", flush=True)
        return 0

    # -- RecompLauncher ------------------------------------------------------

    def _release_environment(self) -> str:
        """The SDK, its headers and the pinned disc, without the assembly time
        (a release that only changes docs must not force a rebuild)."""
        try:
            info = json.loads((self.root / "BUILD-INFO.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "dev"
        sdk = str(info.get("sdk", {}).get("archive_sha256", ""))
        headers = str(info.get("toolchain", {}).get("header_bytes", ""))
        if not sdk:
            return "dev"
        return f"{sdk[:12]}|{headers}"

    def release_version(self) -> str:
        """A stamp of what a build was made from; new code or a new SDK changes it.

        The digest covers the files that shape the binary, so a release that
        changed the pipeline rebuilds even when its metadata moved too.
        """
        shipping = [
            self.root / "Recompiler.py",
            self.root / "Play.sh",
            self.lib / "launch-args.sh",
            self.lib / "audio_callback_dispatch_shim.cpp",
            self.project_source / "CMakeLists.txt",
            self.project_source / "hulk_manifest.toml",
        ]
        shipping += sorted((self.project_source / "src").glob("**/*"))
        digest = hashlib.sha256()
        for path in sorted(shipping, key=str):
            if not path.is_file():
                continue
            digest.update(path.relative_to(self.root).as_posix().encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
        return f"{TITLE_ID}|{self._release_environment()}|{digest.hexdigest()[:16]}"

    def built_version(self) -> Optional[str]:
        try:
            return (self.work / ".built-version").read_text(encoding="utf-8").strip()
        except OSError:
            return None

    def _prepare_disc(self, requested_game: Optional[str]) -> Optional[Disc]:
        """The copy to build from, or None when the kept copy is enough."""
        if not requested_game:
            if self.game_status(force=True)["verified"]:
                return None
            raise WrongInput("Choose your Xbox 360 disc image (.iso) again.")
        path = Path(requested_game).expanduser()
        try:
            info = path.stat()
        except OSError as exc:
            raise WrongInput(f"That file is not there: {path}") from exc
        if not stat.S_ISREG(info.st_mode):
            raise WrongInput(f"That is not a file: {path}")
        return Disc(path=path.resolve(), bytes=info.st_size, mtime_ns=info.st_mtime_ns)

    def _build_is_current(self, disc: Optional[Disc]) -> bool:
        """True when this build came from this release and this copy."""
        if not (self.build / "Release" / "hulk").is_file():
            return False
        if self.built_version() != self.release_version():
            return False
        if not self.game_status(force=True)["verified"]:
            return False
        return disc is None or self._source_matches(disc)

    def _forget_build(self) -> None:
        """Drop the finished marker once the copy is checked, before the build
        writes, so a cut-short build never looks finished."""
        try:
            (self.work / ".built-version").unlink()
        except OSError:
            pass

    def _clear_leftovers(self) -> None:
        """Remove what a cancelled run left behind; no lock survives a kill."""
        leftover = self.work / "game.tmp"
        if leftover.exists():
            shutil.rmtree(leftover, ignore_errors=True)

    def _lock_data(self):
        """One setup step per data folder; False when another one holds it."""
        try:
            import fcntl
        except ImportError:
            return None
        self.work.mkdir(parents=True, exist_ok=True)
        handle = open(self.work / ".prepare.lock", "w")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        return handle

    def prepare(self, requested_game: Optional[str]) -> int:
        """Windowless build for RecompLauncher: progress lines, 0 when ready."""
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, ValueError):
                pass
        self.progress_sink = self._prepare_progress
        try:
            self._prepare_lock = self._lock_data()
        except OSError as exc:
            print(f"error: cannot write in the data folder: {exc}", flush=True)
            return 1
        if self._prepare_lock is False:
            print("error: another setup is already running in this data folder", flush=True)
            return 1
        wanted = self.release_version()
        try:
            disc = self._prepare_disc(requested_game)
        except WrongInput as exc:
            print(f"wrong-input game {exc}", flush=True)
            return 2
        if self._build_is_current(disc):
            print("progress 1 Already built", flush=True)
            return 0
        self._clear_leftovers()

        try:
            self._open_job_log()
        except OSError as exc:
            print(f"error: cannot write the build log: {exc}", flush=True)
            return 1
        started = time.time()
        self._log(f"{APP_NAME} prepare — {utc_now()}")
        self._log(f"folder: {self.root}")
        self._log(f"data:   {self.work}")
        try:
            self._job(disc)
        except JobCancelled:
            print("error: cancelled", flush=True)
            return 130
        except JobFailed as exc:
            message = str(exc)
            hints = ("not the supported disc", "no Default.xex", "cannot read the disc")
            if any(hint in message for hint in hints):
                print(f"wrong-input game {message}", flush=True)
            else:
                print(f"error: {message}", flush=True)
            return 1
        except Exception as exc:  # noqa: BLE001 - the launcher shows the last lines
            self._log(traceback.format_exc())
            print(f"error: {type(exc).__name__}: {exc}", flush=True)
            return 1
        finally:
            self._close_job_log()
        try:
            self._write_atomic(self.work / ".built-version", wanted + "\n")
        except OSError as exc:
            print(f"error: cannot record the finished build: {exc}", flush=True)
            return 1
        print(f"progress 1 Ready in {human_seconds(time.time() - started)}", flush=True)
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME}: extract, recompile and play The Incredible Hulk (2008)."
    )
    parser.add_argument("--headless", action="store_true", help="run the pipeline in this terminal")
    parser.add_argument("--iso", help="ISO path (headless)")
    parser.add_argument("--check", action="store_true", help="print the current status as JSON and exit")
    parser.add_argument("--data", help="folder for the extracted game, build, saves and logs")
    parser.add_argument("--game", help="the player's disc image; the same as --iso")
    parser.add_argument("--prepare", action="store_true", help="windowless build for RecompLauncher")
    parser.add_argument("--play", action="store_true", help="start the built game")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(__file__).resolve().parent
    data = args.data or os.environ.get("RECOMPLAUNCHER_DATA") or None
    app = Recompiler(root, Path(data) if data else None)

    if args.prepare:
        return app.prepare(args.game or args.iso)
    if args.play:
        return app.play()
    if args.check:
        print(json.dumps(app.status(), indent=2))
        return 0
    if args.headless:
        return app.run_headless(args.iso or args.game)

    try:
        from native_gui import run
    except ImportError as exc:
        print(f"error: the native GUI needs Python with tkinter ({exc}).", file=sys.stderr)
        print("Install python3-tk, or run ./Recompiler.sh --headless.", file=sys.stderr)
        return 2
    return run(app)


if __name__ == "__main__":
    raise SystemExit(main())
