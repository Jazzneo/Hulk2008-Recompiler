#----------------------------------------------------------------
# Generated CMake target import file for configuration "RelWithDebInfo".
#----------------------------------------------------------------

# Commands may need to know the format version.
set(CMAKE_IMPORT_FILE_VERSION 1)

# Import target "rex::base" for configuration "RelWithDebInfo"
set_property(TARGET rex::base APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::base PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexbaserd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "librexbaserd.so"
  )

list(APPEND _cmake_import_check_targets rex::base )
list(APPEND _cmake_import_check_files_for_rex::base "${_IMPORT_PREFIX}/lib/librexbaserd.so" )

# Import target "rex::ppc" for configuration "RelWithDebInfo"
set_property(TARGET rex::ppc APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::ppc PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexppcrd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "librexppcrd.so"
  )

list(APPEND _cmake_import_check_targets rex::ppc )
list(APPEND _cmake_import_check_files_for_rex::ppc "${_IMPORT_PREFIX}/lib/librexppcrd.so" )

# Import target "rex::xenos" for configuration "RelWithDebInfo"
set_property(TARGET rex::xenos APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::xenos PROPERTIES
  IMPORTED_LINK_INTERFACE_LANGUAGES_RELWITHDEBINFO "CXX"
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexxenosrd.a"
  )

list(APPEND _cmake_import_check_targets rex::xenos )
list(APPEND _cmake_import_check_files_for_rex::xenos "${_IMPORT_PREFIX}/lib/librexxenosrd.a" )

# Import target "rex::kernel" for configuration "RelWithDebInfo"
set_property(TARGET rex::kernel APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::kernel PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexkernelrd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "librexkernelrd.so"
  )

list(APPEND _cmake_import_check_targets rex::kernel )
list(APPEND _cmake_import_check_files_for_rex::kernel "${_IMPORT_PREFIX}/lib/librexkernelrd.so" )

# Import target "rex::xam" for configuration "RelWithDebInfo"
set_property(TARGET rex::xam APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::xam PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexxamrd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "librexxamrd.so"
  )

list(APPEND _cmake_import_check_targets rex::xam )
list(APPEND _cmake_import_check_files_for_rex::xam "${_IMPORT_PREFIX}/lib/librexxamrd.so" )

# Import target "rex::app" for configuration "RelWithDebInfo"
set_property(TARGET rex::app APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::app PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexapprd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "librexapprd.so"
  )

list(APPEND _cmake_import_check_targets rex::app )
list(APPEND _cmake_import_check_files_for_rex::app "${_IMPORT_PREFIX}/lib/librexapprd.so" )

# Import target "rex::xbdm" for configuration "RelWithDebInfo"
set_property(TARGET rex::xbdm APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::xbdm PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/librexxbdmrd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "librexxbdmrd.so"
  )

list(APPEND _cmake_import_check_targets rex::xbdm )
list(APPEND _cmake_import_check_files_for_rex::xbdm "${_IMPORT_PREFIX}/lib/librexxbdmrd.so" )

# Import target "rex::tlsf" for configuration "RelWithDebInfo"
set_property(TARGET rex::tlsf APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::tlsf PROPERTIES
  IMPORTED_LINK_INTERFACE_LANGUAGES_RELWITHDEBINFO "C"
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/libtlsfrd.a"
  )

list(APPEND _cmake_import_check_targets rex::tlsf )
list(APPEND _cmake_import_check_files_for_rex::tlsf "${_IMPORT_PREFIX}/lib/libtlsfrd.a" )

# Import target "rex::TracyClient" for configuration "RelWithDebInfo"
set_property(TARGET rex::TracyClient APPEND PROPERTY IMPORTED_CONFIGURATIONS RELWITHDEBINFO)
set_target_properties(rex::TracyClient PROPERTIES
  IMPORTED_LOCATION_RELWITHDEBINFO "${_IMPORT_PREFIX}/lib/libTracyClientrd.so"
  IMPORTED_SONAME_RELWITHDEBINFO "libTracyClientrd.so"
  )

list(APPEND _cmake_import_check_targets rex::TracyClient )
list(APPEND _cmake_import_check_files_for_rex::TracyClient "${_IMPORT_PREFIX}/lib/libTracyClientrd.so" )

# Commands beyond this point should not need to know the version.
set(CMAKE_IMPORT_FILE_VERSION)
