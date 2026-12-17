################################################################################
#                                                                              #
#             SALINE TriBITS Project and Package CMakeLists.txt File           #
#             Molten Salt Thermophysical Properties Interpolation              #
################################################################################
message("Configruing saline Fortran component")

# Configure object library, this just precludes copying DLLs around on Windows
add_library(ForSaline OBJECT)

# Keep module sources compiler-independent: consumers compile them with their
# own Fortran compiler rather than using compiler-specific installed .mod files.
set(fortran_sources
  data_store_I.f90
  data_store_M.f90
  default_data_store_I.f90
  default_data_store_M.f90
  r_kister_data_store_I.f90
  r_kister_data_store_M.f90
  thermophysical_properties_I.f90
  thermophysical_properties_M.f90
)
add_library(saline-fortran INTERFACE)
add_library(saline::fortran ALIAS saline-fortran)
set_target_properties(saline-fortran PROPERTIES EXPORT_NAME fortran)
target_link_libraries(saline-fortran INTERFACE saline)
foreach(source IN LISTS fortran_sources)
  target_sources(ForSaline INTERFACE
    "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/${source}>"
  )
  target_sources(saline-fortran INTERFACE
    "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/${source}>"
    "$<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}/${PROJECT_NAME}/fortran/${source}>"
  )
endforeach()

# This target specification forgoes compiling the Fortran files until the client
# uses them. This saves clients from having to write interface blocks for the
# already defined interface.
target_sources(ForSaline
  PRIVATE
    data_storeInterface.cpp
    default_data_storeInterface.cpp
    r_kister_data_storeInterface.cpp
    thermophysical_propertiesInterface.cpp
)
target_include_directories(ForSaline PUBLIC
  "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>"
  "$<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}/${PROJECT_NAME}/fortran>"
)
set_target_properties(ForSaline PROPERTIES POSITION_INDEPENDENT_CODE TRUE)
target_link_libraries(ForSaline PRIVATE saline-cpp nlohmann_json::nlohmann_json)
if( ${PROJECT_NAME}_ENABLE_hdf5 )
    find_package(HDF5 REQUIRED COMPONENTS C)
    target_compile_definitions(ForSaline PRIVATE SALINE_USE_HDF5)
    target_include_directories(ForSaline PRIVATE "$<BUILD_INTERFACE:${HDF5_INCLUDE_DIRS}>" "$<INSTALL_INTERFACE:${HDF5_INCLUDE_DIRS}>")
    target_link_libraries(ForSaline PRIVATE ${HDF5_LIBRARIES})
endif()

# Install the Fortran module file to limit the work required of users
include(GNUInstallDirs)
install(TARGETS saline-fortran EXPORT ${PROJECT_NAME}Targets)
install(DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/"
  DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/${PROJECT_NAME}/fortran"
  COMPONENT saline_native
  FILES_MATCHING PATTERN "*.f90"
  PATTERN "tests" EXCLUDE
  PATTERN "cix" EXCLUDE
)
