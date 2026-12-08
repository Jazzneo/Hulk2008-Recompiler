#!/usr/bin/env bash
# Runtime flags for the Recompiler build, sourced by Play.sh. The launcher sets
# HULK_GAME, HULK_APP_ROOT, HULK_USER_ROOT and HULK_FULLSCREEN; keeping the
# list here gives this folder one owner instead of flags in several scripts.
HULK_RUNTIME_ARGS=(
  --title.game_root="$HULK_GAME"
  --app.root="$HULK_APP_ROOT"
  --app.user_root="$HULK_USER_ROOT"
  --app.log_root="${HULK_LOG_ROOT:-$HULK_APP_ROOT/logs}"
  --app.cache_root="${HULK_CACHE_ROOT:-$HULK_USER_ROOT/cache}"
  --runtime.title_memory_mb=0
  --ui.fullscreen="$HULK_FULLSCREEN"
  --hid.mnk_mode=true
  --apu.force_stereo=true
)
