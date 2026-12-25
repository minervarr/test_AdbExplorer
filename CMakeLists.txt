# test_AdbExplorer: checks of the adbnav script (python/curses, needs a real phone for real use).
# The program lives in a SIBLING repository (src_AdbExplorer); the documentation in doc_AdbExplorer.
# The original repository had NO tests ("check syntax with python -m py_compile adbnav"); the tests here are
# that syntax check plus unit/smoke tests that use a FAKE `adb` (no phone needed).
#
#   cmake -S test_AdbExplorer -B build && ctest --test-dir build --output-on-failure
cmake_minimum_required(VERSION 3.22)
project(adbexplorer_tests VERSION 1.0.0 LANGUAGES NONE)

set(AE2_SRC_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../src_AdbExplorer" CACHE PATH
    "Path of the AdbExplorer program repository (src_AdbExplorer)")
set(AE2_DOC_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../doc_AdbExplorer" CACHE PATH
    "Path of the AdbExplorer documentation repository (doc_AdbExplorer)")
get_filename_component(AE2_SRC_DIR "${AE2_SRC_DIR}" ABSOLUTE BASE_DIR "${CMAKE_BINARY_DIR}")
get_filename_component(AE2_DOC_DIR "${AE2_DOC_DIR}" ABSOLUTE BASE_DIR "${CMAKE_BINARY_DIR}")
if(NOT EXISTS "${AE2_SRC_DIR}/adbnav")
  message(FATAL_ERROR
    "test_AdbExplorer: the program (src_AdbExplorer) was not found at '${AE2_SRC_DIR}'.\n"
    "Clone/place src_AdbExplorer next to test_AdbExplorer, or pass -DAE2_SRC_DIR=/path/to/src_AdbExplorer.")
endif()
if(NOT EXISTS "${AE2_DOC_DIR}/docs/manual")
  message(STATUS "test_AdbExplorer: doc_AdbExplorer not found at '${AE2_DOC_DIR}' (no test needs it).")
endif()

find_package(Python3 REQUIRED COMPONENTS Interpreter)
enable_testing()

# 1. Original check: `python -m py_compile adbnav` (bytecode goes to the build dir, not into src_).
add_test(NAME adbnav_syntax
         COMMAND ${Python3_EXECUTABLE} -c
           "import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)"
           "${AE2_SRC_DIR}/adbnav" "${CMAKE_CURRENT_BINARY_DIR}/adbnav.pyc")

# 2. Unit/smoke tests with a fake adb.
add_test(NAME adbnav_unit
         COMMAND ${Python3_EXECUTABLE} -B -m unittest discover -v -s ${CMAKE_CURRENT_SOURCE_DIR}/tests)
set_tests_properties(adbnav_unit PROPERTIES ENVIRONMENT "AE2_SRC_DIR=${AE2_SRC_DIR}")
