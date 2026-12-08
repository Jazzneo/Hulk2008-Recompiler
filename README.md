# hulk2008 Recompiler

A self-contained recompiler for **The Incredible Hulk (2008)** on Xbox 360.
Put `Incredible Hulk, The (USA) (En,Fr).iso` in `iso/`, leave it next to the
folder, or press **Choose folder…** and pick the folder on this PC that holds
it. Open the window, press **Recompile**, then **Play**. The folder ships **no
game data and no saves**: the disc is the input, and everything extracted or
built stays under `work/` (or under the folder `--data` names).
The GUI is a native window: it opens no browser, no web server and no port.

This is the PC-side build tool. The game also runs on a Steam Deck — the
owner's report — through a movable SteamOS package made from what this folder
builds (see **Steam Deck**); that package is not part of this repository.

<a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

## Get it

```bash
git clone https://github.com/Jazzneo/Hulk2008-Recompiler.git
cd Hulk2008-Recompiler
./Recompiler.sh
```

The repository is the tool itself, ready to run: about 1,738 files and 420 MB,
because the ReXGlue 0.13.0 SDK (402 MB, mostly prebuilt libraries) and the GCC 13
headers travel with it, so nothing is downloaded on a build. A clone takes
about 525 MB on disk once `git` keeps its own copy of those files, so clone it
with that much free. The folder the clone lands in is `Hulk2008-Recompiler`;
that name is fine, as are `hulk2008 Recompiler` and any other, because every
script finds its own files relative to itself. The repository holds **no game
data, no ISO and no saves** — you supply the disc.

Tagged releases carry this same folder as
`hulk2008-recompiler-<version>-linux-x86_64.tar.gz` with a `.sha256` beside it;
`v1.0.0` is the first. `CHANGELOG.md` lists what each release changed.

## Quick start

1. Put the disc in `iso/`:

   ```bash
   cp "/path/to/Incredible Hulk, The (USA) (En,Fr).iso" iso/
   ```

   It is also found automatically when it sits next to this folder (the
   project layout), so it can stay where it is. You do **not**
   have to copy it: start the window and press **Choose folder…**, then pick
   the folder that contains the ISO. That folder is remembered in
   `work/settings.json`; the ISO stays read-only where it is. If that folder
   has no ISO, the card says it is falling back to the defaults. To go back
   to the defaults, choose this tool's own `iso/` folder.

2. Start the GUI:

   ```bash
   cd "/path/to/hulk2008 Recompiler"
   ./Recompiler.sh
   ```

   If a copy lost its execute bit, use `bash Recompiler.sh`. A native window
   opens; there is no browser, no URL and no server.

3. Press **Recompile game**. The first run takes roughly 6–8 minutes: it
   reads the disc, verifies `Default.xex`, prepares the English data, generates
   the C++ with ReXGlue, and compiles the native binary. Press **Play** when it
   finishes.

The window talks to the local pipeline in-process; it opens no socket and
needs no network. Closing the window stops the GUI (it asks before cancelling
a running build); a game that was already launched keeps running. If the
window cannot open because this Python has no tkinter, install `python3-tk`
(or use a Python that has it); `./Recompiler.sh --headless` still builds.

## What the buttons do

- **Choose folder…** opens the native folder picker. Pick the folder on this
  PC that holds `Incredible Hulk, The (USA) (En,Fr).iso`; it is scanned for
  `*.iso` and remembered in `work/settings.json`. If no ISO is in it, the
  window says so.
- **Rescan** re-reads the chosen folder first. If it has an ISO, that disc
  wins; otherwise it falls back to `iso/`, then to the exact disc next to this
  folder. The pinned `Default.xex` hash is what decides whether a disc is
  accepted.
- **Recompile game** runs the pipeline. A wrong disc is refused after
  extraction with the expected and actual hashes; the temporary extraction is
  removed. Cancelling stops the current step and leaves the previous build and
  game data intact.
- **Launch game** starts `Play.sh` with the same flags as the working host
  build: `work/game` as the title root, `work/user` for saves/cache/logs, the
  memory workaround, the keyboard-pad fallback and the stereo fold. The audio
  pacing shim is loaded by the launcher.

## Where everything goes

```
iso/                     optional place for your disc (not copied)
work/settings.json       the folder you chose in the window
work/game/               115 extracted disc files + 27 UKENGLISH links (about 4.1 GiB)
work/build/              ReXGlue generated sources/build tree and the native binary
work/user/               saves, shader cache and logs/launch.log
work/logs/recompile.log  full build log
logs/hulk_NNN.log        the game's own log (not shipped; runtime output)
project/                 the small ReXGlue project (manifest, hooks, CMakeLists)
sdk/                     ReXGlue 0.13.0 SDK
toolchain/gcc13/         GCC 13 headers required by the SDK's ABI
lib/                     launch flags, audio shim source and built shim
```

The ISO is never modified. Extraction writes the game partition of the disc
directly; the 27 `data/xenon/UKENGLISH` entries are hard links to the shared
files, so they take no extra space on a normal Linux filesystem. Deleting
`work/game` only means the next Recompile extracts it again. Deleting
`work/user` deletes saves.

With `--data DIR` (what RecompLauncher passes), that whole tree moves under
`DIR` and the release folder is left alone: `DIR/game`, `DIR/build`,
`DIR/project` (a copy of `project/` with absolute paths), `DIR/user` (saves and
the game's own logs), `DIR/logs` (the build log), `DIR/cache` and `DIR/shim`
(the audio shim), plus `settings.json` (the window's remembered folder),
`BUILD.json`, `source.json` and `.built-version` at the top. The launcher step writes nothing into the release
folder itself; its scratch goes to the temporary folder the launcher creates
under it and removes afterwards.

## Requirements

- x86-64 Linux with a graphical session (X11 or Wayland).
- Python 3.9 or newer with tkinter for the window (the `python3-tk` package on
  Debian/SteamOS). `--headless` needs no tkinter. The standard library is the
  only Python dependency; nothing is installed by this folder.
- Clang and Clang++ (the SDK is built with Clang; 20 or newer is a safe
  baseline), CMake 3.25 or newer, and Ninja.
- Vulkan, X11 or Wayland client libraries, and PipeWire/PulseAudio/ALSA for
  the game. `Check.sh` reports what is missing.
- About 8 GB free for the extraction, generated sources and build. The 7.3 GiB
  ISO is not copied.
- The bundled GCC 13 headers are used with `-nostdinc++`; a system GCC 13 is
  not required. Do not replace them with newer headers: the prebuilt SDK was
  compiled against GCC 13's `libstdc++`.

This tool builds and runs a **native Linux** binary. It is not a Windows or
macOS recompiler. The GUI uses Tk, which ships with most Linux Pythons.

## RecompLauncher

`recomplauncher.json` lets RecompLauncher set this recomp up and start it: the
player drops in their disc image, the launcher checks its title ID
(`534507F1`), runs the build without a window, and Play starts the game. The
file is at the top of every release archive, next to `Recompiler.sh`.

- **Setup** runs `Recompiler.sh --prepare --game=<their .iso> --data=<the game's
  data folder>`. It prints `progress` lines, extracts and verifies the disc,
  generates the C++ and compiles the binary; nothing opens and nothing asks.
  The build finishes by writing `{data}/build/Release/hulk`, which
  `recomplauncher.json` lists among its `done` files. It needs Clang, CMake
  and Ninja on this PC, as **Requirements** says; a machine without them
  stops at the first progress line with that message.
- **Play** runs `Recompiler.sh --play --data=<the same folder>`, which starts
  the built game with the same flags as the window's Play button.
- **One data folder.** With `--data` (or `RECOMPLAUNCHER_DATA`) everything the
tool writes goes there instead of `work/`: `game/`, `build/`, `project/` (the
  build copy), `user/` (saves and the game's logs), `logs/` (the build log),
  `cache/` and the audio shim under `shim/`. The game's data is not written
  into the release folder, so an update can replace it without losing the
  extraction, the build or the saves.
- **It builds again after an update, not before.** The build writes
  `{data}/.built-version` from the release's `BUILD-INFO.json` and a digest of
  the files that shape the binary (the pipeline, the launch scripts, the
  project sources); a new release changes that stamp, so the next setup
  rebuilds, and a setup that finds it current prints `progress 1 Already built`
  and stops.
- **The disc stays usable.** The extraction is kept in `{data}/game`, which
  `recomplauncher.json` lists as the setup's `game` folder (`keeps_copy`), so a
  rebuild after an update does not ask for the ISO again.

## Command line

The same pipeline is available without the window:

```bash
python3 Recompiler.py --headless
python3 Recompiler.py --headless --iso "/path/to/the.iso"
python3 Recompiler.py --check          # print status JSON and exit

# the launcher's two entry points
python3 Recompiler.py --prepare --game="/path/to/the.iso" --data="/path/to/data"
python3 Recompiler.py --play --data="/path/to/data"
```

`--game` is the same as `--iso`; `--prepare` builds without a window and prints
`progress` lines; `--play` starts the built game (the same script and flags the
window uses). `--data` (or `RECOMPLAUNCHER_DATA`) moves everything the tool
writes into one folder, which is how RecompLauncher keeps the release folder
free of game data.

`Recompiler.sh` picks a Python that has tkinter for the window and falls back
to the normal `python3` for `--headless`/`--check`.

## Check and update

```bash
bash Check.sh              # files, tools, SDK, GUI, host libraries
bash Check.sh --assembly   # also prove no ISO/game data/saves are bundled
```

Moving the whole folder is safe, and stale files from a move are removed by
the next Recompile; never delete `iso/` or `work/` to update (see **Updating
this copy**).

### Updating this copy

This package is release 1.0.0, assembled on 2026-12-08 with ReXGlue 0.13.0;
`BUILD-INFO.json` records the versions and the pinned disc. From a clone:

```bash
cd Hulk2008-Recompiler
git pull
./Recompiler.sh        # then press Recompile
```

To see whether there is anything to pull before you do:

```bash
git fetch
git log --oneline HEAD..origin/main
```

`git pull` rewrites only the tracked tool files: `iso/`, `work/` and the saves
in `work/user/` are untracked and stay as they are. It replaces `sdk/` and
`toolchain/gcc13/` wholesale when an update changes them, and the next
Recompile uses the new ones. Press **Recompile** after an update, because
`work/build` and `project/generated` are rebuilt from scratch and the updated
sources have to be compiled (6–8 minutes on the build PC). A copy without git
updates the same way: replace the tool files and keep `iso/` and `work/`.
`git log --oneline` lists what changed.

If you edited a tracked file yourself, `git pull` stops instead of overwriting
it: commit that edit, or `git stash` before the pull and `git stash pop`
after it.

## Playing

The game renders at 1280×720; the measured virtual-display window was
1280×720, and the presenter scales that output rather than stretching it if
the desktop gives the window a different size. The known-good input path is
the keyboard-pad fallback: Return is START. WASD and the mouse also reach the
menus. A controller is handled by SDL; it was not exercised on this port.

Audio uses the 187.5 Hz callback-pacing shim in `lib/` and the stereo fold. If
the mix is quiet, raise the **hulk** stream in the desktop mixer; the launcher
does not force a gain. If it sounds robotic, check `work/user/logs/launch.log` and
the build log, and confirm `lib/libaudio_callback_pacing.so` was rebuilt (the
Recompile finishes by rebuilding it).

Saves, cache and the launch log are under `work/user/`. Save/relaunch/load has
not been fully verified for this port; keep a copy of `work/user` before
updating if a save matters.

## Steam Deck

The game works on a Steam Deck: the owner reports it running on SteamOS. The
Deck plays a *built* game, not this builder, and that build is the one this
repository produces — a fresh clone here compiled 111,110,240 bytes of binary
with SHA-256
`524f3599f91110e3b42150eea82757afebaaaecbf99835c6fbc317dcd362d7e8`,
byte-identical to the binary the Deck package ships.

What the Deck package adds to that binary:

- a private glibc 2.44 and GCC 16 runtime, because the build needs GLIBC 2.43
  and a modern libstdc++ that SteamOS does not ship;
- the audio pacing shim, exported by its `Launch.sh`;
- the extracted game data, and a writable `user/` for saves and shader cache.

Its layout is `bin/hulk` (the binary above), `bin/ld-linux-x86-64.so.2` and the
SDK modules, `runtime/lib/` (glibc, libstdc++ and libgcc_s), the shim under
`fixes/`, `game/` and a writable `user/`.

It is not published with this repository because it carries the game's own
data, and the script that assembles it (`build-steam-deck.sh`) belongs to the
project's builder, which is not part of this repository either.

Known on the Deck so far: that it runs — the owner's report, not a test on
this PC. Not measured there: frame rate, thermals and battery, suspend/resume,
audio through SteamOS PipeWire, Steam Input mapping, the exact gamescope
scaling on 1280×800, and save/load. `VALIDATION.json` is the record.

## If something fails

1. `bash Check.sh` — it names the missing file, tool, SDK piece or host
   library.
2. Read `work/logs/recompile.log` (the GUI shows the tail) or
   `work/user/logs/launch.log`.
3. **Wrong disc:** the error prints the expected `Default.xex` size and
   SHA-256. Only `Incredible Hulk, The (USA) (En,Fr)` (title `534507F1`, media
   `347A80F6`) is supported.
4. **No tools:** install Clang, CMake and Ninja. A desktop launch may not
   inherit a Homebrew shell; `Recompiler.sh` adds
   `/home/linuxbrew/.linuxbrew/bin` when it exists.
5. **No space:** free a few GB. The ISO itself does not need to be copied.
6. **No display or no tkinter:** `--headless` builds without a window, but
   playing needs `DISPLAY` or `WAYLAND_DISPLAY`; install `python3-tk` for the
   window.
7. **A path with spaces:** the folder name has one. The launcher uses a
   space-free link for `LD_PRELOAD` and for the GCC 13 include paths; this is
   deliberate, not a workaround to remove.

## License

The tool's own code is MIT-licensed: see `LICENSE`. The bundled ReXGlue 0.13.0
SDK is two parts: the runtime libraries and headers the built game links are
BSD-3-Clause (Tom Clay, with portions from Xenia), while the `rexglue` build
tool is GPL-2.0-or-later because it includes binutils' PowerPC disassembler.
The GCC 13 headers are GPL-3.0-or-later with the GCC Runtime Library
Exception. Every text is under `licenses/`, and `THIRD-PARTY-NOTICES.md` maps
each component to its file. The game, its ISO and the data extracted from it
are the owner's and are not licensed by this repository.

## Provenance and limits

The game, its ISO and the extracted data are the owner's; they are not
included and must not be redistributed. ReXGlue 0.13.0 and its licenses are in
`sdk/`; see `PROVENANCE.md`. `BUILD-INFO.json` records the assembled tool
versions and the pinned input. `VALIDATION.json` keeps what was tested on the
build PC separate from what was not.

The scripts and the window are MIT-licensed (see `LICENSE`) and are a personal
build tool for your own disc; this repository grants no rights to the game. The
SDK runtime libraries the build links are BSD-3-Clause, the `rexglue` build
tool is GPL-2.0-or-later, and their notices travel in `sdk/` and `licenses/sdk/`;
the corresponding source for the bundled tool is the public
<https://github.com/rexglue/rexglue-sdk> repository at the 0.13.0 release tag.

A successful compile is not proof of gameplay. The PC results above are
measured on this machine; the Deck result is the owner's report, and the items
listed under **Steam Deck** as not measured were not measured.
