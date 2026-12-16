// Exact two-hypothesis coincidence search for a frequency-sorted catalogue.
// Build with -ffp-contract=off so the final differences match NumPy.
#include <algorithm>
#include <cmath>
#include <cstdint>

struct Event {
    double mhz, sec, rate, score;
    int32_t scan, recent;
};

struct Match {
    double delta;
    int32_t first, second, linear, reserved;
};
static_assert(sizeof(Event) == 40 && sizeof(Match) == 24);

// Return the required output capacity, even if the buffer is too small.
extern "C" int64_t coincidences(const Event* events, int n, double hz, double drift,
                                Match* output, int capacity, int64_t* counts) {
    if (!n) return 0;
    double t0 = events[0].sec, t1 = t0, speed = 0;
    for (int i = 0; i < n; ++i) {
        const auto& p = events[i];
        if (unsigned(p.scan) >= 6 || unsigned(p.recent) > 1) return -1;
        t0 = std::min(t0, p.sec);
        t1 = std::max(t1, p.sec);
        speed = std::max(speed, std::abs(p.rate));
        ++counts[2 * p.scan + p.recent];
    }
    // An extra Hz protects the coarse test against rounding at its boundary.
    // The final comparisons use the original tolerances without widening.
    const double span = speed * (t1 - t0) + hz + 1.0;
    int64_t hits = 0;
    for (int i = 0; i < n; ++i) {
        const auto& a = events[i];
        for (int j = i + 1; j < n; ++j) {
            const auto& b = events[j];
            if ((b.mhz - a.mhz) * 1e6 > span) break;
            if (a.scan == b.scan || std::abs(a.rate - b.rate) > drift) continue;
            const int first = a.scan < b.scan ? i : j;
            const int second = a.scan < b.scan ? j : i;
            const auto& p = events[first];
            const auto& q = events[second];
            double d = (q.mhz - p.mhz) * 1e6;
            for (int mode = 0; mode < 2; ++mode) {
                if (mode) d -= p.rate * (q.sec - p.sec);
                if (std::abs(d) <= hz) {
                    if (hits < capacity) output[hits] = {d, first, second, mode, 0};
                    ++hits;
                }
            }
        }
    }
    return hits;
}
