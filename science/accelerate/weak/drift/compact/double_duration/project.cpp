// One in-place FFT per polarization, then local unit-norm matched filters.
// The caller supplies n+2048 complex samples of scratch space.
#include <cstdint>
#include <cstring>
#include <fftw3.h>

namespace {
constexpr int pad = 1024;
constexpr int span = 2 * pad + 1;
constexpr int limit = 160;
constexpr int half = 3;
constexpr int width = 2 * half + 1;
constexpr int stride = width * width;

inline double power(const fftwf_complex* spectrum, const double* coeff, int radius) {
    double real = 0, imag = 0;
    #pragma omp simd reduction(+:real,imag)
    for (int i = -radius; i <= radius; i++) {
        const double a = spectrum[i][0], b = spectrum[i][1];
        const double c = coeff[2*i], d = coeff[2*i+1];
        real += a*c - b*d;
        imag += a*d + b*c;
    }
    return real * real + imag * imag;
}
}

extern "C" int project(int n, int groups, const int8_t* samples, fftwf_complex* scratch,
                       const double* weights, const int32_t* anchors,
                       double* sums, double* scores) {
    if (n <= 2*pad || n > 200000000 || groups <= 0 || groups > 100000 ||
        n % groups || !samples || !scratch || !weights || !anchors ||
        !sums || !scores) return 1;
    auto* x = scratch + pad;
    fftwf_plan plan = fftwf_plan_dft_1d(n, x, x, FFTW_FORWARD, FFTW_ESTIMATE);
    if (!plan) return 2;
    const int bins = n / groups;
    for (int pol = 0; pol < 2; pol++) {
        for (int i = 0; i < n; i++) {
            x[i][0] = samples[4*i+2*pol];
            x[i][1] = samples[4*i+2*pol+1];
        }
        fftwf_execute(plan);
        std::memcpy(scratch, x+n-pad, pad*sizeof(*x));
        std::memcpy(x+n, x, pad*sizeof(*x));
        for (int g = 0; g < groups; g++) {
            double total = 0;
            for (int i = g*bins; i < (g+1)*bins; i++) {
                double a = x[i][0], b = x[i][1];
                total += a*a + b*b;
            }
            sums[g] += total;
            for (int s = 2*g; s < 2*g+2; s++) {
                for (int a = 0; a < width; a++) {
                    int64_t rate = int64_t(anchors[2*s+1]) + a - half;
                    if (rate < -limit || rate > limit) continue;
                    auto* h = weights + 2*((rate+limit)*span + pad);
                    for (int b = 0; b < width; b++) {
                        int64_t k = int64_t(anchors[2*s]) + b - half;
                        if (k < 0 || k >= bins) continue;
                        const int pos = s*stride + a*width + b;
                        const auto* slice = x + g*bins + k;
                        scores[pos] += power(slice, h, 512);
                        scores[pos + 2*groups*stride] += power(slice, h, 1024);
                    }
                }
            }
        }
    }
    fftwf_destroy_plan(plan);
    return 0;
}
