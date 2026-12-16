################################################################################
#                                                                              #
#             SALINE TriBITS Project and Package CMakeLists.txt File           #
#             Molten Salt Thermophysical Properties Interpolation              #
################################################################################
message("configuring python wrappers")

# Have to have these in order to generate the wrappers
find_package(Python REQUIRED COMPONENTS Interpreter Development)
find_package(SWIG REQUIRED)

# Run swig manually vice using setuptools for better control of options
add_custom_command(
  COMMAND
    "${SWIG_EXECUTABLE}" -c++ -python "-I${saline_SOURCE_DIR}/include"
      -outdir "${CMAKE_CURRENT_BINARY_DIR}"
      -o "${CMAKE_CURRENT_BINARY_DIR}/SalinePy_wrap.cxx"
      "${CMAKE_CURRENT_SOURCE_DIR}/SalinePy.i"
  OUTPUT
    SalinePy_wrap.cxx
    SalinePy.py
  DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/SalinePy.i"
    ${public_headers}
  VERBATIM
)
add_custom_target(SalinePy DEPENDS
  "${CMAKE_CURRENT_BINARY_DIR}/SalinePy_wrap.cxx"
  "${CMAKE_CURRENT_BINARY_DIR}/SalinePy.py"
)
set_property(TARGET SalinePy PROPERTY SALINE_PYTHON_EXECUTABLE "${Python_EXECUTABLE}")

# Separate setuptools caches and output wheels for multi-configuration generators.
if(CMAKE_CONFIGURATION_TYPES)
  set(python_build_dir "${CMAKE_CURRENT_BINARY_DIR}/package/$<CONFIG>")
  set(SalinePy_WHEEL_DIR "${CMAKE_CURRENT_BINARY_DIR}/dist/$<CONFIG>")
  set(python_configurations ${CMAKE_CONFIGURATION_TYPES})
else()
  set(python_build_dir "${CMAKE_CURRENT_BINARY_DIR}/package")
  set(SalinePy_WHEEL_DIR "${CMAKE_CURRENT_BINARY_DIR}/dist")
  set(python_configurations ${CMAKE_BUILD_TYPE})
endif()
set_property(TARGET SalinePy PROPERTY SALINE_WHEEL_DIR "${SalinePy_WHEEL_DIR}")
set(python_config_flags "")
set(python_config_link_flags "")
foreach(config IN LISTS python_configurations)
  string(TOUPPER "${config}" upper_config)
  string(APPEND python_config_flags "$<$<CONFIG:${config}>:${CMAKE_CXX_FLAGS_${upper_config}}>")
  string(APPEND python_config_link_flags "$<$<CONFIG:${config}>:${CMAKE_MODULE_LINKER_FLAGS_${upper_config}}>")
endforeach()

# Link the same CMake-built core objects, including optional HDF5 dependencies.
set(python_extra_objects "$<TARGET_OBJECTS:saline-cpp>")
set(python_libraries "")
if(saline_ENABLE_hdf5)
  foreach(library IN LISTS HDF5_LIBRARIES)
    if(TARGET "${library}")
      list(APPEND python_extra_objects "$<TARGET_FILE:${library}>")
    elseif(IS_ABSOLUTE "${library}")
      list(APPEND python_extra_objects "${library}")
    else()
      list(APPEND python_libraries "${library}")
    endif()
  endforeach()
endif()
configure_file(setup.py "${CMAKE_CURRENT_BINARY_DIR}/setup.py.in" @ONLY)
file(GENERATE OUTPUT "${python_build_dir}/setup.py"
  INPUT "${CMAKE_CURRENT_BINARY_DIR}/setup.py.in"
)

set(python_build_environment
  "CC=${CMAKE_CXX_COMPILER}"
  "CXX=${CMAKE_CXX_COMPILER}"
)
if(APPLE)
  if(CMAKE_OSX_DEPLOYMENT_TARGET)
    set(python_deployment_target "${CMAKE_OSX_DEPLOYMENT_TARGET}")
  else()
    # CMake's native objects default to the host OS, whereas setuptools may
    # otherwise tag the wheel with the older OS used to build Python itself.
    execute_process(COMMAND sw_vers -productVersion
      OUTPUT_VARIABLE python_deployment_target OUTPUT_STRIP_TRAILING_WHITESPACE
      COMMAND_ERROR_IS_FATAL ANY
    )
  endif()
  list(APPEND python_build_environment "MACOSX_DEPLOYMENT_TARGET=${python_deployment_target}")
  if(CMAKE_OSX_ARCHITECTURES)
    set(python_arch_flags "")
    foreach(arch IN LISTS CMAKE_OSX_ARCHITECTURES)
      string(APPEND python_arch_flags " -arch ${arch}")
    endforeach()
    list(APPEND python_build_environment "ARCHFLAGS=${python_arch_flags}")
  endif()
endif()

# A successful stamp makes repeated builds a no-op. Clean setuptools' wrapper
# cache on rebuild so changed headers, options and core objects cannot go stale.
add_custom_command(
  OUTPUT "${python_build_dir}/wheel.stamp"
  COMMAND ${CMAKE_COMMAND} -E remove_directory "${python_build_dir}/build"
  COMMAND ${CMAKE_COMMAND} -E remove_directory "${SalinePy_WHEEL_DIR}"
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    "${CMAKE_CURRENT_SOURCE_DIR}/README.md"
    "${CMAKE_CURRENT_SOURCE_DIR}/setup.cfg"
    "${saline_SOURCE_DIR}/LICENSE"
    "${CMAKE_CURRENT_BINARY_DIR}/SalinePy.py"
    "${CMAKE_CURRENT_BINARY_DIR}/SalinePy_wrap.cxx"
    "${python_build_dir}"
  COMMAND ${CMAKE_COMMAND} -E env ${python_build_environment}
    "${Python_EXECUTABLE}" -m build --wheel --outdir "${SalinePy_WHEEL_DIR}"
  COMMAND ${CMAKE_COMMAND} -E touch "${python_build_dir}/wheel.stamp"
  DEPENDS SalinePy saline-cpp ${python_extra_objects}
    "${CMAKE_CURRENT_BINARY_DIR}/SalinePy_wrap.cxx"
    "${CMAKE_CURRENT_BINARY_DIR}/SalinePy.py"
    "${python_build_dir}/setup.py"
    "${CMAKE_CURRENT_SOURCE_DIR}/README.md"
    "${CMAKE_CURRENT_SOURCE_DIR}/setup.cfg"
    "${saline_SOURCE_DIR}/LICENSE"
    ${public_headers}
  WORKING_DIRECTORY "${python_build_dir}"
  VERBATIM
)
add_custom_target(SalinePy_wheel DEPENDS "${python_build_dir}/wheel.stamp")

# Python tests exercise a wheel, so a normal test-enabled build prepares one.
if(saline_ENABLE_tests)
  add_custom_target(SalinePy_test_wheel ALL DEPENDS SalinePy_wheel)
endif()

# Native installation also works when the optional wheel has not been built.
install(
  DIRECTORY "${SalinePy_WHEEL_DIR}/"
  DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/${PROJECT_NAME}/python/dist"
  COMPONENT saline_python
  OPTIONAL
  FILES_MATCHING PATTERN "*.whl"
)
