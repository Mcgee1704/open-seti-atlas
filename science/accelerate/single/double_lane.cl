// One work group covers 128 candidate offsets of one rate and phase.
// Each thread tests adjacent offsets with shared weights and input loads.
__kernel __attribute__((reqd_work_group_size(64, 1, 1)))
void screen(__global const float *z, __global const int *starts,
            __global const float *weights, __global float *peaks) {
    const int lane = get_local_id(0);
    const int col = (get_global_id(0) % 512) * 2;
    const int path = (get_global_id(0) / 512) % 162;
    z += (get_global_id(0) / (162*512)) * 49*1801;
    float2 prev[16];
    prev[0] = 0.0f;
    #pragma unroll
    for (int j = 1; j < 16; ++j) prev[j] = INFINITY;
    float2 p2=-INFINITY, p3=-INFINITY, p4=-INFINITY, p6=-INFINITY;
    float2 p8=-INFINITY, p12=-INFINITY, p16=-INFINITY;
    for (int r = 0; r < 49; ++r) {
        const int row = path * 49 + r;
        const int off = r * 1801 + starts[row] + col;
        float2 value = 0;
        #pragma unroll
        for (int k = 0; k < 15; ++k)
            value = fma((float2)(z[off+k],z[off+k+1]), (float2)weights[row * 15 + k], value);
        value += prev[0];
        p2 = fmax(p2, value - prev[1]);
        p3 = fmax(p3, value - prev[2]);
        p4 = fmax(p4, value - prev[3]);
        p6 = fmax(p6, value - prev[5]);
        p8 = fmax(p8, value - prev[7]);
        p12 = fmax(p12, value - prev[11]);
        p16 = fmax(p16, value - prev[15]);
        #pragma unroll
        for (int j = 15; j >= 1; --j) prev[j] = prev[j - 1];
        prev[0] = value;
    }
    float2 best = fmax(p2 * 0.7071067811865475f, p3 * 0.5773502691896258f);
    best = fmax(best, p4 * 0.5f);
    best = fmax(best, p6 * 0.4082482904638630f);
    best = fmax(best, p8 * 0.3535533905932738f);
    best = fmax(best, p12 * 0.2886751345948129f);
    best = fmax(best, p16 * 0.25f);
    __local float lanes[64];
    lanes[lane] = fmax(best.x,best.y);
    for (int step = 32; step > 0; step >>= 1) {
        barrier(CLK_LOCAL_MEM_FENCE);
        if (lane < step) lanes[lane] = fmax(lanes[lane], lanes[lane + step]);
    }
    if (!lane) peaks[get_group_id(0)] = lanes[0];
}
