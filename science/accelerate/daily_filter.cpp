// Keep the reference ABI for the full daily blc26 search.
#define strongest_matched reference_search
#include "../discovery/followups/2026-12-13/matched.cpp"
#undef strongest_matched

#define strongest_matched screened_search
#include "matched.cpp"
#undef strongest_matched

#ifdef ATLAS_GPU
#include <atomic>
#include <cstdio>
extern "C" int gpu_search(const float*, int, int, const int*, const double*,
                          int, int, int, double*);
static std::atomic<bool> enabled{true};
extern "C" int gpu_enabled() { return enabled.load(); }
#endif

extern "C" int strongest_matched(const float* spectrum, int n, int cols,
                                 const int* starts, const double* weights,
                                 int paths, int width, int trials, double* out) {
#ifdef ATLAS_GPU
    if (enabled.load() && n == 49 && cols == 1801 && paths == 162 && width == 15 && trials == 1024) {
        int err = gpu_search(spectrum, n, cols, starts, weights, paths, width, trials, out);
        if (!err) return 0;
        if (enabled.exchange(false))
            std::fprintf(stderr, "OpenCL failed (%d), switching to CPU for this worker.\n", err);
    }
#endif
    if (screened_search(spectrum, n, cols, starts, weights, paths, width, trials, out) == 0)
        return 0;
    return reference_search(spectrum, n, cols, starts, weights, paths, width, trials, out);
}
