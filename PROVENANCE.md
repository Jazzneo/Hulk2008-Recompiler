# Provenance

`hulk2008 Recompiler` is a local build tool for the owner's own copy of The
Incredible Hulk (2008). It is published to be cloned and run, but it is not a
game and grants no rights to one: it contains **no game data, no ISO and no
saves**, and the user supplies the disc. Do not redistribute the extracted
game data or the built game.

The folder is the assembled package; the small builder that produces it is not
part of it.

## Licenses

- The tool's own code, listed under **Code in this folder**, is MIT-licensed;
  see `LICENSE`.
- ReXGlue 0.13.0 and everything bundled in `sdk/` keep their own licenses;
  `THIRD-PARTY-NOTICES.md` maps each component to its text under `licenses/`.
- The GCC 13 headers under `toolchain/gcc13/` are GPL-3.0-or-later with the
  GCC Runtime Library Exception (`licenses/gcc/`).
- The game, its disc and the data extracted from it are not covered by any of
  these licenses.

## Game revision

- Disc: `Incredible Hulk, The (USA) (En,Fr).iso`
- Title ID: `534507F1`
- Media ID: `347A80F6`
- `default.xex`: 17,055,744 bytes
- `default.xex` SHA-256:
  `0d99a3df3d4947d2af0c85971e9ffe894fc4aa96d115c41c8b3226f139a8d5ad`
- Disc volume: XDVDFS, 115 files, 4,325,401,056 bytes. The volume descriptor
  is at `0xFDA0000`; the data origin is `0xFD90000` (the descriptor is 64 KiB
  into the game partition).
- Prepared tree: 142 files, 6,913,703,776 logical bytes. The 27
  `data/xenon/UKENGLISH` entries are hard links (or copies on a filesystem
  without links) of the shared `data/xenon` files; the title asks for that
  folder, the disc does not ship it.

## SDK

- ReXGlue SDK 0.13.0, linux-amd64. The release archive hash recorded by the
  project is
  `271f501ff54b751f3cc70e2f018187b114eeb1efcc71823f2b3c30163f0810d3`.
- The SDK's `licenses/` directory and `bin/rexglue-NOTICE.txt` are copied
  into `sdk/`. The SDK runtime libraries and headers are BSD-3-Clause (Tom
  Clay, portions Xenia; `licenses/sdk/LICENSE`); the bundled `rexglue` build
  tool is GPL-2.0-or-later because it includes GNU binutils' PowerPC
  disassembler (`sdk/bin/rexglue-NOTICE.txt`), and the built game does not
  link it. Keep those notices with the folder. The corresponding source for
  the bundled tool is the public repository
  <https://github.com/rexglue/rexglue-sdk> at the 0.13.0 release tag.
- The SDK was built against GCC 13's `libstdc++`, so this folder carries the
  GCC 13 headers under `toolchain/gcc13/` and compiles with `-nostdinc++`.
  These are the headers the prebuilt SDK expects; newer headers are not a
  substitute. GCC's license texts are under `licenses/gcc/`.

## Code in this folder

- `xdvdfs.py` is a small, read-only XDVDFS reader written for this folder
  (Python standard library only). It refuses unsafe names, directory cycles
  and reads outside the image.
- `Recompiler.py` is the extraction/codegen/build pipeline, the `--check`
  status output, the `--headless` entry point and the two launcher entry
  points (`--prepare` builds without a window and prints `progress` lines;
  `--play` starts the built game). `--data DIR` / `RECOMPLAUNCHER_DATA` moves
  everything it writes into one folder. It pins the `Default.xex` size and
  hash before generating or compiling anything.
- `recomplauncher.json` is the RecompLauncher manifest: one `game` input
  checked by title ID (`534507F1`), a `prepare` step (`--prepare --game=…
  --data=…`) whose done file is `{data}/build/Release/hulk`, `keeps_copy`
  because the extracted tree is kept in `{data}/game`, and `start` as
  `--play --data=…`. It is at the top of every release archive.
- `native_gui.py` draws the GUI with tkinter, opens the native folder picker
  and polls the pipeline; the launch path is
  `Recompiler.sh` → `Recompiler.py` → `native_gui.py`.
- `lib/audio_callback_dispatch_shim.cpp` is the host-side APU callback pacing
  adapter used by the working host build. It paces the guest render callback
  at 187.5 Hz; it does not modify the SDK or the game binary. The built
  `libaudio_callback_pacing.so` is generated during Recompile.
- The runtime flags are in `lib/launch-args.sh`; `Play.sh` is their only
  consumer.

## Privacy

The GUI is a native Tk window: it opens no socket, no web server and no
browser, and it does not phone home or require a network. The ISO path is read
locally; the folder chosen in the window is stored only in
`work/settings.json`, and nothing is uploaded. The only network use is
anything the game or the SDK itself does, which this tool does not add.

## Evidence

- `BUILD-INFO.json` — assembled tool files, SDK version, archive hash, pinned
  input and explicit `bundled_game_data: false` fields.
- `VALIDATION.json` — what the test run measured on the PC, the clone build of
  the published repository, and the explicit not-tested list (audio listening,
  saves, the Deck details named under `deck`).
