/**
 * @file        version.h.in
 * @brief       Version and build identity, generated at configure time
 *
 * @copyright   Copyright (c) 2026 Tom Clay <tomc@tctechstuff.com>
 *              All rights reserved.
 *
 * @license     BSD 3-Clause License
 *              See LICENSE file in the project root for full license text.
 */

#pragma once

#include <rex/platform.h>

#define REXGLUE_VERSION_MAJOR 0
#define REXGLUE_VERSION_MINOR 13
#define REXGLUE_VERSION_PATCH 0
#define REXGLUE_VERSION_TWEAK 0
#define REXGLUE_VERSION_STRING "0.13.0"
#define REXGLUE_VERSION_NUMERIC "0.13.0"
#define REXGLUE_VERSION_FLOOR "0.13.0"
#define REXGLUE_VERSION_CHANNEL "release"

#define REXGLUE_BUILD_PLATFORM "linux-amd64"
#define REXGLUE_BUILD_IDENTITY "0.13.0"

/** Build title such as "[rexglue-v0.7.5.38-dev.gb27f3f74-Release]". Needs REXGLUE_BUILD_CONFIG. */
#define REXGLUE_BUILD_LABEL \
  "[rexglue-v" REXGLUE_VERSION_STRING "-" REXGLUE_BUILD_CONFIG "]"

namespace rex {

/**
 * Returns the build stamp. The time in it is the configure time of the build tree.
 *
 * @code
 * "build: rexglue-v0.7.5.38-dev.gb27f3f74-win-amd64-Release@20260420_1430"
 * @endcode
 *
 * @return The stamp, a string that lasts for the life of the process.
 */
REX_API const char* GetBuildStamp();

}  // namespace rex
