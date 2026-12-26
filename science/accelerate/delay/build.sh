#!/bin/bash
set -eu
mkdir -p "$1"
g++ -std=c++17 -O3 -march=native -fopenmp -fPIC -shared "$(dirname "$0")/engine.cpp" -lfftw3_threads -lfftw3 -o "$1/delay.so"
