# ИСИПИ · Протокол Удержания — сборка без CMake (прямой вызов компилятора)
CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -fPIC -Iinclude
BUILD := build

.PHONY: all test clean

all: $(BUILD)/libisipi.so $(BUILD)/libisipi.a $(BUILD)/isipi_cli $(BUILD)/isipi_tests

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/engine.o: src/engine.cpp include/isipi/engine.h | $(BUILD)
	$(CXX) $(CXXFLAGS) -c $< -o $@

$(BUILD)/c_api.o: src/c_api.cpp include/isipi/engine.h | $(BUILD)
	$(CXX) $(CXXFLAGS) -c $< -o $@

$(BUILD)/libisipi.so: $(BUILD)/engine.o $(BUILD)/c_api.o
	$(CXX) -shared -o $@ $^

$(BUILD)/libisipi.a: $(BUILD)/engine.o $(BUILD)/c_api.o
	ar rcs $@ $^

$(BUILD)/isipi_cli: cli.cpp $(BUILD)/engine.o | $(BUILD)
	$(CXX) $(CXXFLAGS) $< $(BUILD)/engine.o -o $@

$(BUILD)/isipi_tests: tests/test_engine.cpp $(BUILD)/engine.o | $(BUILD)
	$(CXX) $(CXXFLAGS) $< $(BUILD)/engine.o -o $@

test: $(BUILD)/isipi_tests
	./$(BUILD)/isipi_tests

clean:
	rm -rf $(BUILD)
