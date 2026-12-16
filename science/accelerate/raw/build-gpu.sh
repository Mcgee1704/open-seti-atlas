#!/usr/bin/env bash
set -eu
out=${1:?Output directory required}
here=$(dirname "$0")
mkdir -p "$out"
xxd -i -n screen_source "$here/screen.cl" > "$out/screen.h"
extra=()
if [[ "${2:-}" == "daily" ]]; then
    extra=(-DGPU_ENTRY=gpu_search -DATLAS_GPU "$here/../daily_filter.cpp")
fi
g++ -std=c++17 -O3 -march=native -ffp-contract=off -fopenmp-simd -Wall -Wextra -fPIC -shared \
    -I"$out" -I/opt/cuda/include "$here/gpu.cpp" "${extra[@]}" -lOpenCL -o "$out/gpu.so"
