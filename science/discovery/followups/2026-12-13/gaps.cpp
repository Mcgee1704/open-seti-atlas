// Compare contiguous and six-of-eight temporal fits for a broadened spectral profile.
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <vector>

extern "C" int strongest_eight(const float* spectrum, int rows, int cols,
                               const int* starts, const double* weights, int paths,
                               int taps, int trials, double* output) {
    constexpr int duration = 8;
    if (rows < duration || trials < 1 || taps < 1) return 1;
    std::vector<double> filtered(rows * trials);
    std::array<double, 2> best;
    best.fill(-std::numeric_limits<double>::infinity());
    for (int path = 0; path < paths; ++path) {
        for (int row = 0; row < rows; ++row) {
            const int index = path * rows + row;
            const int left = starts[index];
            if (left < 0 || left + trials + taps - 1 > cols) return 2;
            double* dest = filtered.data() + row * trials;
            std::fill(dest, dest + trials, 0.0);
            for (int tap = 0; tap < taps; ++tap) {
                const double wk = weights[index * taps + tap];
                const float* data = spectrum + row * cols + left + tap;
                for (int col = 0; col < trials; ++col) dest[col] += wk * data[col];
            }
        }
        for (int row = 0; row <= rows - duration; ++row) {
            for (int col = 0; col < trials; ++col) {
                double smallest = std::numeric_limits<double>::infinity();
                double second = smallest;
                double sum = 0.0;
                for (int t = 0; t < duration; ++t) {
                    const double v = filtered[(row + t) * trials + col];
                    sum += v;
                    second = std::min(second, std::max(smallest, v));
                    smallest = std::min(smallest, v);
                }
                std::array<double, 2> values = {sum / std::sqrt(8.0), (sum - smallest - second) / std::sqrt(6.0)};
                for (int method = 0; method < 2; ++method) {
                    if (values[method] > best[method]) {
                        best[method] = values[method];
                        double* out = output + 4 * method;
                        out[0] = values[method]; out[1] = path;
                        out[2] = row; out[3] = col;
                    }
                }
            }
        }
    }
    return 0;
}
