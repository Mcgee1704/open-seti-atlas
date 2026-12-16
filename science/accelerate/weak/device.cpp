// Small OpenCL host for the fixed 49-row follow-up. One process owns the queue.
#define CL_TARGET_OPENCL_VERSION 120
#include <CL/cl.h>
#include <cstdio>
#include <stdexcept>
#include <string>

namespace {
void check(cl_int code) {
  if (code != CL_SUCCESS)
    throw std::runtime_error("OpenCL " + std::to_string(code));
}
struct Context {
  cl_context context{};
  cl_command_queue queue{};
  cl_program program{};
  cl_kernel kernel{};
  cl_mem buffers[4]{};
  size_t groups{};
  ~Context() {
    for (auto b : buffers)
      if (b)
        clReleaseMemObject(b);
    if (kernel)
      clReleaseKernel(kernel);
    if (program)
      clReleaseProgram(program);
    if (queue)
      clReleaseCommandQueue(queue);
    if (context)
      clReleaseContext(context);
  }
  void allocate(int i, size_t bytes, void *src = nullptr) {
    cl_int err;
    cl_mem_flags flags = i == 3 ? CL_MEM_WRITE_ONLY : CL_MEM_READ_ONLY;
    if (src)
      flags |= CL_MEM_COPY_HOST_PTR;
    buffers[i] = clCreateBuffer(context, flags, bytes, src, &err);
    check(err);
    check(clSetKernelArg(kernel, i, sizeof(cl_mem), buffers + i));
  }
} dev;
constexpr size_t input_bytes = 294 * 1801 * 4;
} // namespace
extern "C" int prepare(const char *code, int rates, int *shifts, int groups,
                       float *jobs) try {
  if (dev.context || rates != 482 || groups != 3856)
    return 1;
  cl_platform_id platform;
  cl_device_id gpu;
  cl_int err;
  check(clGetPlatformIDs(1, &platform, nullptr));
  check(clGetDeviceIDs(platform, CL_DEVICE_TYPE_GPU, 1, &gpu, nullptr));
  dev.context = clCreateContext(nullptr, 1, &gpu, nullptr, nullptr, &err);
  check(err);
  dev.queue = clCreateCommandQueue(dev.context, gpu, 0, &err);
  check(err);
  dev.program = clCreateProgramWithSource(dev.context, 1, &code, nullptr, &err);
  check(err);
  if (clBuildProgram(dev.program, 1, &gpu, "-cl-std=CL1.2", nullptr, nullptr)) {
    char msg[16384] = {};
    clGetProgramBuildInfo(dev.program, gpu, CL_PROGRAM_BUILD_LOG,
                          sizeof(msg) - 1, msg, nullptr);
    throw std::runtime_error(msg);
  }
  dev.kernel = clCreateKernel(dev.program, "search", &err);
  check(err);
  dev.groups = groups;
  dev.allocate(0, input_bytes);
  dev.allocate(1, size_t(rates) * 294 * 4, shifts);
  dev.allocate(2, size_t(rates) * 294 * 16, jobs);
  dev.allocate(3, dev.groups * 4 * 4);
  return 0;
} catch (const std::exception &e) {
  std::fprintf(stderr, "%s\n", e.what());
  return 1;
}

extern "C" int compute(const float *prefix, float *result) try {
  if (!dev.kernel)
    return 1;
  check(clEnqueueWriteBuffer(dev.queue, dev.buffers[0], CL_TRUE, 0, input_bytes,
                             prefix, 0, nullptr, nullptr));
  const size_t local = 128, global = dev.groups * local;
  check(clEnqueueNDRangeKernel(dev.queue, dev.kernel, 1, nullptr, &global,
                               &local, 0, nullptr, nullptr));
  check(clEnqueueReadBuffer(dev.queue, dev.buffers[3], CL_TRUE, 0,
                            dev.groups * 4 * 4, result, 0, nullptr, nullptr));
  return 0;
} catch (const std::exception &e) {
  std::fprintf(stderr, "%s\n", e.what());
  return 1;
}
