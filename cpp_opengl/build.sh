#!/bin/sh
# ИСИПИ · OpenGL 3.3 клиент — сборка без CMake.
# Зависимости (Debian/Ubuntu): sudo apt install libglfw3-dev libgl1-mesa-dev build-essential
set -e
cd "$(dirname "$0")"
command -v pkg-config >/dev/null && pkg-config --exists glfw3 || {
  echo "!! glfw3 не найден. Установите: sudo apt install libglfw3-dev libgl1-mesa-dev"
  exit 1
}
CXXFLAGS="-std=c++17 -O2 -Wall -Isrc -Ithird_party/glad/include -Ithird_party/stb"
gcc -std=c11 -O2 -Ithird_party/glad/include -c third_party/glad/src/glad.c -o third_party/glad/glad.o
g++ $CXXFLAGS -c src/main.cpp -o src/main.o
g++ src/main.o third_party/glad/glad.o -lglfw -lGL -lm -ldl -o isipi_gl
echo "OK: ./isipi_gl   (запускать из корня репозитория)"
