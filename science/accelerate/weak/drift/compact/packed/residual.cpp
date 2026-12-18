// Predict each signed component separately, and store the error modulo 256.
// The predictor is deliberately identical for both directions.
#include <cstddef>
#include <cstdint>
#include <cstring>

template <bool decode>
static void transform(const uint8_t* src, uint8_t* dst, std::size_t n,
                      const int16_t* weights) {
    std::memcpy(dst, src, 32);
    const auto* past = decode ? dst : src;
    for (std::size_t i = 32; i < n; i += 4) {
        int32_t sums[4] = {2048,2048,2048,2048};
        for (int lag = 0; lag < 8; ++lag) {
            for (int c = 0; c < 4; ++c) {
                int v = past[i+c-4*(lag+1)];
                sums[c] += (v < 128 ? v : v-256) * weights[4*lag+c];
            }
        }
        // Floor division rounds exact half ties toward positive infinity.
        // 8 * 32768 * 128 + 2048 fits in int32_t.
        for (int c = 0; c < 4; ++c) {
            int v = sums[c];
            int prediction = v >= 0 ? v/4096 : -((-v+4095)/4096);
            dst[i+c] = static_cast<uint8_t>(src[i+c]+(decode ? prediction : -prediction));
        }
    }
}

extern "C" int residual(const uint8_t* src, uint8_t* dst, std::size_t n,
                        const int16_t* weights, int decode) {
    if (!src || !dst || src==dst || !weights || n<32 || n%4) return 1;
    if (decode) transform<true>(src,dst,n,weights);
    else transform<false>(src,dst,n,weights);
    return 0;
}
