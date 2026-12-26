// Raw linear dot products. The caller centers the samples and normalizes both paths.
#include <algorithm>
#include <cmath>
#include <fftw3.h>
#include <omp.h>
#include <mutex>
#include <vector>

extern "C" void direct(const double *x, int n, double *out, int threads) {
    #pragma omp parallel for schedule(static, 8) num_threads(threads)
    for (int k = 1; k <= n/2; ++k) {
        double dot = 0;
        #pragma omp simd reduction(+:dot)
        for (int i = 0; i < n-k; ++i) dot += x[i]*x[i+k];
        out[k-1] = dot;
    }
}

extern "C" int fast(const double *x, int n, double *out, int threads) {
    static std::mutex planner;
    std::lock_guard<std::mutex> guard(planner);
    if (!fftw_init_threads()) return 1;
    fftw_plan_with_nthreads(threads);
    const int m = 2*n;
    auto *buf = fftw_alloc_real(m+2);
    if (!buf) return 2;
    auto *spec = reinterpret_cast<fftw_complex *>(buf);
    auto forward = fftw_plan_dft_r2c_1d(m,buf,spec,FFTW_ESTIMATE);
    auto backward = fftw_plan_dft_c2r_1d(m,spec,buf,FFTW_ESTIMATE);
    if (forward && backward) {
        std::copy(x,x+n,buf);
        std::fill(buf+n,buf+m,0.);
        fftw_execute(forward);
        #pragma omp parallel for num_threads(threads)
        for(int j=0;j<=n;++j) {
            double a=spec[j][0], b=spec[j][1];
            spec[j][0]=a*a+b*b;
            spec[j][1]=0;
        }
        fftw_execute(backward);
        for (int k=1;k<=n/2;++k) out[k-1]=buf[k]/m;
    }
    int status = forward && backward ? 0 : 3;
    if (forward) fftw_destroy_plan(forward);
    if (backward) fftw_destroy_plan(backward);
    fftw_free(buf);
    return status;
}

// Both timing paths share the same conversion. Squaring a byte fits in int.
extern "C" void project(const signed char *raw, int n, double *intensity, double *ratio, int threads) {
    #pragma omp parallel for num_threads(threads)
    for (int i=0;i<n;++i) {
        const auto *v=raw+4LL*i;
        const int x=v[0]*v[0]+v[1]*v[1], y=v[2]*v[2]+v[3]*v[3];
        intensity[i]=std::log1p(double(x+y));
        ratio[i]=x+y ? double(x-y)/(x+y) : 0.;
    }
}
