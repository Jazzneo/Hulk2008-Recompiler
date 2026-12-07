#----------------------------------------------------------------
# Generated CMake target import file for configuration "Debug".
#----------------------------------------------------------------

# Commands may need to know the format version.
set(CMAKE_IMPORT_FILE_VERSION 1)

# Import target "rex::base" for configuration "Debug"
set_property(TARGET rex::base APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::base PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexbased.so"
  IMPORTED_SONAME_DEBUG "librexbased.so"
  )

list(APPEND _cmake_import_check_targets rex::base )
list(APPEND _cmake_import_check_files_for_rex::base "${_IMPORT_PREFIX}/lib/librexbased.so" )

# Import target "rex::ppc" for configuration "Debug"
set_property(TARGET rex::ppc APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::ppc PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexppcd.so"
  IMPORTED_SONAME_DEBUG "librexppcd.so"
  )

list(APPEND _cmake_import_check_targets rex::ppc )
list(APPEND _cmake_import_check_files_for_rex::ppc "${_IMPORT_PREFIX}/lib/librexppcd.so" )

# Import target "rex::xenos" for configuration "Debug"
set_property(TARGET rex::xenos APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::xenos PROPERTIES
  IMPORTED_LINK_INTERFACE_LANGUAGES_DEBUG "CXX"
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexxenosd.a"
  )

list(APPEND _cmake_import_check_targets rex::xenos )
list(APPEND _cmake_import_check_files_for_rex::xenos "${_IMPORT_PREFIX}/lib/librexxenosd.a" )

# Import target "rex::kernel" for configuration "Debug"
set_property(TARGET rex::kernel APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::kernel PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexkerneld.so"
  IMPORTED_SONAME_DEBUG "librexkerneld.so"
  )

list(APPEND _cmake_import_check_targets rex::kernel )
list(APPEND _cmake_import_check_files_for_rex::kernel "${_IMPORT_PREFIX}/lib/librexkerneld.so" )

# Import target "rex::xam" for configuration "Debug"
set_property(TARGET rex::xam APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::xam PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexxamd.so"
  IMPORTED_SONAME_DEBUG "librexxamd.so"
  )

list(APPEND _cmake_import_check_targets rex::xam )
list(APPEND _cmake_import_check_files_for_rex::xam "${_IMPORT_PREFIX}/lib/librexxamd.so" )

# Import target "rex::app" for configuration "Debug"
set_property(TARGET rex::app APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::app PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexappd.so"
  IMPORTED_SONAME_DEBUG "librexappd.so"
  )

list(APPEND _cmake_import_check_targets rex::app )
list(APPEND _cmake_import_check_files_for_rex::app "${_IMPORT_PREFIX}/lib/librexappd.so" )

# Import target "rex::xbdm" for configuration "Debug"
set_property(TARGET rex::xbdm APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::xbdm PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/librexxbdmd.so"
  IMPORTED_SONAME_DEBUG "librexxbdmd.so"
  )

list(APPEND _cmake_import_check_targets rex::xbdm )
list(APPEND _cmake_import_check_files_for_rex::xbdm "${_IMPORT_PREFIX}/lib/librexxbdmd.so" )

# Import target "rex::tlsf" for configuration "Debug"
set_property(TARGET rex::tlsf APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::tlsf PROPERTIES
  IMPORTED_LINK_INTERFACE_LANGUAGES_DEBUG "C"
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/libtlsfd.a"
  )

list(APPEND _cmake_import_check_targets rex::tlsf )
list(APPEND _cmake_import_check_files_for_rex::tlsf "${_IMPORT_PREFIX}/lib/libtlsfd.a" )

# Import target "rex::TracyClient" for configuration "Debug"
set_property(TARGET rex::TracyClient APPEND PROPERTY IMPORTED_CONFIGURATIONS DEBUG)
set_target_properties(rex::TracyClient PROPERTIES
  IMPORTED_LOCATION_DEBUG "${_IMPORT_PREFIX}/lib/libTracyClientd.so"
  IMPORTED_SONAME_DEBUG "libTracyClientd.so"
  )

list(APPEND _cmake_import_check_targets rex::TracyClient )
list(APPEND _cmake_import_check_files_for_rex::TracyClient "${_IMPORT_PREFIX}/lib/libTracyClientd.so" )

# Commands beyond this point should not need to know the version.
set(CMAKE_IMPORT_FILE_VERSION)
