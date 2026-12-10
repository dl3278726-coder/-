cmake_minimum_required(VERSION 3.16)
project(isipi_protocol LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# --- движок (статическая + разделяемая библиотека) ---
add_library(isipi_engine_obj OBJECT src/engine.cpp)
target_include_directories(isipi_engine_obj PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)

add_library(isipi SHARED src/c_api.cpp $<TARGET_OBJECTS:isipi_engine_obj>)
target_include_directories(isipi PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
set_target_properties(isipi PROPERTIES OUTPUT_NAME "isipi")

add_library(isipi_static STATIC src/c_api.cpp $<TARGET_OBJECTS:isipi_engine_obj>)
target_include_directories(isipi_static PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)

# --- текстовый клиент ---
add_executable(isipi_cli cli.cpp $<TARGET_OBJECTS:isipi_engine_obj>)
target_include_directories(isipi_cli PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)

# --- тесты ---
add_executable(isipi_tests tests/test_engine.cpp $<TARGET_OBJECTS:isipi_engine_obj>)
target_include_directories(isipi_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
enable_testing()
add_test(NAME isipi_tests COMMAND isipi_tests)

install(TARGETS isipi isipi_static isipi_cli
        LIBRARY DESTINATION lib ARCHIVE DESTINATION lib RUNTIME DESTINATION bin)
install(DIRECTORY include/ DESTINATION include)
