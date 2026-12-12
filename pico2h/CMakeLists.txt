# Build do firmware do Pico 2 H com o Pico SDK.
# Compilado com o Pico SDK 2.3.1 (ver compilar.ps1).
#
# Antes de compilar:
#   1) copie pico_sdk_import.cmake da pasta external/ do Pico SDK para esta pasta
#   2) defina PICO_SDK_PATH apontando para o SDK
# Compilar:
#   cmake -B build -DPICO_BOARD=pico2
#   cmake --build build
cmake_minimum_required(VERSION 3.13)
include(pico_sdk_import.cmake)

project(pessoa_pico2h C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(pessoa_pico2h main.c modelo.c)
target_include_directories(pessoa_pico2h PRIVATE ${CMAKE_CURRENT_LIST_DIR})
target_link_libraries(pessoa_pico2h pico_stdlib m)

pico_enable_stdio_usb(pessoa_pico2h 1)
pico_enable_stdio_uart(pessoa_pico2h 0)
pico_add_extra_outputs(pessoa_pico2h)
