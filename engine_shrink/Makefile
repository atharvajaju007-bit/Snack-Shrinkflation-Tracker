CXX = g++
CXXFLAGS = -Wall -Wextra -std=c++17

SRC_FILES = $(filter-out src/main.cpp, $(wildcard src/*.cpp))
MAIN_FILE = src/main.cpp
TEST_FILES = $(wildcard tests/*.cpp)

all: shrink

shrink: $(SRC_FILES) $(MAIN_FILE)
	$(CXX) $(CXXFLAGS) -o shrink $(SRC_FILES) $(MAIN_FILE)

test: $(SRC_FILES) $(TEST_FILES)
	$(CXX) $(CXXFLAGS) -o run_tests $(SRC_FILES) $(TEST_FILES)
	./run_tests

clean:
	rm -f shrink run_tests
