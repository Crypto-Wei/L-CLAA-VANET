CXX = clang++
OPT ?= -O3
CFLAGS = -std=c++20 $(OPT) -Wall -Wextra -Wpedantic -Isrc -Itests
HEADERS := $(wildcard src/*.hpp tests/*.hpp)
LIBS = -framework Accelerate
PREFIX ?= /opt/homebrew
NTL_PREFIX ?= $(PREFIX)
GMP_PREFIX ?= $(PREFIX)
.PHONY: all check check-full
all: lclaa
lclaa: src/main.cpp $(HEADERS)
	$(CXX) $(CFLAGS) src/main.cpp $(LIBS) -o $@
lclaa-ntl: src/main.cpp $(HEADERS)
	$(CXX) $(CFLAGS) -DUSE_NTL -isystem "$(NTL_PREFIX)/include" -isystem "$(GMP_PREFIX)/include" src/main.cpp $(LIBS) -L"$(NTL_PREFIX)/lib" -L"$(GMP_PREFIX)/lib" -lntl -lgmp -o $@
lclaa-san: src/main.cpp $(HEADERS)
	$(CXX) -std=c++20 -Isrc -Itests -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer src/main.cpp $(LIBS) -o $@
check: lclaa
	./lclaa test small
check-full: lclaa
	./lclaa test full
