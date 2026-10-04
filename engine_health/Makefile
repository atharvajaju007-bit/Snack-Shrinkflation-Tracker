CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra
HDRS = $(wildcard src/*.hpp)
all: health
health: src/main.cpp $(HDRS)
	$(CXX) $(CXXFLAGS) -o $@ src/main.cpp
test_health: tests/test_health.cpp $(HDRS)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/test_health.cpp
test: test_health health
	./test_health
	./health sample /tmp/health_sample_out.json
clean:
	rm -f health test_health
