# Third-party notices

The tool's own code — `Recompiler.py`, `native_gui.py`, `xdvdfs.py`,
`Recompiler.sh`, `Play.sh`, `Check.sh`, `lib/audio_callback_dispatch_shim.cpp`
and the project under `project/` — is licensed under the MIT License; see
`LICENSE`.

The folder also ships third-party software, and each part keeps its own
license. The texts are the authoritative ones, in this folder.

## ReXGlue 0.13.0 (linux-amd64)

The SDK is two differently licensed parts, as its own notice says.

### Runtime libraries and headers — BSD-3-Clause

- Files: `sdk/lib/` (the prebuilt libraries the build links, including the
  SDL3 variants), `sdk/include/`, `sdk/cmake/`.
- License: **BSD-3-Clause**. Copyright (c) 2026 Tom Clay
  <tomc@tctechstuff.com>; portions of this software are derived from the
  Xenia project, Copyright (c) 2022 Ben Vanik and Xenia project contributors
  (<https://xenia.jp>).
- Text: `licenses/sdk/LICENSE`.
- The binary you build links these libraries. Keep this notice and
  `licenses/sdk/LICENSE` with any copy you share. Do not redistribute the game
  binary in any case: it needs the game's own data, which this repository
  grants no rights to.

### `rexglue` build tool — GPL-2.0-or-later

- Files: `sdk/bin/rexglue` and `sdk/bin/rexglue-COPYING.txt`,
  `sdk/bin/rexglue-NOTICE.txt`.
- License: **GPL-2.0-or-later**. The tool includes the PowerPC disassembler of
  GNU binutils (`thirdparty/disasm/ppc-dis.c`).
- Texts: `licenses/sdk/rexglue-COPYING.txt`, `licenses/sdk/disasm/`, and the
  notice at `sdk/bin/rexglue-NOTICE.txt`.
- It is used at build time only; the notice states that titles built with the
  SDK do not link this code, so the game binary is not GPL-covered by it.
- Source for the bundled tool: <https://github.com/rexglue/rexglue-sdk> at the
  0.13.0 release tag, which is the tag the prebuilt binary corresponds to.
  The folder ships `rexglue` under GPLv2 section 3(c): the notice that names
  where to obtain the source travels with the binary, so keep that notice if
  you pass the folder on.

## GCC 13 runtime headers

- Files: `toolchain/gcc13/include/c++/13` (used with `-nostdinc++`).
- License: **GPL-3.0-or-later with the GCC Runtime Library Exception**.
- Texts: `licenses/gcc/COPYING3`, `licenses/gcc/COPYING3.LIB`,
  `licenses/gcc/COPYING.RUNTIME`.

## Libraries bundled inside the ReXGlue SDK

`licenses/sdk/` holds each library's own text. The set:

| Component | License | Text |
| --- | --- | --- |
| CLI11 | BSD-3-Clause | `licenses/sdk/cli11/` |
| disasm | GPL-2.0-or-later | `licenses/sdk/disasm/` |
| excrypt | BSD-3-Clause | `licenses/sdk/excrypt/` |
| FFmpeg | LGPL-2.1-or-later | `licenses/sdk/FFmpeg/` |
| glslang | BSD-3-Clause | `licenses/sdk/glslang/` |
| Dear ImGui | MIT | `licenses/sdk/imgui/` |
| inja | MIT | `licenses/sdk/inja/` |
| libmspack | LGPL-2.1 | `licenses/sdk/libmspack/` |
| nlohmann/json | MIT | `licenses/sdk/nlohmann-json/` |
| ProggyFonts | MIT | `licenses/sdk/ProggyFonts/` |
| RenderDoc | MIT | `licenses/sdk/renderdoc/` |
| SDL3 | zlib | `licenses/sdk/SDL3/` |
| simde | MIT | `licenses/sdk/simde/` |
| spdlog | MIT | `licenses/sdk/spdlog/` |
| stb | MIT or public domain, as stated there | `licenses/sdk/stb/` |
| tlsf | BSD-3-Clause | `licenses/sdk/tlsf/` |
| toml++ | MIT | `licenses/sdk/tomlplusplus/` |
| Tracy | BSD-3-Clause | `licenses/sdk/tracy/` |
| Vulkan-Headers | Apache-2.0 / MIT | `licenses/sdk/Vulkan-Headers/` |
| VulkanMemoryAllocator | MIT | `licenses/sdk/VulkanMemoryAllocator/` |
| xxHash | BSD-2-Clause | `licenses/sdk/xxHash/` |

## Used on the player's PC, not redistributed

Python 3 and Tk, the Vulkan loader and driver, the X11 or Wayland client
libraries and PipeWire, PulseAudio or ALSA are used at build or run time but
are not part of this folder; they keep their own licenses.

This file is a summary for readers, not legal advice. Where a summary and a
license text disagree, the text in `licenses/` wins.
