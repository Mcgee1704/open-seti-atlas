// Reuse the exact one-shot transform context and buffer allocation.
#include "../fft.cpp"

struct Bank : Session {
  cl_kernel mix{}, fused{};
  ~Bank() {
    if (mix)
      clReleaseKernel(mix);
    if (fused)
      clReleaseKernel(fused);
  }
  cl_kernel make(const char *name) {
    cl_int err;
    auto k = clCreateKernel(program, name, &err);
    check(err);
    return k;
  }
  void plane(int n, int steps, int merge, float *out) {
    auto x = buffers[1], y = buffers[2], sum = buffers[3];
    for (int pol = 0; pol < 2; pol++) {
      arg(mix, 0, buffers[0]);
      arg(mix, 1, x);
      arg(mix, 2, pol);
      arg(mix, 3, steps);
      run(mix, n);
      for (int p = 1; p < n;) {
        int left = n / p;
        int radix =
            left == 5
                ? 5
                : ((merge && left % 16 == 0) ? 16 : (left % 4 == 0 ? 4 : 2));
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
      auto k = kernels[2];
      arg(k, 0, x);
      arg(k, 1, sum);
      arg(k, 2, pol);
      run(k, n);
    }
    check(clEnqueueReadBuffer(q, sum, CL_TRUE, 0, n * 4ULL, out, 0, nullptr,
                              nullptr));
  }
};

extern "C" int bank(int n, const char *src, const signed char *raw, int count,
                    const int *steps, int merge, float *output) try {
  if (n < 10240 || n > 41943040 || n % 5 || ((n / 5) & (n / 5 - 1)) ||
      count < 1 || count > 257)
    return 1;
  Bank b;
  b.prepare(n, src);
  b.mix = b.make("compensate");
  b.fused = b.make("fused");
  check(clEnqueueWriteBuffer(b.q, b.buffers[0], CL_TRUE, 0, n * 4ULL, raw, 0,
                             nullptr, nullptr));
  for (int i = 0; i < count; i++)
    b.plane(n, steps[i], merge, output + (size_t)i * n);
  return 0;
} catch (const std::exception &e) {
  fprintf(stderr, "%s\n", e.what());
  return 2;
}
