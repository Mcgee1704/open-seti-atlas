// Unit-energy truncated chirp kernels on a half-bin offset frequency lattice.
// The input has a cyclic guard on both sides. No writes to the original FFT.
#include <cstdint>
#include <cmath>

struct Sample { float re, im; };
struct Weight { double re, im; };

static double power(const Sample* x, const Weight* w, int n) {
    double re=0.0, im=0.0;
    #pragma omp simd reduction(+:re,im)
    for (int i=0; i<n; ++i) {
        re += x[i].re*w[i].re - x[i].im*w[i].im;
        im += x[i].re*w[i].im + x[i].im*w[i].re;
    }
    return re*re + im*im;
}

extern "C" int accumulate(const Sample* fft, int length, int width, int groups,
                          const Weight* kernel, int radius, const int32_t* at,
                          int steps, double* output) {
    if (length<=0 || width<=0 || groups<=0 || int64_t(width)*groups!=length
        || radius<=0 || radius>=length/2 || steps<=0) return 1;
    const int size=2*radius+1;
    for (int g=0; g<groups; ++g) {
        for (int r=0; r<steps; ++r) {
            int k=r*groups+g;
            int local=at[k];
            if (local<0 || local>=width) return 2;
            for (int side=0; side<2; ++side) {
                int bin=local+side-1;
                if (bin<0) continue;
                // The first sample is center - radius in the logical spectrum.
                output[2*k+side]+=power(fft+g*width+bin,kernel+size*r,size)/length;
            }
        }
    }
    return 0;
}
