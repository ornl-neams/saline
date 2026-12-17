################################################################################
#                                                                              #
#             SALINE TriBITS Project and Package CMakeLists.txt File           #
#             Molten Salt Thermophysical Properties Interpolation              #
################################################################################
message("Configuring Saline library")

include(GNUInstallDirs)

add_library(${PROJECT_NAME} SHARED)
add_library(saline::saline ALIAS saline)
target_compile_features(saline PUBLIC cxx_std_17)
target_include_directories(saline PUBLIC
  "$<BUILD_INTERFACE:${saline_SOURCE_DIR}/include>"
  "$<BUILD_INTERFACE:${CMAKE_CURRENT_BINARY_DIR}/cpp>"
  "$<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>"
  "$<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}/${PROJECT_NAME}>"
)
set(public_headers
    ${saline_SOURCE_DIR}/include/utils.hh
    ${saline_SOURCE_DIR}/include/data_store.hh
    ${saline_SOURCE_DIR}/include/default_data_store.hh
    ${saline_SOURCE_DIR}/include/r_kister_data_store.hh
    ${saline_SOURCE_DIR}/include/thermophysical_properties.hh
    ${CMAKE_CURRENT_BINARY_DIR}/cpp/saline-cpp_export.h
    )
set_target_properties(${PROJECT_NAME} PROPERTIES POSITION_INDEPENDENT_CODE TRUE
  PUBLIC_HEADER
  "${public_headers}"
  SOVERSION
    ${saline_VERSION_MAJOR}
  VERSION
    ${saline_VERSION}
)
# The Core Saline library
if( ${PROJECT_NAME}_ENABLE_hdf5 )
    find_package(HDF5 REQUIRED COMPONENTS C)
    target_link_libraries(saline PRIVATE ${HDF5_LIBRARIES})
endif()
add_subdirectory(cpp)
target_sources(${PROJECT_NAME} PRIVATE
  "$<TARGET_OBJECTS:saline-cpp>"
)
target_link_libraries(saline PRIVATE nlohmann_json::nlohmann_json)

# The Fortran wrapper, this is linked into the main library when configured
if( ${PROJECT_NAME}_ENABLE_Fortran )
  add_subdirectory(fortran)
  target_sources(${PROJECT_NAME} PRIVATE "$<TARGET_OBJECTS:ForSaline>")
endif()

# The Python wrapper, this is currently a separate library due to python conventions
if( ${PROJECT_NAME}_ENABLE_Python )
  add_subdirectory(python)
endif()

# Install the library
install(TARGETS ${PROJECT_NAME}
  EXPORT ${PROJECT_NAME}Targets
  RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR} COMPONENT saline_native
  LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR} COMPONENT saline_native
  ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR} COMPONENT saline_native
  PUBLIC_HEADER DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/${PROJECT_NAME}
    COMPONENT saline_native
  )
install(EXPORT ${PROJECT_NAME}Targets
  FILE "${PROJECT_NAME}Targets.cmake"
  NAMESPACE ${PROJECT_NAME}::
  DESTINATION cmake
  COMPONENT saline_native
)

include(CMakePackageConfigHelpers)

# generate the version file for the config file
write_basic_package_version_file(
    "${CMAKE_CURRENT_BINARY_DIR}/${PROJECT_NAME}ConfigVersion.cmake"
    VERSION "${PROJECT_VERSION}"
    COMPATIBILITY AnyNewerVersion
)
# create config file
configure_package_config_file(${CMAKE_CURRENT_SOURCE_DIR}/Config.cmake.in
    "${CMAKE_CURRENT_BINARY_DIR}/${PROJECT_NAME}Config.cmake"
    INSTALL_DESTINATION cmake
)
# install config files
install(FILES
    "${CMAKE_CURRENT_BINARY_DIR}/${PROJECT_NAME}Config.cmake"
    "${CMAKE_CURRENT_BINARY_DIR}/${PROJECT_NAME}ConfigVersion.cmake"
    DESTINATION cmake
    COMPONENT saline_native
)
