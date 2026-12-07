#----------------------------------------------------------------
# Generated CMake target import file for configuration "Release".
#----------------------------------------------------------------

# Commands may need to know the format version.
set(CMAKE_IMPORT_FILE_VERSION 1)

# Import target "rex::base" for configuration "Release"
set_property(TARGET rex::base APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::base PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexbase.so"
  IMPORTED_SONAME_RELEASE "librexbase.so"
  )

list(APPEND _cmake_import_check_targets rex::base )
list(APPEND _cmake_import_check_files_for_rex::base "${_IMPORT_PREFIX}/lib/librexbase.so" )

# Import target "rex::ppc" for configuration "Release"
set_property(TARGET rex::ppc APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::ppc PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexppc.so"
  IMPORTED_SONAME_RELEASE "librexppc.so"
  )

list(APPEND _cmake_import_check_targets rex::ppc )
list(APPEND _cmake_import_check_files_for_rex::ppc "${_IMPORT_PREFIX}/lib/librexppc.so" )

# Import target "rex::xenos" for configuration "Release"
set_property(TARGET rex::xenos APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::xenos PROPERTIES
  IMPORTED_LINK_INTERFACE_LANGUAGES_RELEASE "CXX"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexxenos.a"
  )

list(APPEND _cmake_import_check_targets rex::xenos )
list(APPEND _cmake_import_check_files_for_rex::xenos "${_IMPORT_PREFIX}/lib/librexxenos.a" )

# Import target "rex::kernel" for configuration "Release"
set_property(TARGET rex::kernel APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::kernel PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexkernel.so"
  IMPORTED_SONAME_RELEASE "librexkernel.so"
  )

list(APPEND _cmake_import_check_targets rex::kernel )
list(APPEND _cmake_import_check_files_for_rex::kernel "${_IMPORT_PREFIX}/lib/librexkernel.so" )

# Import target "rex::xam" for configuration "Release"
set_property(TARGET rex::xam APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::xam PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexxam.so"
  IMPORTED_SONAME_RELEASE "librexxam.so"
  )

list(APPEND _cmake_import_check_targets rex::xam )
list(APPEND _cmake_import_check_files_for_rex::xam "${_IMPORT_PREFIX}/lib/librexxam.so" )

# Import target "rex::app" for configuration "Release"
set_property(TARGET rex::app APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::app PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexapp.so"
  IMPORTED_SONAME_RELEASE "librexapp.so"
  )

list(APPEND _cmake_import_check_targets rex::app )
list(APPEND _cmake_import_check_files_for_rex::app "${_IMPORT_PREFIX}/lib/librexapp.so" )

# Import target "rex::xbdm" for configuration "Release"
set_property(TARGET rex::xbdm APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::xbdm PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/librexxbdm.so"
  IMPORTED_SONAME_RELEASE "librexxbdm.so"
  )

list(APPEND _cmake_import_check_targets rex::xbdm )
list(APPEND _cmake_import_check_files_for_rex::xbdm "${_IMPORT_PREFIX}/lib/librexxbdm.so" )

# Import target "rex::tlsf" for configuration "Release"
set_property(TARGET rex::tlsf APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::tlsf PROPERTIES
  IMPORTED_LINK_INTERFACE_LANGUAGES_RELEASE "C"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/libtlsf.a"
  )

list(APPEND _cmake_import_check_targets rex::tlsf )
list(APPEND _cmake_import_check_files_for_rex::tlsf "${_IMPORT_PREFIX}/lib/libtlsf.a" )

# Import target "rex::TracyClient" for configuration "Release"
set_property(TARGET rex::TracyClient APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::TracyClient PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/lib/libTracyClient.so"
  IMPORTED_SONAME_RELEASE "libTracyClient.so"
  )

list(APPEND _cmake_import_check_targets rex::TracyClient )
list(APPEND _cmake_import_check_files_for_rex::TracyClient "${_IMPORT_PREFIX}/lib/libTracyClient.so" )

# Import target "rex::rexglue" for configuration "Release"
set_property(TARGET rex::rexglue APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(rex::rexglue PROPERTIES
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/rexglue"
  )

list(APPEND _cmake_import_check_targets rex::rexglue )
list(APPEND _cmake_import_check_files_for_rex::rexglue "${_IMPORT_PREFIX}/bin/rexglue" )

# Commands beyond this point should not need to know the version.
set(CMAKE_IMPORT_FILE_VERSION)
