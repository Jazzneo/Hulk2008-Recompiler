#!/usr/bin/env bash
# Prove this Recompiler folder on the machine it is run on.
#
#   bash Check.sh              # files, toolchain, SDK, GUI, host libraries
#   bash Check.sh --assembly   # also prove no game data/ISO/saves were bundled
#
# It does not start the game and does not build it.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="${1:-}"
if [[ -n "$MODE" && "$MODE" != "--assembly" && "$MODE" != "--clean" ]]; then
  printf 'usage: bash Check.sh [--assembly]\n' >&2
  exit 2
fi

for directory in /home/linuxbrew/.linuxbrew/bin /usr/local/bin "$HOME/.local/bin"; do
  if [[ -d "$directory" ]]; then
    PATH="$directory:$PATH"
  fi
done
export PATH

FAILS=0
ok() { printf 'ok   %s\n' "$*"; }
bad() {
  printf 'FAIL %s\n' "$*"
  FAILS=$((FAILS + 1))
}
note() { printf 'note %s\n' "$*"; }

shopt -s nullglob

echo "hulk2008 Recompiler - folder check"
echo "folder: $HERE"
echo "host:   $(uname -s) $(uname -m) / $(getconf GNU_LIBC_VERSION 2>/dev/null || echo 'glibc unknown')"
echo

echo "== files the GUI needs =="
required=(
  Recompiler.py
  native_gui.py
  xdvdfs.py
  Recompiler.sh
  Play.sh
  README.md
  PROVENANCE.md
  BUILD-INFO.json
  VALIDATION.json
  recomplauncher.json
  LICENSE
  THIRD-PARTY-NOTICES.md
  lib/launch-args.sh
  lib/audio_callback_dispatch_shim.cpp
  lib/libaudio_callback_pacing.so
  project/CMakeLists.txt
  project/src/main.cpp
  project/src/hulk_hooks.cpp
  project/hulk_manifest.toml
  toolchain/gcc13/include/c++/13/vector
  toolchain/gcc13/include/c++/13/backward
  toolchain/gcc13/include/c++/13/x86_64-pc-linux-gnu/bits/c++config.h
  sdk/bin/rexglue
  sdk/lib/cmake/rexglue/rexglueConfig.cmake
  sdk/licenses/LICENSE
  iso/README.txt
)
for relative in "${required[@]}"; do
  if [[ -e "$HERE/$relative" ]]; then
    ok "file $relative"
  else
    bad "missing $relative"
  fi
done

echo
echo "== Python sources parse =="
if command -v python3 >/dev/null 2>&1; then
  if python3 - "$HERE/Recompiler.py" "$HERE/native_gui.py" "$HERE/xdvdfs.py" <<'PY'
import sys
for path in sys.argv[1:]:
    with open(path, "rb") as handle:
        compile(handle.read(), path, "exec")
print("all modules parse")
PY
  then
    ok "Recompiler.py, native_gui.py and xdvdfs.py compile"
  else
    bad "a Python module did not compile"
  fi
else
  bad "python3 is missing"
fi

echo
echo "== build tools =="
for tool in clang clang++ cmake ninja python3; do
  if path="$(command -v "$tool" 2>/dev/null)"; then
    ok "$tool: $path"
  else
    bad "$tool is missing from PATH"
  fi
done
if command -v cmake >/dev/null 2>&1; then
  CMAKE_VERSION="$(cmake --version 2>/dev/null | head -n 1)"
  if [[ "$CMAKE_VERSION" =~ version[[:space:]]+([0-9]+)\.([0-9]+) ]] &&
     { ((BASH_REMATCH[1] > 3)) || ((BASH_REMATCH[1] == 3 && BASH_REMATCH[2] >= 25)); }; then
    ok "$CMAKE_VERSION"
  else
    bad "CMake 3.25 or newer is required ($CMAKE_VERSION)"
  fi
fi
if command -v clang++ >/dev/null 2>&1; then
  ok "$(clang++ --version 2>/dev/null | head -n 1)"
fi

echo
echo "== ReXGlue SDK =="
REX="$HERE/sdk/bin/rexglue"
if [[ -f "$REX" ]]; then
  if [[ ! -x "$REX" ]]; then
    chmod u+x "$REX" 2>/dev/null || true
  fi
  if SDK_VERSION="$("$REX" --version 2>&1 | head -n 1)" && [[ "$SDK_VERSION" == *0.13.0* ]]; then
    ok "rexglue: $SDK_VERSION"
  else
    bad "cannot read the SDK version from $REX"
  fi
else
  bad "missing $REX"
fi

echo
echo "== project manifest =="
if grep -q 'game_root = "../work/game"' "$HERE/project/hulk_manifest.toml" 2>/dev/null; then
  ok "game_root points at work/game"
else
  bad "project/hulk_manifest.toml does not point at ../work/game"
fi
if grep -q 'file_path = "../work/game/default.xex"' "$HERE/project/hulk_manifest.toml" 2>/dev/null; then
  ok "entrypoint points at work/game/default.xex"
else
  bad "project/hulk_manifest.toml does not point at the extracted Default.xex"
fi

echo
echo "== metadata =="
if command -v python3 >/dev/null 2>&1; then
  if python3 - "$HERE/BUILD-INFO.json" "$HERE/VALIDATION.json" <<'PY'
import json
import sys

info = json.load(open(sys.argv[1], encoding="utf-8"))
validation = json.load(open(sys.argv[2], encoding="utf-8"))
contents = info.get("contents", {})
assert contents.get("bundled_game_data") is False, "game data is marked as bundled"
assert contents.get("bundled_saves") is False, "saves are marked as bundled"
assert contents.get("bundled_iso") is False, "the ISO is marked as bundled"
assert validation.get("package") == "hulk2008 Recompiler", "wrong validation package"
print("BUILD-INFO.json and VALIDATION.json parse; no bundled data")
PY
  then
    ok "BUILD-INFO.json / VALIDATION.json parse and declare no bundled data"
  else
    bad "BUILD-INFO.json or VALIDATION.json is invalid"
  fi
else
  bad "python3 is missing; cannot parse the metadata"
fi

echo
echo "== licenses =="
if [[ -f "$HERE/LICENSE" ]] && grep -q '^MIT License' "$HERE/LICENSE"; then
  ok "LICENSE is the MIT license"
else
  bad "LICENSE is missing or is not the MIT license"
fi
if [[ -f "$HERE/THIRD-PARTY-NOTICES.md" ]] &&
   grep -q 'BSD-3-Clause' "$HERE/THIRD-PARTY-NOTICES.md" &&
   grep -q 'GPL-2.0-or-later' "$HERE/THIRD-PARTY-NOTICES.md"; then
  ok "third-party notices name the SDK runtime (BSD-3) and tool (GPL) licenses"
else
  bad "THIRD-PARTY-NOTICES.md is missing or does not name the SDK licenses"
fi
if grep -q 'Redistribution and use in source and binary forms' "$HERE/licenses/sdk/LICENSE" 2>/dev/null &&
   grep -q 'GNU GENERAL PUBLIC LICENSE' "$HERE/licenses/sdk/rexglue-COPYING.txt" 2>/dev/null; then
  ok "the bundled BSD-3 and GPL-2 texts are the right ones"
else
  bad "licenses/sdk/LICENSE or rexglue-COPYING.txt is missing or unexpected"
fi
for license_dir in licenses/sdk licenses/gcc; do
  if [[ -d "$HERE/$license_dir" ]]; then
    ok "$license_dir is shipped"
  else
    bad "$license_dir is missing"
  fi
done

echo
echo "== RecompLauncher file =="
if [[ -f "$HERE/recomplauncher.json" ]]; then
  if python3 - "$HERE" <<'PY'
import json
import os
import sys

here = sys.argv[1]
app = json.load(open(os.path.join(here, "recomplauncher.json"), encoding="utf-8"))
assert app.get("format") == 1, "format must be 1"
assert app.get("repo") == "Jazzneo/Hulk2008-Recompiler", "repo must name this project"
for part in ("start", "prepare"):
    section = app[part]
    assert any(os.path.isfile(os.path.join(here, program)) for program in section["program"]), part
    for argument in section.get("args", []):
        for outside in ("{install}", "{local}", "{config}", "{appdata}", "{documents}", "{home}"):
            assert outside not in argument, f"{part} writes/reads outside {{data}}: {argument}"
assert "{input:game}" in " ".join(app["prepare"].get("args", [])), "prepare needs the player's copy"
assert app["prepare"].get("done"), "prepare needs its done files"
assert app["prepare"].get("keeps_copy") is True, "keeps_copy expected"
print("recomplauncher.json: repo, programs, data paths and done files check out")
PY
  then
    ok "recomplauncher.json is valid and its programs exist here"
  else
    bad "recomplauncher.json is invalid or names a missing program"
  fi
else
  bad "recomplauncher.json is missing"
fi

echo
echo "== GUI (native window, no browser) =="
if grep -Eq 'http\.server|webbrowser|http://127\.0\.0\.1|localhost:[0-9]' "$HERE/Recompiler.py" "$HERE/native_gui.py" 2>/dev/null; then
  bad "the GUI still mentions a web server or a browser"
else
  ok "no web server, no port and no browser in the GUI"
fi
if grep -q 'tkinter' "$HERE/native_gui.py" 2>/dev/null && grep -q 'mainloop' "$HERE/native_gui.py" 2>/dev/null; then
  ok "native_gui.py draws a tkinter window"
else
  bad "native_gui.py does not look like a tkinter window"
fi
if grep -q 'askdirectory' "$HERE/native_gui.py" 2>/dev/null &&
  grep -q 'def set_iso_folder' "$HERE/Recompiler.py" 2>/dev/null; then
  ok "Choose folder… uses a native directory chooser and a remembered folder"
else
  bad "the folder chooser or set_iso_folder is missing"
fi
if PYTHONDONTWRITEBYTECODE=1 python3 - "$HERE" <<'PY'
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from Recompiler import Recompiler

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "iso").mkdir()
    (root / "iso" / "Exact.iso").write_bytes(b"x")
    chosen = root / "chosen"
    chosen.mkdir()
    app = Recompiler(root)
    app.set_iso_folder(str(chosen))
    assert app.status()["iso_source"] == "iso", "empty chosen folder did not fall back"
    (chosen / "Other Name.iso").write_bytes(b"x")
    fresh = app.select_iso(force=True)
    assert fresh is not None and fresh.path == (chosen / "Other Name.iso").resolve(), fresh
    assert app.status()["iso_source"] == "chosen", "fresh scan did not use the chosen folder"
    outside = app.select_iso(str(root / "iso" / "Exact.iso"))
    assert outside is not None and outside.path == (chosen / "Other Name.iso").resolve(), outside
    explicit = app.select_iso(str(root / "iso" / "Exact.iso"), allow_arbitrary=True)
    assert explicit is not None and explicit.path == (root / "iso" / "Exact.iso").resolve()
print("chosen folder wins after a fresh scan; explicit paths stay headless-only")
PY
then
  ok "chosen folder wins after an ISO is added; fresh Recompile scan"
else
  bad "the chosen folder did not win after a fresh scan"
fi
# The launcher prefers an interpreter that can actually open the window.
GUI_PYTHON=""
for candidate in /usr/bin/python3 python3 /usr/local/bin/python3 python3.13 python3.12 python3.11; do
  if command -v "$candidate" >/dev/null 2>&1 &&
    "$candidate" -c 'import tkinter' >/dev/null 2>&1; then
    GUI_PYTHON="$candidate"
    break
  fi
done
if [[ -n "$GUI_PYTHON" ]]; then
  ok "tkinter window support: $GUI_PYTHON $("$GUI_PYTHON" -c 'import tkinter; print("Tk", tkinter.TkVersion)' 2>/dev/null)"
else
  bad "no python3 here has tkinter; install python3-tk (--headless still works)"
fi
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
  note "no DISPLAY/WAYLAND_DISPLAY here; the window needs a graphical session"
fi
if grep -q -- '--apu.force_stereo=true' "$HERE/lib/launch-args.sh" 2>/dev/null; then
  ok "stereo fold is in the one runtime flag list"
else
  bad "lib/launch-args.sh does not request the stereo fold"
fi

echo
echo "== host libraries the game opens =="
if ! command -v ldconfig >/dev/null 2>&1; then
  bad "ldconfig is missing; cannot check the host backends"
else
  has_lib() {
    ldconfig -p 2>/dev/null |
      awk -v want="$1" '/x86-64/ && $1 == want { found = 1 } END { exit !found }'
  }
  if has_lib libvulkan.so.1; then ok "libvulkan.so.1"; else bad "libvulkan.so.1 is missing"; fi
  if has_lib libX11.so.6 || has_lib libwayland-client.so.0; then
    ok "X11 or Wayland client library"
  else
    bad "neither libX11.so.6 nor libwayland-client.so.0 is present"
  fi
  if has_lib libpipewire-0.3.so.0 || has_lib libpulse.so.0 || has_lib libasound.so.2; then
    ok "PipeWire, PulseAudio or ALSA library"
  else
    bad "no PipeWire/PulseAudio/ALSA library"
  fi
fi

echo
echo "== disk space =="
FREE="$(df -Pk "$HERE" 2>/dev/null | awk 'NR == 2 { print $4 * 1024 }')"
if [[ -n "$FREE" ]]; then
  if ((FREE >= 6 * 1024 * 1024 * 1024)); then
    ok "$(numfmt --to=iec --suffix=B "$FREE" 2>/dev/null || echo "$FREE bytes") free"
  else
    note "$(numfmt --to=iec --suffix=B "$FREE" 2>/dev/null || echo "$FREE bytes") free; extraction needs about 4.1 GiB"
  fi
fi

if [[ "$MODE" == "--assembly" || "$MODE" == "--clean" ]]; then
  echo
  echo "== assembly: nothing private or generated is bundled =="
  if find "$HERE/iso" -maxdepth 1 -name '*.iso' -print -quit 2>/dev/null | grep -q .; then
    bad "an ISO is inside iso/ (it must be supplied by the user)"
  else
    ok "iso/ contains no ISO"
  fi
  for relative in work/game work/user work/build project/generated; do
    if [[ -e "$HERE/$relative" ]]; then
      bad "$relative is present (generated/user data must not ship)"
    else
      ok "$relative is absent"
    fi
  done
  if find "$HERE" -name 'default.xex' -print -quit 2>/dev/null | grep -q .; then
    bad "a Default.xex is inside the folder"
  else
    ok "no Default.xex anywhere in the folder"
  fi
  if find "$HERE" -type f \( -name '*.sav' -o -name '*.save' -o -name '*.xex' \) -print -quit 2>/dev/null | grep -q .; then
    bad "a save or executable image is inside the folder"
  else
    ok "no save files or executable images"
  fi
  if find "$HERE" \( -type d -name __pycache__ -o -type f -name '*.pyc' \) -print -quit 2>/dev/null | grep -q .; then
    bad "Python bytecode is inside the folder (generated, must not ship)"
  else
    ok "no Python bytecode"
  fi
fi

echo
echo "== size =="
echo "folder: $(du -sh "$HERE" 2>/dev/null | cut -f1) (the ISO and work/ are not copied into it)"
if [[ -f "$HERE/work/game/default.xex" ]]; then
  note "locally extracted game data: $(du -sh "$HERE/work/game" 2>/dev/null | cut -f1) on disk"
fi

echo
if ((FAILS == 0)); then
  echo "all checks passed"
  exit 0
fi
echo "$FAILS check(s) failed"
exit 1
