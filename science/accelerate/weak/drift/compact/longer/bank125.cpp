#include "../reduce.cpp"

// 125 blocks of 524,288 complex samples at the same clock and channel width.
constexpr int Length = 65536000, Width = 6400, Groups = Length / Width;
struct LongBank : Reduced {
  cl_kernel middle{}, eight{};
  ~LongBank() {
    if (middle)
      clReleaseKernel(middle);
    if (eight)
      clReleaseKernel(eight);
  }
  void execute(int rate, bool tiled) {
    for (int pol = 0; pol < 2; pol++) {
      cl_mem x = buffers[1], y = buffers[2];
      auto begin = tiled ? first : mix;
      arg(begin, 0, buffers[0]);
      arg(begin, 1, x);
      arg(begin, 2, pol);
      arg(begin, 3, rate);
      run(begin, Length / (tiled ? 16 : 1));
      for (int p = tiled ? 16 : 1; p < Length;) {
        int left = Length / p;
        int radix = left <= 125           ? 5
                    : tiled && p == 16    ? 256
                    : tiled && p == 4096  ? 16
                    : tiled && p == 65536 ? 8
                    : left % 4 == 0       ? 4
                                          : 2;
        if (left % radix)
          throw std::runtime_error("Invalid stage geometry");
        auto stage = radix == 256  ? middle
                     : radix == 16 ? fused
                     : radix == 8  ? eight
                                   : kernels[1];
        arg(stage, 0, x);
        arg(stage, 1, y);
        arg(stage, 2, p);
        if (radix <= 5)
          arg(stage, 3, radix);
        run(stage, Length / (radix == 256 ? 16 : radix));
        std::swap(x, y);
        p *= radix;
      }
      arg(kernels[2], 0, x);
      arg(kernels[2], 1, buffers[3]);
      arg(kernels[2], 2, pol);
      run(kernels[2], Length);
    }
  }
};
extern "C" int observe125(const char *src, const signed char *raw, int count,
                          const int *rates, int tiled, Peak *peaks,
                          float *power) try {
  if (count < 1 || count > 81 || (power && count != 1))
    return 1;
  LongBank b;
  b.init(Length, src);
  b.middle = b.make("tile256");
  b.eight = b.make("tail8");
  check(clEnqueueWriteBuffer(b.q, b.buffers[0], CL_TRUE, 0, Length * 4ULL, raw,
                             0, nullptr, nullptr));
  b.arg(b.reduce, 0, b.buffers[3]);
  b.arg(b.reduce, 1, b.sums);
  for (int j = 0; j < count; j++) {
    if (rates[j] < -40 || rates[j] > 40)
      return 1;
    b.execute(rates[j], tiled);
    b.run(b.reduce, Groups * 128);
    b.read(b.sums, peaks + j * Groups, Groups * sizeof(Peak));
    if (power)
      b.read(b.buffers[3], power, Length * sizeof(float));
  }
  return 0;
} catch (const std::exception &e) {
  fprintf(stderr, "%s\n", e.what());
  return 2;
}
