// Unit-norm spectral filtering followed by a rectangular time-window sum.
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <vector>

extern "C" int strongest_matched(const float* spectrum, int rows, int cols,
                                 const int* starts, const double* weights,
                                 int paths, int taps, int trials, double* out) {
    constexpr std::array<int, 7> durations = {2, 3, 4, 6, 8, 12, 16};
    if (rows < durations.back() || cols < trials || taps < 1) return 1;
    std::vector<double> prefix((rows + 1) * trials, 0.0);
    std::vector<double> filtered(trials);
    double best = -std::numeric_limits<double>::infinity();
    for (int path = 0; path < paths; ++path) {
        for (int row = 0; row < rows; ++row) {
            const int index = path * rows + row;
            const int left = starts[index];
            if (left < 0 || left + trials + taps - 1 > cols) return 2;
            std::fill(filtered.begin(), filtered.end(), 0.0);
            for (int k = 0; k < taps; ++k) {
                const double wk = weights[index * taps + k];
                const float* samples = spectrum + row * cols + left + k;
                for (int col = 0; col < trials; ++col)
                    filtered[col] += wk * samples[col];
            }
            const double* prev = prefix.data() + row * trials;
            double* next = prefix.data() + (row + 1) * trials;
            for (int col = 0; col < trials; ++col)
                next[col] = prev[col] + filtered[col];
        }
        for (int length : durations) {
            const double scale = std::sqrt(static_cast<double>(length));
            for (int row = 0; row <= rows - length; ++row) {
                const double* low = prefix.data() + row * trials;
                const double* high = prefix.data() + (row + length) * trials;
                double peak = -std::numeric_limits<double>::infinity();
                #pragma omp simd reduction(max:peak)
                for (int col = 0; col < trials; ++col)
                    peak = std::max(peak, high[col] - low[col]);
                if (peak / scale > best) {
                    int col = 0;
                    while (col < trials && high[col] - low[col] != peak) ++col;
                    if (col == trials) return 3;
                    best = peak / scale;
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
