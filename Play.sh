#!/usr/bin/env bash
# Launch the native build produced by the Recompiler GUI.
#
#   ./Play.sh                     windowed, known-good flags
#   HULK_FULLSCREEN=true ./Play.sh
#   ./Play.sh --log.level=debug   extra runtime settings pass through
#
# The game and its save/cache data live under work/. The ISO is not used at
# launch time. LD_PRELOAD splits on spaces, and this folder's name contains
# one, so the pacing shim is reached through a space-free symlink.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# HULK_WORK is set when a launcher (or --data) keeps the game's files somewhere
# else; without it everything stays under work/, as before.
WORK="${HULK_WORK:-$HERE/work}"
BIN="$WORK/build/Release/hulk"
GAME="$WORK/game"
USER_ROOT="${HULK_USER_ROOT:-$WORK/user}"
SHIM="${HULK_SHIM:-$HERE/lib/libaudio_callback_pacing.so}"
LOG="$USER_ROOT/logs/launch.log"

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

[[ -x "$BIN" ]] || die "the game is not built yet: $BIN (open the GUI and press Recompile)"
[[ -f "$GAME/default.xex" ]] || die "the disc is not extracted yet: $GAME/default.xex"
[[ -d "$GAME/data/xenon/UKENGLISH" ]] ||
  die "game data is not prepared: $GAME/data/xenon/UKENGLISH is missing"

mkdir -p "$USER_ROOT/cache" "$USER_ROOT/logs"

if [[ -f "$SHIM" ]]; then
  SHIM_LINK="${XDG_RUNTIME_DIR:-/tmp}/hulk2008-recompiler-audio.so"
  if ln -sfn "$SHIM" "$SHIM_LINK" 2>/dev/null; then
    export LD_PRELOAD="$SHIM_LINK${LD_PRELOAD:+:$LD_PRELOAD}"
  else
    printf 'warning: could not link the audio pacing shim into %s; continuing unpaced\n' "${SHIM_LINK%/*}" >&2
  fi
else
  printf 'warning: audio pacing shim missing from lib/; continuing unpaced\n' >&2
fi
# The shim reads the process environment; the array flag below is for the
# guest's stereo fold. This is the same paced path confirmed on the host.
export HULK_AUDIO_PACE="${HULK_AUDIO_PACE:-1}"

export LD_LIBRARY_PATH="$WORK/build/Release${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

if [[ -z "${HULK_CACHE_ROOT:-}" && -n "${HULK_WORK:-}" ]]; then
  HULK_CACHE_ROOT="$WORK/cache"
fi
# In launcher mode the game's own logs belong in the data folder; without it
# the runtime keeps its log folder next to the package, as before.
if [[ -n "${HULK_WORK:-}" ]]; then
  HULK_LOG_ROOT="$USER_ROOT/logs"
fi

HULK_GAME="$GAME"
HULK_APP_ROOT="$HERE"
HULK_USER_ROOT="$USER_ROOT"
HULK_FULLSCREEN="${HULK_FULLSCREEN:-false}"
# shellcheck source=lib/launch-args.sh
source "$HERE/lib/launch-args.sh"

{
  echo "=== $(date -Is) The Incredible Hulk (Recompiler build) ==="
  echo "package: $HERE"
  echo "binary:  $BIN"
  echo "game:    $GAME"
  echo "user:    $USER_ROOT"
  echo "display: ${DISPLAY:-unset}  wayland: ${WAYLAND_DISPLAY:-unset}"
  echo "audio:   pace ${HULK_AUDIO_PACE:-1}  fullscreen ${HULK_FULLSCREEN:-false}"
} >>"$LOG"

cd "$HERE"
# exec keeps the game as this process, so a stop signal from a terminal or
# Steam reaches it instead of orphaning it behind a shell.
exec "$BIN" \
  "${HULK_RUNTIME_ARGS[@]}" \
  "$@" >>"$LOG" 2>&1
