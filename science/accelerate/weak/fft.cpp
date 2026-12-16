// Standalone dual-polarization voltage transform. Compile once per experiment.
#define CL_TARGET_OPENCL_VERSION 120
#include <CL/cl.h>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <utility>
static void check(cl_int code) {
  if (code != CL_SUCCESS)
    throw std::runtime_error("OpenCL error " + std::to_string(code));
}
struct Session {
  cl_context ctx{};
  cl_command_queue q{};
  cl_program program{};
  cl_kernel kernels[3]{};
  cl_mem buffers[4]{};
  ~Session() {
    for (auto b : buffers)
      if (b)
        clReleaseMemObject(b);
    for (auto k : kernels)
      if (k)
        clReleaseKernel(k);
    if (program)
      clReleaseProgram(program);
    if (q)
      clReleaseCommandQueue(q);
    if (ctx)
      clReleaseContext(ctx);
  }
  template <typename T> void arg(cl_kernel k, int i, T value) {
    check(clSetKernelArg(k, i, sizeof(T), &value));
  }
  void run(cl_kernel k, size_t count) {
    const size_t local = 128;
    check(clEnqueueNDRangeKernel(q, k, 1, nullptr, &count, &local, 0, nullptr,
                                 nullptr));
  }
  void prepare(int n, const char *src) {
    cl_int err;
    cl_device_id gpu;
    cl_platform_id platform;
    check(clGetPlatformIDs(1, &platform, nullptr));
    check(clGetDeviceIDs(platform, CL_DEVICE_TYPE_GPU, 1, &gpu, nullptr));
    ctx = clCreateContext(nullptr, 1, &gpu, nullptr, nullptr, &err);
    check(err);
    q = clCreateCommandQueue(ctx, gpu, 0, &err);
    check(err);
    program = clCreateProgramWithSource(ctx, 1, &src, nullptr, &err);
    check(err);
    if (clBuildProgram(program, 1, &gpu, "-cl-std=CL1.2", nullptr, nullptr)) {
      char msg[16384] = {};
      clGetProgramBuildInfo(program, gpu, CL_PROGRAM_BUILD_LOG, sizeof(msg) - 1,
                            msg, nullptr);
      throw std::runtime_error(msg);
    }
    const char *names[] = {"unpack", "stage", "power_sum"};
    for (int i = 0; i < 3; i++) {
      kernels[i] = clCreateKernel(program, names[i], &err);
      check(err);
    }
    for (int i = 0; i < 4; i++) {
      buffers[i] =
          clCreateBuffer(ctx, CL_MEM_READ_WRITE,
                         n * ((i == 1 || i == 2) ? 8ULL : 4ULL), nullptr, &err);
      check(err);
    }
  }
};
extern "C" int transform(int n, const char *src, const signed char *raw,
                         float *output) try {
  if (n < 1280 || n > 41943040 || n % 5 || ((n / 5) & (n / 5 - 1)))
    return 1;
  Session d;
  d.prepare(n, src);
  auto rawbuf = d.buffers[0], x = d.buffers[1], y = d.buffers[2],
       sum = d.buffers[3];
  check(clEnqueueWriteBuffer(d.q, rawbuf, CL_TRUE, 0, n * 4ULL, raw, 0, nullptr,
                             nullptr));
  for (int pol = 0; pol < 2; pol++) {
    auto a = d.kernels[0], b = d.kernels[1], c = d.kernels[2];
    d.arg(a, 0, rawbuf);
    d.arg(a, 1, x);
    d.arg(a, 2, pol);
    d.run(a, n);
    for (int p = 1; p < n;) {
      int radix = (n / p == 5) ? 5 : ((n / p) % 4 == 0 ? 4 : 2);
      d.arg(b, 0, x);
      d.arg(b, 1, y);
      d.arg(b, 2, p);
      d.arg(b, 3, radix);
      d.run(b, n / radix);
      std::swap(x, y);
      p *= radix;
    }
    d.arg(c, 0, x);
    d.arg(c, 1, sum);
    d.arg(c, 2, pol);
    d.run(c, n);
  }
  check(clEnqueueReadBuffer(d.q, sum, CL_TRUE, 0, n * 4ULL, output, 0, nullptr,
                            nullptr));
  return 0;
} catch (const std::exception &error) {
  fprintf(stderr, "%s\n", error.what());
  return 2;
}
