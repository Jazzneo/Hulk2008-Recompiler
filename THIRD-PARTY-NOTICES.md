# Third-party notices

The tool's own code — `Recompiler.py`, `native_gui.py`, `xdvdfs.py`,
`Recompiler.sh`, `Play.sh`, `Check.sh`, `lib/audio_callback_dispatch_shim.cpp`
and the project under `project/` — is licensed under the MIT License; see
`LICENSE`.

The folder also ships third-party software, and each part keeps its own
license. The texts are the authoritative ones, in this folder:

## ReXGlue 0.13.0 (linux-amd64)

- License: **GPL-2.0-or-later**.
- Files: `sdk/` — the prebuilt `sdk/bin/` tools (including `rexglue`) and the
  host libraries the build links.
- Texts: `licenses/sdk/LICENSE`, `licenses/sdk/rexglue-COPYING.txt`, and the
  notice at `sdk/bin/rexglue-NOTICE.txt`.
- Source for the bundled binaries: <https://github.com/rexglue/rexglue-sdk> at
  the 0.13.0 release tag.
- The game binary you build links these libraries, so it is covered by the GPL
  as well. Do not redistribute it in any case: it needs the game's own data,
  and this repository grants no rights to the game.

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
| disasm | GPL-2.0 | `licenses/sdk/disasm/` |
| excrypt | BSD-3-Clause | `licenses/sdk/excrypt/` |
| FFmpeg | LGPL-2.1-or-later | `licenses/sdk/FFmpeg/` |
| glslang | see the folder (BSD-3-Clause for glslang proper) | `licenses/sdk/glslang/` |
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
