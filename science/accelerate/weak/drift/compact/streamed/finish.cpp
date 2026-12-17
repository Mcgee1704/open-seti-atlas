#include "../tiled/tile.cpp"

struct Finish : Tiles {
  cl_kernel tail{};
  ~Finish() {
    if (tail)
      clReleaseKernel(tail);
  }

  void begin(const char *source, const signed char *input) {
    start(source, input);
    tail = make("finish_checked");
  }

  void plane(int step, int variant) {
    for (int pol = 0; pol < 2; ++pol) {
      auto x = buffers[1], y = buffers[2];
      arg(first, 0, buffers[0]);
      arg(first, 1, x);
      arg(first, 2, pol);
      arg(first, 3, step);
      run(first, MaxN / 16);
      for (int p : {16, 4096}) {
        arg(middle, 0, x);
        arg(middle, 1, y);
        arg(middle, 2, p);
        run(middle, MaxN / 16);
        std::swap(x, y);
      }
      if (!(variant & 4)) {
        arg(eight, 0, x);
        arg(eight, 1, y);
        arg(eight, 2, MaxN / 40);
        run(eight, MaxN / 8);
        std::swap(x, y);
      }
      arg(tail, 0, x);
      arg(tail, 1, buffers[3]);
      arg(tail, 2, pol);
      arg(tail, 3, variant);
      run(tail, MaxN / 5);
    }
  }
};

constexpr int groups = MaxN / Window;
extern "C" int integrated(const char *src, const signed char *input, int variant,
                          int cap, Peak *peaks, int *ids, double *cuts, float *zero,
                          uint64_t *bytes, Peak *odd) try {
  if (variant < 0 || variant > 7 || cap < 1 || cap > Capacity)
    return 1;
  Finish b;
  b.begin(src, input);
  for (int j = 0; j < 17; ++j) {
    b.plane((j - 8) * 2, variant);
    if (j == 8)
      b.read(b.buffers[3], zero, MaxN * sizeof(float));
    int rc = b.extract(MaxN, peaks + j * groups, ids + j * (cap + 2), cap, cuts + j);
    *bytes = b.bytes;
    if (rc)
      return rc;
  }
  if (odd) {
    b.arg(b.reduce, 0, b.buffers[3]);
    b.arg(b.reduce, 1, b.sums);
    for (int j = 0; j < 16; ++j) {
      b.plane(2 * j - 15, variant);
      b.run(b.reduce, groups * 128);
      b.read(b.sums, odd + j * groups, groups * sizeof(Peak));
    }
  }
  *bytes = b.bytes;
  return 0;
} catch (const std::exception &error) {
  fprintf(stderr, "%s\n", error.what());
  return 1;
}

extern "C" int planes(const char *src, const signed char *input, int variant,
                      const int *rates, int count, float *output) try {
  if (variant < 0 || variant > 7 || count < 1 || count > 33)
    return 1;
  Finish b;
  b.begin(src, input);
  for (int j = 0; j < count; ++j) {
    if (rates[j] < -16 || rates[j] > 16)
      return 1;
    b.plane(rates[j], variant);
    b.read(b.buffers[3], output + size_t(j) * MaxN, MaxN * sizeof(float));
  }
  return 0;
} catch (const std::exception &error) {
  fprintf(stderr, "%s\n", error.what());
  return 1;
}
