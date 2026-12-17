#include "../reduce.cpp"

// This experiment uses the full channel geometry only: 16 * 256 * 256 * 8 * 5.
struct Tiles : Reduced {
  cl_kernel middle{}, eight{};
  ~Tiles() {
    if (middle)
      clReleaseKernel(middle);
    if (eight)
      clReleaseKernel(eight);
  }
  void start(const char *source, const signed char *input) {
    init(MaxN, source);
    middle = make("tile256");
    eight = make("tail8");
    check(clEnqueueWriteBuffer(q, buffers[0], CL_TRUE, 0, MaxN * 4ULL, input, 0,
                               nullptr, nullptr));
  }
  void calculate(int step, int flags) {
    for (int pol = 0; pol < 2; pol++) {
      cl_mem x = buffers[1], y = buffers[2];
      arg(first, 0, buffers[0]);
      arg(first, 1, x);
      arg(first, 2, pol);
      arg(first, 3, step);
      run(first, MaxN / 16);
      for (int p = 16; p < MaxN;) {
        int left = MaxN / p;
        if (left == 5 && (flags & 4)) {
          arg(last, 0, x);
          arg(last, 1, buffers[3]);
          arg(last, 2, pol);
          run(last, MaxN / 5);
          break;
        }
        int radix = left == 5                   ? 5
                    : left >= 256               ? ((flags & 1) ? 256 : 16)
                    : left == 40 && (flags & 2) ? 8
                    : left % 4 == 0             ? 4
                                                : 2;
        cl_kernel stage = radix == 256  ? middle
                          : radix == 16 ? fused
                          : radix == 8  ? eight
                                        : kernels[1];
        arg(stage, 0, x);
        arg(stage, 1, y);
        arg(stage, 2, p);
        if (radix <= 5)
          arg(stage, 3, radix);
        run(stage, MaxN / (radix == 256 ? 16 : radix));
        std::swap(x, y);
        p *= radix;
      }
      if (!(flags & 4)) {
        arg(kernels[2], 0, x);
        arg(kernels[2], 1, buffers[3]);
        arg(kernels[2], 2, pol);
        run(kernels[2], MaxN);
      }
    }
  }
};

// Even rates keep the complete event lists. Odd rates keep the full window
// maxima, matching the supplementary research skill's output contract.
extern "C" int tiled(const char *src, const signed char *input, int flags,
                     int cap, Peak *peaks, int *ids, double *cuts, float *zero,
                     uint64_t *bytes, Peak *odd) try {
  if (flags < 0 || flags > 7 || cap < 1 || cap > Capacity)
    return 1;
  Tiles b;
  b.start(src, input);
  constexpr int groups = MaxN / Window;
  for (int j = 0; j < 17; j++) {
    b.calculate((j - 8) * 2, flags);
    if (j == 8)
      b.read(b.buffers[3], zero, MaxN * sizeof(float));
    int rc =
        b.extract(MaxN, peaks + j * groups, ids + j * (cap + 2), cap, cuts + j);
    *bytes = b.bytes;
    if (rc)
      return rc;
  }
  if (odd)
    for (int j = 0; j < 16; j++) {
      b.calculate(2 * j - 15, flags);
      b.arg(b.reduce, 0, b.buffers[3]);
      b.arg(b.reduce, 1, b.sums);
      b.run(b.reduce, groups * 128);
      b.read(b.sums, odd + j * groups, groups * sizeof(Peak));
    }
  *bytes = b.bytes;
  return 0;
} catch (const std::exception &error) {
  fprintf(stderr, "%s\n", error.what());
  return 1;
}
