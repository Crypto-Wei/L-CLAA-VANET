CXX = clang++
CXXFLAGS = -std=c++20 -O3 -Wall -Wextra -Wpedantic
study: src/study.cpp $(wildcard src/*.hpp)
	$(CXX) $(CXXFLAGS) -Isrc src/study.cpp -framework Accelerate -o study
