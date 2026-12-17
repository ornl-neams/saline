cmake_minimum_required(VERSION 3.16)
project(saline_installed_consumer LANGUAGES CXX)

# Start below Saline's required standard to check that its target supplies it.
set(CMAKE_CXX_STANDARD 11)
find_package(saline ${saline_test_version} EXACT CONFIG REQUIRED)
enable_testing()

foreach(style IN ITEMS qualified unqualified)
  add_executable(consumer_${style} main.cc)
  target_link_libraries(consumer_${style} PRIVATE saline::saline)
  if(style STREQUAL "qualified")
    target_compile_definitions(consumer_${style} PRIVATE SALINE_QUALIFIED_HEADERS)
  endif()
  add_test(NAME consumer_${style} COMMAND consumer_${style})
  if(WIN32)
    # Windows looks beside the executable for DLLs; do not depend on runner PATH.
    add_custom_command(TARGET consumer_${style} POST_BUILD
      COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "$<TARGET_FILE:saline::saline>" "$<TARGET_FILE_DIR:consumer_${style}>"
    )
  endif()
endforeach()

if(saline_test_fortran)
  enable_language(Fortran)
  add_executable(consumer_fortran main.f90)
  target_link_libraries(consumer_fortran PRIVATE saline::fortran)
  add_test(NAME consumer_fortran COMMAND consumer_fortran)
elseif(TARGET saline::fortran)
  message(FATAL_ERROR "Fortran target exported when Fortran support is disabled")
endif()
