// Experimental fixed-geometry worker. A process owns one device and submits complete batches.
#define CL_TARGET_OPENCL_VERSION 120
#include <CL/cl.h>
#include <openssl/sha.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>
#include "../../discovery/followups/2026-12-13/matched.cpp"

namespace {
constexpr int N = 49 * 1801, T = 162 * 49 * 15, G = 162 * 8;
using Clock = std::chrono::steady_clock;
double elapsed(Clock::time_point &start) {
    auto t = Clock::now();
    double sec = std::chrono::duration<double>(t - start).count();
    start = t;
    return sec;
}
void check(cl_int status) {
    if (status != CL_SUCCESS)
        throw std::runtime_error("OpenCL " + std::to_string(status));
}

struct Engine {
    cl_context ctx = nullptr;
    cl_command_queue q = nullptr;
    cl_program program = nullptr;
    cl_mem raw = nullptr, z = nullptr, peaks = nullptr, starts = nullptr, weights = nullptr;
    cl_mem features = nullptr, model = nullptr, scores = nullptr;
    cl_kernel rows = nullptr, cols = nullptr, screen = nullptr, extract = nullptr,
              predict = nullptr, classify = nullptr;
    int capacity = 0, tracks = 0;
    std::vector<int> offsets;
    std::vector<double> templates;
    std::vector<float> normalized, maxima;
    ~Engine() {
        for (auto k : {rows, cols, screen, extract, predict, classify})
            if (k)
                clReleaseKernel(k);
        for (auto b : {raw, z, peaks, starts, weights, features, model, scores})
            if (b)
                clReleaseMemObject(b);
        if (program)
            clReleaseProgram(program);
        if (q)
            clReleaseCommandQueue(q);
        if (ctx)
            clReleaseContext(ctx);
    }
    cl_mem make(size_t bytes) {
        cl_int err;
        auto b = clCreateBuffer(ctx, CL_MEM_READ_WRITE, bytes, nullptr, &err);
        check(err);
        return b;
    }
    cl_kernel kernel(const char *name, std::initializer_list<cl_mem> buffers) {
        cl_int err;
        auto k = clCreateKernel(program, name, &err);
        check(err);
        int i = 0;
        for (auto b : buffers)
            check(clSetKernelArg(k, i++, sizeof(b), &b));
        return k;
    }
    void run(cl_kernel k, size_t total, size_t group) {
        check(clEnqueueNDRangeKernel(q, k, 1, nullptr, &total, &group, 0, nullptr, nullptr));
    }
    void write(cl_mem b, const void *ptr, size_t n) {
        check(clEnqueueWriteBuffer(q, b, CL_TRUE, 0, n, ptr, 0, nullptr, nullptr));
    }
    void read(cl_mem b, void *ptr, size_t n) {
        check(clEnqueueReadBuffer(q, b, CL_TRUE, 0, n, ptr, 0, nullptr, nullptr));
    }
    void init(int id, int cap, const char *source, const int *pos, const double *w) {
        if (ctx || cap <= 0 || cap > 2048 || id < 0)
            throw std::runtime_error("Invalid device setup");
        cl_platform_id platform;
        check(clGetPlatformIDs(1, &platform, nullptr));
        cl_device_id devices[16];
        cl_uint count;
        check(clGetDeviceIDs(platform, CL_DEVICE_TYPE_GPU, 16, devices, &count));
        if (id >= int(count) || id >= 16)
            throw std::runtime_error("Invalid GPU number");
        auto gpu = devices[id];
        cl_device_fp_config caps;
        check(clGetDeviceInfo(gpu, CL_DEVICE_SINGLE_FP_CONFIG, sizeof(caps), &caps, nullptr));
        if (!(caps & CL_FP_FMA) || !(caps & CL_FP_ROUND_TO_NEAREST))
            throw std::runtime_error("Requires round-to-nearest and FMA");
        cl_int err;
        ctx = clCreateContext(nullptr, 1, &gpu, nullptr, nullptr, &err);
        check(err);
        q = clCreateCommandQueue(ctx, gpu, 0, &err);
        check(err);
        program = clCreateProgramWithSource(ctx, 1, &source, nullptr, &err);
        check(err);
        if (clBuildProgram(program, 1, &gpu, "-cl-std=CL1.2", nullptr, nullptr)) {
            char log[16384] = {};
            clGetProgramBuildInfo(program, gpu, CL_PROGRAM_BUILD_LOG, sizeof(log) - 1, log,
                                  nullptr);
            throw std::runtime_error(log);
        }
        offsets.assign(pos, pos + T / 15);
        templates.assign(w, w + T);
        for (int j = 0; j < T / 15; j++) {
            double norm = 0;
            for (int x = 0; x < 15; x++)
                norm += std::abs(w[j * 15 + x]);
            if (pos[j] < 0 || pos[j] > 763 || !(norm <= 4))
                throw std::runtime_error("Unsupported template");
        }
        capacity = cap;
        raw = make(cap * N * 4ULL);
        z = make(cap * N * 4ULL);
        peaks = make(cap * G * 4ULL);
        starts = make((T / 15) * 4);
        weights = make(T * 4);
        std::vector<float> approx(w, w + T);
        write(starts, pos, T / 15 * 4);
        write(weights, approx.data(), T * 4);
        rows = kernel("normalize_rows", {raw, z});
        cols = kernel("subtract_channel", {z});
        screen = kernel("screen", {z, starts, weights, peaks});
        normalized.resize(N * cap);
        maxima.resize(G * cap);
    }
    int confirm(int i, double *out) {
        auto z = normalized.data() + i * N;
        auto peaks = maxima.data() + i * G;
        for (int j = 0; j < N; j++)
            if (!(std::abs(z[j]) <= 24))
                return 3;
        double limit = *std::max_element(peaks, peaks + G) - 0.101;
        double best = -INFINITY;
        for (int p = 0; p < 162; p++) {
            int first = 8, last = -1;
            for (int j = 0; j < 8; j++) {
                float score = peaks[8 * p + j];
                if (!std::isfinite(score))
                    return 1;
                if (score >= limit) {
                    first = std::min(first, j);
                    last = j;
                }
            }
            if (last < 0)
                continue;
            int local[49];
            for (int r = 0; r < 49; r++)
                local[r] = offsets[p * 49 + r] + first * 128;
            double v[5];
            if (strongest_matched(z, 49, 1801, local, templates.data() + p * 49 * 15, 1, 15,
                                  (last - first + 1) * 128, v))
                return 2;
            if (v[0] > best) {
                best = v[0];
                std::copy(v, v + 5, out);
                out[1] = p;
                out[3] += first * 128;
            }
        }
        return !std::isfinite(best);
    }
};
Engine device;
} // namespace
#define CATCH_ERRORS                                                                               \
    catch (const std::exception &e) {                                                              \
        std::fprintf(stderr, "%s\n", e.what());                                                    \
        return 1;                                                                                  \
    }
extern "C" int setup(int id, int cap, const char *src, const int *pos, const double *w) try {
    device.init(id, cap, src, pos, w);
    return 0;
}
CATCH_ERRORS

extern "C" int full(int n, const float *power, const unsigned char *hashes, double *out,
                    double *times, float *zcopy) try {
    auto &d = device;
    if (n <= 0 || n > d.capacity || n % 32)
        return 1;
    auto t = Clock::now();
    d.write(d.raw, power, n * N * 4ULL);
    times[1] = elapsed(t);
    d.run(d.rows, n * 49 * 256, 256);
    d.run(d.cols, n * 1801, 32);
    d.run(d.screen, n * 162 * 512, 64);
    check(clFlush(d.q));
    // Checksums overlap the GPU jobs. Reject the entire batch before using
    // any screening result when a single source window fails validation.
    int err = 0;
#pragma omp parallel for reduction(| : err) num_threads(4)
    for (int i = 0; i < n; i++) {
        unsigned char digest[32];
        auto x = power + i * N;
        if (!SHA256(reinterpret_cast<const unsigned char *>(x), N * 4, digest) ||
            std::memcmp(digest, hashes + i * 32, 32))
            err |= 1;
#pragma omp simd reduction(| : err)
        for (int j = 0; j < N; j++)
            err |= !(x[j] > 0 && std::isfinite(x[j]));
    }
    times[0] = elapsed(t);
    check(clFinish(d.q));
    if (err)
        return 2;
    times[2] = elapsed(t);
    d.read(d.peaks, d.maxima.data(), n * G * 4ULL);
    d.read(d.z, d.normalized.data(), n * N * 4ULL);
    times[3] = elapsed(t);
#pragma omp parallel for reduction(| : err) num_threads(4)
    for (int i = 0; i < n; i++)
        err |= d.confirm(i, out + i * 5);
    times[4] = elapsed(t);
    if (zcopy)
        std::copy_n(d.normalized.data(), n * N, zcopy);
    return err ? 3 : 0;
}
CATCH_ERRORS

// Separate ranking path. Receives a batch and returns one priority per window.
// Raw input verification must happen on the host before staging.
extern "C" int prepare_rank(int tracks) try {
    auto &d = device;
    if (!d.capacity || d.features || (tracks != 1 && tracks != 3))
        return 1;
    d.tracks = tracks;
    d.features = d.make(d.capacity * tracks * 8 * 8 * 4);
    d.model = d.make(9 * 4);
    d.scores = d.make(d.capacity * 4);
    d.extract = d.kernel("moments", {d.raw, d.z});
    d.predict = d.kernel("fast_features", {d.raw, d.z, d.features});
    d.classify = d.kernel("logistic", {d.features, d.model, d.scores, d.peaks});
    return 0;
}
CATCH_ERRORS
extern "C" int rank_batch(int n, const float *power, const float *model, float *out,
                          float *training, double *times) try {
    auto &d = device;
    if (!d.classify || n <= 0 || n > d.capacity || n % 32)
        return 1;
    auto t = Clock::now();
    d.write(d.model, model, 9 * 4);
    d.write(d.raw, power, n * N * 4ULL);
    times[0] = elapsed(t);
    d.run(d.extract, n * 49 * 128, 128);
    d.run(d.predict, n * d.tracks * 1024, 128);
    d.run(d.classify, n, 32);
    d.read(d.scores, out, n * 4);
    times[1] = elapsed(t);
    if (training)
        d.read(d.peaks, training, n * 8 * 4);
    return 0;
}
CATCH_ERRORS
