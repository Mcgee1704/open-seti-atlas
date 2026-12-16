#include "../bank.cpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>

struct Peak {
  double total;
  float peak;
  int32_t at;
};
static_assert(sizeof(Peak) == 16 && sizeof(int) == 4);
constexpr int MaxN = 41943040, Window = 4096, Capacity = 8192;

struct Reduced : Bank {
  cl_kernel reduce{}, collect{}, first{}, last{};
  cl_mem sums{}, events{};
  uint64_t bytes{};
  ~Reduced() {
    for (auto k : {reduce, collect, first, last})
      if (k)
        clReleaseKernel(k);
    for (auto m : {sums, events})
      if (m)
        clReleaseMemObject(m);
  }
  cl_mem allocate(size_t size) {
    cl_int rc;
    auto b = clCreateBuffer(ctx, CL_MEM_READ_WRITE, size, nullptr, &rc);
    check(rc);
    return b;
  }
  void init(int n, const char *src) {
    prepare(n, src);
    mix = make("compensate");
    fused = make("fused");
    first = make("first_tile");
    last = make("finish_power");
    reduce = make("reduce_power");
    collect = make("collect");
    sums = allocate(n / Window * sizeof(Peak));
    events = allocate((Capacity + 2) * sizeof(int));
  }
  void read(cl_mem mem, void *dst, size_t size, size_t offset = 0) {
    check(clEnqueueReadBuffer(q, mem, CL_TRUE, offset, size, dst, 0, nullptr,
                              nullptr));
    bytes += size;
  }
  void compute(int n, int step, int mode) {
    for (int pol = 0; pol < 2; pol++) {
      auto x = buffers[1], y = buffers[2], sum = buffers[3];
      auto begin = mode > 0 ? first : mix;
      arg(begin, 0, buffers[0]);
      arg(begin, 1, x);
      arg(begin, 2, pol);
      arg(begin, 3, step);
      int p = mode > 0 ? 16 : 1;
      run(begin, n / p);
      while (p < n) {
        int left = n / p;
        if (left == 5 && mode == 2) {
          arg(last, 0, x);
          arg(last, 1, sum);
          arg(last, 2, pol);
          run(last, n / 5);
          break;
        }
        int radix =
            left == 5 ? 5 : (left % 16 == 0 ? 16 : (left % 4 == 0 ? 4 : 2));
        auto stage = radix == 16 ? fused : kernels[1];
        arg(stage, 0, x);
        arg(stage, 1, y);
        arg(stage, 2, p);
        if (radix != 16)
          arg(stage, 3, radix);
        run(stage, n / radix);
        std::swap(x, y);
        p *= radix;
      }
      if (mode < 2) {
        auto power = kernels[2];
        arg(power, 0, x);
        arg(power, 1, sum);
        arg(power, 2, pol);
        run(power, n);
      }
    }
  }
  int extract(int n, Peak *peaks, int *ids, int cap, double *cutoff) {
    arg(reduce, 0, buffers[3]);
    arg(reduce, 1, sums);
    run(reduce, n / Window * 128);
    read(sums, peaks, n / Window * sizeof(Peak));
    double sum = 0;
    for (int j = 0; j < n / Window; j++) {
      if (!std::isfinite(peaks[j].total) || peaks[j].total < 0 ||
          peaks[j].at < 0 || peaks[j].at >= Window)
        return 4;
      sum += peaks[j].total;
    }
    // A conservative relative guard covers both orders of positive
    // double-precision accumulation for at most 41,943,040 float values.
    *cutoff = 10. * (sum / n);
    if (!(*cutoff > 0 && std::isfinite(*cutoff)))
      return 4;
    float low = std::nextafter(float(*cutoff * (1. - 2e-8)), -INFINITY);
    float high = std::nextafter(float(*cutoff * (1. + 2e-8)), INFINITY);
    const int clear = 0;
    check(clEnqueueFillBuffer(q, events, &clear, sizeof(int), 0,
                              2 * sizeof(int), 0, nullptr, nullptr));
    arg(collect, 0, buffers[3]);
    arg(collect, 1, sums);
    arg(collect, 2, low);
    arg(collect, 3, high);
    arg(collect, 4, cap);
    arg(collect, 5, events);
    run(collect, n);
    read(events, ids, 2 * sizeof(int));
    if (ids[0] < 0 || ids[0] > cap)
      return 2;
    if (ids[1])
      return 3;
    if (ids[0])
      read(events, ids + 2, ids[0] * sizeof(int), 2 * sizeof(int));
    return 0;
  }
};

extern "C" int scan(const char *src, int n, const signed char *raw, int variant,
                    int cap, Peak *peaks, int *ids, double *cuts, float *zero,
                    uint64_t *bytes) try {
  if (n < 40960 || n > MaxN || n % 5 || n % Window || ((n / 5) & (n / 5 - 1)) ||
      variant < 0 || variant > 2 || cap < 1 || cap > Capacity)
    return 1;
  Reduced b;
  b.init(n, src);
  check(clEnqueueWriteBuffer(b.q, b.buffers[0], CL_TRUE, 0, n * 4ULL, raw, 0,
                             nullptr, nullptr));
  for (int j = 0; j < 17; j++) {
    b.compute(n, (j - 8) * 2, variant);
    if (j == 8)
      b.read(b.buffers[3], zero, n * sizeof(float));
    int rc = b.extract(n, peaks + j * (n / Window), ids + j * (cap + 2), cap,
                       cuts + j);
    *bytes = b.bytes;
    if (rc)
      return rc;
  }
  return 0;
} catch (const std::exception &e) {
  fprintf(stderr, "%s\n", e.what());
  return 1;
}

extern "C" int test_plane(const char *src, int n, const float *power, int cap,
                          Peak *peaks, int *ids) try {
  if (n < Window || n > MaxN || n % Window || cap < 1 || cap > Capacity)
    return 1;
  Reduced b;
  b.init(n, src);
  check(clEnqueueWriteBuffer(b.q, b.buffers[3], CL_TRUE, 0, n * sizeof(float),
                             power, 0, nullptr, nullptr));
  double cut = 0;
  return b.extract(n, peaks, ids, cap, &cut);
} catch (const std::exception &e) {
  fprintf(stderr, "%s\n", e.what());
  return 1;
}
