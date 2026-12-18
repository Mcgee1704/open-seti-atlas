// Chirp-correct signed time-domain voltage samples with a double recurrence.
// The two polarizations add in power after their independent complex FFTs.
#include <cstdint>
#include <cmath>
#include <fftw3.h>

namespace {
constexpr int piece = 4096;
constexpr double pi = 3.14159265358979323846;
struct Phase {
    double real, imag;
    explicit Phase(double phi) : real(std::cos(phi)), imag(std::sin(phi)) {}
    inline void advance(const Phase& step) {
        double a = real*step.real-imag*step.imag;
        imag = real*step.imag+imag*step.real;
        real = a;
    }
};
}

extern "C" int plane(int n, int rate, const int8_t* src, fftwf_complex* x, double* power) {
    if (n < piece || n % piece || n > 100000000 || rate < -16 || rate > 16 ||
        !src || !x || !power) return 1;
    auto plan=fftwf_plan_dft_1d(n,x,x,FFTW_FORWARD,FFTW_ESTIMATE);
    if (!plan) return 2;
    const double scale = -pi * rate;
    const Phase turn(2*scale/n/n);
    for (int pol=0; pol<2; ++pol) {
        for (int start=0; start<n; start+=piece) {
            double u=double(start)/n-0.5;
            Phase ph(scale*u*u);
            Phase step(scale*(2*u+1.0/n)/n);
            for (int i=start; i<start+piece; ++i) {
                double a=src[4*i+pol*2], b=src[4*i+pol*2+1];
                x[i][0]=a*ph.real-b*ph.imag;
                x[i][1]=a*ph.imag+b*ph.real;
                ph.advance(step);
                step.advance(turn);
            }
        }
        fftwf_execute(plan);
        for (int i=0; i<n; ++i) {
            double a=x[i][0], b=x[i][1];
            double v=(a*a+b*b)/n;
            power[i]=pol ? power[i]+v : v;
        }
    }
    fftwf_destroy_plan(plan);
    return 0;
}
