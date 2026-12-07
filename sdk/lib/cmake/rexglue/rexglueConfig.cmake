
####### Expanded from @PACKAGE_INIT@ by configure_package_config_file() #######
####### Any changes to this file will be overwritten by the next CMake run ####
####### The input file was rexglueConfig.cmake.in                            ########

get_filename_component(PACKAGE_PREFIX_DIR "${CMAKE_CURRENT_LIST_DIR}/../../../" ABSOLUTE)

macro(set_and_check _var _file)
  set(${_var} "${_file}")
  if(NOT EXISTS "${_file}")
    message(FATAL_ERROR "File or directory ${_file} referenced by variable ${_var} does not exist !")
  endif()
endmacro()

macro(check_required_components _NAME)
  foreach(comp ${${_NAME}_FIND_COMPONENTS})
    if(NOT ${_NAME}_${comp}_FOUND)
      if(${_NAME}_FIND_REQUIRED_${comp})
        set(${_NAME}_FOUND FALSE)
      endif()
    endif()
  endforeach()
endmacro()

####################################################################################

set(REXGLUE_VERSION_STRING "0.13.0")

# What the package was built with.
# REXGLUE_STDLIB and REXGLUE_LIBSTDCXX_RELEASE are set on Linux only.
set(REXGLUE_CXX_COMPILER_ID "Clang")
set(REXGLUE_CXX_COMPILER_VERSION "20.1.8")
set(REXGLUE_STDLIB "libstdc++")
set(REXGLUE_LIBSTDCXX_RELEASE "13")

set(REXGLUE_MOLTENVK_ICD
    "${PACKAGE_PREFIX_DIR}/share/vulkan/icd.d/MoltenVK_icd.json"
)

include(CMakeFindDependencyMacro)

include("${CMAKE_CURRENT_LIST_DIR}/rexglue_target.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/rexglue_module.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/rexglue_metadata.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/rexglue_project.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/rexglue_stdlib.cmake")

rexglue_check_stdlib(APPLY_GCC_INSTALL_DIR)

list(PREPEND CMAKE_PREFIX_PATH "${PACKAGE_PREFIX_DIR}")

find_dependency(Threads)
if (NOT WIN32)
  find_dependency(Iconv)
endif ()
find_dependency(SDL3 CONFIG)

set(_rexglue_created_targets "")
foreach (_rexglue_imported IN ITEMS rex::filesystem;rex::apu;rex::hid;rex::ui;rex::gpu;rex::ui-sdl3;rex::apu-sdl3;rex::hid-sdl3;rex::gpu-xenos-null;rex::gpu-xenos-vulkan)
  if (NOT TARGET ${_rexglue_imported})
    add_library(${_rexglue_imported} SHARED IMPORTED)
    set_target_properties(${_rexglue_imported} PROPERTIES MAP_IMPORTED_CONFIG_MINSIZEREL Release)
    list(APPEND _rexglue_created_targets ${_rexglue_imported})
  endif ()
endforeach ()
file(GLOB _rexglue_module_files "${CMAKE_CURRENT_LIST_DIR}/rexglueModules-*.cmake")
foreach (_rexglue_module_file IN LISTS _rexglue_module_files)
  include("${_rexglue_module_file}")
endforeach ()

if (APPLE)
  if (NOT TARGET rex::vulkan-loader)
    add_library(rex::vulkan-loader SHARED IMPORTED)
    set_target_properties(
      rex::vulkan-loader
      PROPERTIES IMPORTED_LOCATION "${PACKAGE_PREFIX_DIR}/lib/libvulkan.1.dylib"
    )
  endif ()

  if (NOT TARGET rex::moltenvk)
    add_library(rex::moltenvk SHARED IMPORTED)
    set_target_properties(
      rex::moltenvk PROPERTIES IMPORTED_LOCATION
                               "${PACKAGE_PREFIX_DIR}/lib/libMoltenVK.dylib"
    )
  endif ()
endif ()

include("${CMAKE_CURRENT_LIST_DIR}/rexglueTargets.cmake")

# Only Release rexglue is installed, so every consumer config has to reach it.
if (TARGET rex::rexglue)
  set_target_properties(
    rex::rexglue
    PROPERTIES MAP_IMPORTED_CONFIG_DEBUG Release
               MAP_IMPORTED_CONFIG_RELWITHDEBINFO Release
               MAP_IMPORTED_CONFIG_MINSIZEREL Release
  )
endif ()

if (NOT rexglue_FIND_QUIETLY)
  message(STATUS "Found ReXGlue SDK ${REXGLUE_VERSION_STRING} at (${PACKAGE_PREFIX_DIR})")
endif ()

check_required_components(rexglue)
