#!/usr/bin/env bash
set -eu
out=${1:?Specify a build directory}
mkdir -p "$out"
g++ -std=c++17 -O3 -march=native -ffp-contract=off -fopenmp -Wall -Wextra -fPIC -shared \
    -I/opt/cuda/include "$(dirname "$0")/node.cpp" -lOpenCL -lcrypto -o "$out/node.so"
