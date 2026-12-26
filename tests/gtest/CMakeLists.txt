# Host-Tests fuer C und C++ mit GoogleTest. Aufruf ueber das Makefile im Projektstamm.
cmake_minimum_required(VERSION 3.21)
project(amr_gtest LANGUAGES C CXX)

# NORM waehlt den Standard der geprueften Sprache. Die Firmware selbst nutzt C++17.
set(CMAKE_C_STANDARD 17)
set(CMAKE_CXX_STANDARD 17)
if(NORM MATCHES "^c(17|23)$")
    set(CMAKE_C_STANDARD "${CMAKE_MATCH_1}")
elseif(NORM MATCHES "^cpp(17|20)$")
    set(CMAKE_CXX_STANDARD "${CMAKE_MATCH_1}")
else()
    message(FATAL_ERROR "NORM muss c17, c23, cpp17 oder cpp20 sein. Aufruf: make test-c oder make test-cpp")
endif()
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON) # fuer clang-tidy

find_package(GTest CONFIG REQUIRED) # macOS: brew install googletest
include(GoogleTest)
enable_testing()
add_compile_options(-g -Wall -Wextra -Werror -UNDEBUG)
if(MODUS STREQUAL "asan")
    add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer
                        -fno-sanitize-recover=undefined)
    add_link_options(-fsanitize=address,undefined)
elseif(MODUS STREQUAL "coverage")
    add_compile_options(-fprofile-instr-generate -fcoverage-mapping)
    add_link_options(-fprofile-instr-generate)
endif()

set(MCU "${CMAKE_CURRENT_SOURCE_DIR}/../../amr/mcu_firmware")
set(NACHBILDUNG "${CMAKE_CURRENT_SOURCE_DIR}/../firmware")

# Aus der DBC erzeugter C-Code, wird als C uebersetzt.
add_library(can_dbc STATIC "${MCU}/common/can/amr_vehicle.c")
target_include_directories(can_dbc PUBLIC "${MCU}/common/can")

function(add_gtest name)
    add_executable(${name} ${name}.cpp)
    target_link_libraries(${name} PRIVATE can_dbc GTest::gtest_main)
    gtest_discover_tests(${name} TEST_PREFIX "${NORM}." DISCOVERY_MODE PRE_TEST)
endfunction()

if(NORM MATCHES "^cpp")
    # Beide Knoten haben eine eigene Klasse TwaiCan, deshalb zwei Programme.
    foreach(node drive sensor)
        add_gtest(${node}_test)
        # Vorhandene Pruefprogramme aus tests/test_firmware.py, hier auch mit C++20 und ASan.
        add_executable(${node}_node "${NACHBILDUNG}/${node}_node.cpp")
        add_test(NAME "${NORM}.Firmware.${node}_node" COMMAND ${node}_node)
        foreach(target ${node}_test ${node}_node)
            target_include_directories(${target} PRIVATE
                "${NACHBILDUNG}" "${MCU}/common" "${MCU}/${node}_node/include")
        endforeach()
    endforeach()
else()
    add_gtest(can_code_test)
endif()
