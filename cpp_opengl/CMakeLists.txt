cmake_minimum_required(VERSION 3.16)
project(isipi_gl LANGUAGES CXX C)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

find_package(OpenGL REQUIRED)
find_package(glfw3 3.3 REQUIRED)

add_library(glad STATIC third_party/glad/src/glad.c)
target_include_directories(glad PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/third_party/glad/include)

add_executable(isipi_gl src/main.cpp)
target_include_directories(isipi_gl PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
    ${CMAKE_CURRENT_SOURCE_DIR}/third_party/glad/include
    ${CMAKE_CURRENT_SOURCE_DIR}/third_party/stb)
target_link_libraries(isipi_gl PRIVATE glad glfw OpenGL::GL m)

# math-тесты (не требуют GL/GLFW — запускаются даже без видеокарты)
add_executable(isipi_gl_math_tests math_tests.cpp)
target_include_directories(isipi_gl_math_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)
add_test(NAME math COMMAND isipi_gl_math_tests)
enable_testing()
