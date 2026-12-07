#!/usr/bin/env bash
# Start the hulk2008 Recompiler window.
#
#   ./Recompiler.sh
#   bash Recompiler.sh                 # if a copy lost its execute bit
#   ./Recompiler.sh --headless         # run the pipeline in this terminal
#   ./Recompiler.sh --check            # print the status as JSON and exit
#
# The GUI is a native window drawn with tkinter: no browser, no web server and
# no port. Nothing is installed and no network service is exposed.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# These modules are imported from this folder; never leave __pycache__ in it.
export PYTHONDONTWRITEBYTECODE=1

# A desktop session may not inherit the Homebrew shell setup this PC uses.
for directory in /home/linuxbrew/.linuxbrew/bin /usr/local/bin "$HOME/.local/bin"; do
  if [[ -d "$directory" ]]; then
    PATH="$directory:$PATH"
  fi
done
export PATH

# The window needs tkinter, which some Python builds omit (Homebrew's python3
# on this PC is built without it while the system python3 has it). Prefer the
# first interpreter that can actually open a window; --headless and --check do
# not need tkinter, so any python3 is the fallback.
PYTHON="${PYTHON:-}"
if [[ -z "$PYTHON" ]]; then
  for candidate in /usr/bin/python3 python3 /usr/local/bin/python3 python3.13 python3.12 python3.11; do
    if command -v "$candidate" >/dev/null 2>&1 &&
      "$candidate" -c 'import tkinter' >/dev/null 2>&1; then
      PYTHON="$candidate"
      break
    fi
  done
fi
if [[ -z "$PYTHON" ]]; then
  for candidate in python3 /usr/bin/python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      PYTHON="$candidate"
      break
    fi
  done
fi
if [[ -z "$PYTHON" ]]; then
  printf 'error: python3 is required but was not found in PATH\n' >&2
  exit 1
fi

cd "$HERE"
exec "$PYTHON" "$HERE/Recompiler.py" "$@"
