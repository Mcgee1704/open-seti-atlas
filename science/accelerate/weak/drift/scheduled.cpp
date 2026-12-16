// Split setup from execution so that the CPU can read and validate inputs
// meanwhile.
#include "bank.cpp"
#include <memory>
static constexpr int N = 41943040;
extern "C" Bank *prepare_session(const char *src) try {
  auto b = std::make_unique<Bank>();
  b->prepare(N, src);
  b->mix = b->make("compensate");
  b->fused = b->make("fused");
  return b.release();
} catch (const std::exception &e) {
  fprintf(stderr, "%s\n", e.what());
  return nullptr;
}

extern "C" void close_session(Bank *b) { delete b; }

extern "C" int process(Bank *b, const signed char *raw, int count,
                       const int *steps, float *output) try {
  if (!b || !raw || !steps || !output || (count != 1 && count != 17))
    return 1;
  check(clEnqueueWriteBuffer(b->q, b->buffers[0], CL_TRUE, 0, N * 4ULL, raw, 0,
                             nullptr, nullptr));
  for (int i = 0; i < count; i++)
    b->plane(N, steps[i], 1, output + (size_t)i * N);
  return 0;
} catch (const std::exception &e) {
  fprintf(stderr, "%s\n", e.what());
  return 2;
}
