################################################################################
#                                                                              #
#             SALINE TriBITS Project and Package CMakeLists.txt File           #
#             Molten Salt Thermophysical Properties Interpolation              #
################################################################################
message("configuring python wrappers")

# Have to have these in order to generate the wrappers
find_package(Python 3.8 REQUIRED COMPONENTS Interpreter Development.SABIModule)
find_package(SWIG REQUIRED)

# Generate both SWIG outputs with explicit interface and header dependencies.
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
Python_add_library(_SalinePy MODULE USE_SABI 3.8 WITH_SOABI
  "${CMAKE_CURRENT_BINARY_DIR}/SalinePy_wrap.cxx"
)
# Python 3.15 adds platform-qualified ABI3 suffixes (e.g. .abi3-darwin.so),
# but our CPython 3.8+ wheel must also load on older interpreters.
if(Python_SOSABI MATCHES "^abi3-")
  set_target_properties(_SalinePy PROPERTIES SUFFIX ".abi3${CMAKE_SHARED_MODULE_SUFFIX}")
endif()
target_link_libraries(_SalinePy PRIVATE saline-cpp)
# Match the core's private header requirements as well as its public interface.
target_include_directories(_SalinePy PRIVATE
  "$<TARGET_PROPERTY:saline-cpp,INCLUDE_DIRECTORIES>"
)
target_compile_definitions(_SalinePy PRIVATE
  "$<TARGET_PROPERTY:saline-cpp,COMPILE_DEFINITIONS>"
)
target_compile_options(_SalinePy PRIVATE
  "$<TARGET_PROPERTY:saline-cpp,COMPILE_OPTIONS>"
)
# The wheel copies the module directly, so do not embed build-tree RPATHs.
set_target_properties(_SalinePy PROPERTIES
  DEBUG_POSTFIX ""
  LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/module/$<CONFIG>"
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/module/$<CONFIG>"
  BUILD_WITH_INSTALL_RPATH TRUE
  INSTALL_RPATH ""
)
add_custom_target(SalinePy DEPENDS _SalinePy "${CMAKE_CURRENT_BINARY_DIR}/SalinePy.py")
set_property(TARGET SalinePy PROPERTY SALINE_PYTHON_EXECUTABLE "${Python_EXECUTABLE}")

# Keep packaging projects and output wheels separate for each configuration.
if(CMAKE_CONFIGURATION_TYPES)
  set(python_build_dir "${CMAKE_CURRENT_BINARY_DIR}/package/$<CONFIG>")
  set(SalinePy_WHEEL_DIR "${CMAKE_CURRENT_BINARY_DIR}/dist/$<CONFIG>")
else()
  set(python_build_dir "${CMAKE_CURRENT_BINARY_DIR}/package")
  set(SalinePy_WHEEL_DIR "${CMAKE_CURRENT_BINARY_DIR}/dist")
endif()
set_property(TARGET SalinePy PROPERTY SALINE_WHEEL_DIR "${SalinePy_WHEEL_DIR}")

# The backend only installs the already-built extension and proxy into a wheel;
# it never recursively configures or recompiles the full Saline project.
configure_file(pyproject.toml.in "${CMAKE_CURRENT_BINARY_DIR}/pyproject.toml.in" @ONLY)
file(GENERATE OUTPUT "${python_build_dir}/pyproject.toml"
  INPUT "${CMAKE_CURRENT_BINARY_DIR}/pyproject.toml.in"
)
configure_file(WheelCMakeLists.txt.in "${CMAKE_CURRENT_BINARY_DIR}/WheelCMakeLists.txt.in" @ONLY)
file(GENERATE OUTPUT "${python_build_dir}/CMakeLists.txt"
  INPUT "${CMAKE_CURRENT_BINARY_DIR}/WheelCMakeLists.txt.in"
)

set(python_build_environment "")
if(APPLE)
  if(CMAKE_OSX_DEPLOYMENT_TARGET)
    set(python_deployment_target "${CMAKE_OSX_DEPLOYMENT_TARGET}")
  else()
    # Match the native objects' host-OS default instead of Python's build OS.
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

# Reassemble the wheel only when the native extension or package inputs change.
add_custom_command(
  OUTPUT "${python_build_dir}/wheel.stamp"
  COMMAND ${CMAKE_COMMAND} -E remove_directory "${SalinePy_WHEEL_DIR}"
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    "${CMAKE_CURRENT_SOURCE_DIR}/README.md"
    "${saline_SOURCE_DIR}/LICENSE"
    "${python_build_dir}"
  COMMAND ${CMAKE_COMMAND} -E env ${python_build_environment}
    "${Python_EXECUTABLE}" -m build --wheel --outdir "${SalinePy_WHEEL_DIR}"
  COMMAND ${CMAKE_COMMAND} -E touch "${python_build_dir}/wheel.stamp"
  DEPENDS SalinePy _SalinePy
    "${CMAKE_CURRENT_BINARY_DIR}/SalinePy.py"
    "${python_build_dir}/pyproject.toml"
    "${python_build_dir}/CMakeLists.txt"
    "${CMAKE_CURRENT_SOURCE_DIR}/README.md"
    "${saline_SOURCE_DIR}/LICENSE"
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
