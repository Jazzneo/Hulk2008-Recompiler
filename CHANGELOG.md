# Changelog

## 1.0.0 — 2026-12-08

The first tagged release, and the first with RecompLauncher support.

### Added

- `recomplauncher.json` at the top of the folder: one disc image input checked
  by title `534507F1`, a windowless setup step and a Play entry point, so
  RecompLauncher can set the game up and start it.
- `--prepare` builds without a window and prints `progress <0-1> text` lines;
  it prints `progress 1 Already built` when the build matches the release, the
  disc and the game data, and `wrong-input game …` when the disc is not the
  supported one.
- `--play` starts the built game with the same script and flags as the
  window's Play button.
- `--data DIR` (or `RECOMPLAUNCHER_DATA`) keeps the extraction, build copy,
  audio shim, saves, logs and cache in one folder, away from the release
  folder.
- `keeps_copy`: the extracted game data is kept in `{data}/game`, so an
  update rebuilds without asking for the disc again.
- One setup per data folder is enforced with a lock, and an unreadable disc
  leaves the previous build usable.
- `Check.sh` validates the launcher manifest, and `VALIDATION.json` records
  the measured launcher run.
- Open-source licensing: the tool's own code is MIT (`LICENSE`), the SDK
  runtime it links is BSD-3-Clause, the `rexglue` build tool is
  GPL-2.0-or-later, the GCC headers keep their exception, and
  `THIRD-PARTY-NOTICES.md` maps each component to its text under `licenses/`.

### Changed

- The game's own logs go to `user/logs` next to `launch.log` instead of the
  folder the tool runs from.
- The "Get it on RecompLauncher" badge is in the README.

### Not in this release

- An extracted `default.xex` folder is still refused; only the `.iso` is
  accepted.
- No Windows or macOS build; the tool builds and runs a native Linux binary.
