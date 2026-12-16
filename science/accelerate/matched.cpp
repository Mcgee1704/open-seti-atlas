// Lossless screening for the 49-row blc26 shape search. Build with
// -O3 -march=native -ffp-contract=off -fopenmp-simd, without fast math.
#include <algorithm>
#include <array>
#include <immintrin.h>
#include <cmath>
#include <limits>
#include <vector>

namespace {
constexpr std::array<int, 7> durations = {2, 3, 4, 6, 8, 12, 16};
constexpr int rows = 49, taps = 15;

template<class T>
void filter(const float* spectrum, int cols, const int* starts, const T* kernels,
            int trials, T* prefix) {
    for (int row = 0; row < rows; ++row) {
        const float* src = spectrum + row * cols + starts[row];
        const T* kernel = kernels + row * taps;
        const T* prev = prefix + row * trials;
        T* next = prefix + (row + 1) * trials;
        if constexpr (sizeof(T) == 4) {
            // Four independent accumulators hide FMA latency. The input stride
            // and output tile are fixed by the shape checks at the ABI boundary.
            for (int col = 0; col < trials; col += 32) {
                __m256 sums[4] = {};
                #pragma GCC unroll 15
                for (int k = 0; k < taps; ++k) {
                    const auto w = _mm256_set1_ps(kernel[k]);
                    #pragma GCC unroll 4
                    for (int a = 0; a < 4; ++a)
                        sums[a] = _mm256_fmadd_ps(_mm256_loadu_ps(src + col + k + a * 8),
                                                  w, sums[a]);
                }
                for (int a = 0; a < 4; ++a) {
                    int i = col + a * 8;
                    _mm256_storeu_ps(next + i, _mm256_add_ps(_mm256_loadu_ps(prev + i), sums[a]));
                }
            }
        } else {
            #pragma omp simd
            for (int col = 0; col < trials; ++col) {
                double acc = 0;
                #pragma GCC unroll 15
                for (int k = 0; k < taps; ++k)
                    acc += src[col + k] * kernel[k];
                next[col] = prev[col] + acc;
            }
        }
    }
}

template<class T>
T peak(const T* high, const T* low, int n) {
    T v = -std::numeric_limits<T>::infinity();
    #pragma omp simd reduction(max:v)
    for (int i = 0; i < n; ++i)
        v = std::max(v, high[i] - low[i]);
    return v;
}
}

extern "C" int strongest_matched(const float* spectrum, int n, int cols,
                                 const int* starts, const double* weights,
                                 int paths, int width, int trials, double* out) {
    if (n != rows || width != taps || trials != 1024 || cols != 1801 || paths != 162)
        return 1;
    for (int i = 0; i < rows * cols; ++i)
        if (!(std::abs(spectrum[i]) <= 24)) return 3;
    std::vector<float> coarse_weights(paths * rows * taps);
    for (int i = 0; i < paths * rows; ++i) {
        if (starts[i] < 0 || starts[i] > cols - trials - taps + 1) return 2;
        double norm = 0;
        for (int k = i * taps; k < (i + 1) * taps; ++k) {
            norm += std::abs(weights[k]);
            coarse_weights[k] = weights[k];
        }
        if (!(norm <= 4.0)) return 4;
    }

    // One score combines two prefixes with absolute contribution <= 2*49*24*4.
    // Including weight conversion, 15 FMAs, 49 prefix additions and the final
    // subtraction, 67 roundings at u=2^-24 give < 0.038 absolute error. Division
    // by sqrt(length) uses double. Allow 0.05, including FP64 and subnormal error.
    constexpr double guard = 0.05;
    std::vector<float> coarse((rows + 1) * trials, 0);
    std::vector<double> exact((rows + 1) * trials, 0);
    double best = -std::numeric_limits<double>::infinity();
    for (int path = 0; path < paths; ++path) {
        const int offset = path * rows;
        filter(spectrum, cols, starts + offset, coarse_weights.data() + offset * taps,
               trials, coarse.data());
        bool possible = false;
        for (int length : durations) {
            const float p = peak(coarse.data() + length * trials, coarse.data(),
                                 (rows - length + 1) * trials);
            if (p / std::sqrt(double(length)) + guard >= best) {
                possible = true;
                break;
            }
        }
        if (!possible) continue;
        filter(spectrum, cols, starts + offset, weights + offset * taps, trials, exact.data());
        // Reference precision, order and tie-breaking for every possible winner.
        for (int length : durations) {
            const double scale = std::sqrt(double(length));
            for (int row = 0; row <= rows - length; ++row) {
                const double* lo = exact.data() + row * trials;
                const double* hi = lo + length * trials;
                const double p = peak(hi, lo, trials);
                if (p / scale > best) {
                    int col = 0;
                    while (col < trials && hi[col] - lo[col] != p) ++col;
                    if (col == trials) return 5;
                    best = p / scale;
                    out[0] = best;
                    out[1] = path;
                    out[2] = row;
                    out[3] = col;
                    out[4] = length;
                }
            }
        }
    }
    return 0;
}
