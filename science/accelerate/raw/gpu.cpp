// GPU screening only. Return an error on unsupported inputs or driver failure.
#define CL_TARGET_OPENCL_VERSION 120
#include <CL/cl.h>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <stdexcept>
#include "screen.h"
#define strongest_matched exact_search
#include "../../discovery/followups/2026-12-13/matched.cpp"
#undef strongest_matched

namespace {
constexpr int N = 49 * 1801, K = 162 * 49, T = K * 15, G = 162 * 8;
using Peaks = std::array<float, G>;

void check(cl_int status) {
    if (status != CL_SUCCESS) throw std::runtime_error("OpenCL " + std::to_string(status));
}

struct Device {
    cl_context context = nullptr;
    cl_command_queue queue = nullptr;
    cl_program program = nullptr;
    cl_kernel kernel = nullptr;
    cl_mem buffers[4] = {};
    bool ready = false;
    std::vector<int> positions;
    std::vector<double> templates;
    std::mutex lock;

    ~Device() {
        for (auto mem : buffers) if (mem) clReleaseMemObject(mem);
        if (kernel) clReleaseKernel(kernel);
        if (program) clReleaseProgram(program);
        if (queue) clReleaseCommandQueue(queue);
        if (context) clReleaseContext(context);
    }

    void init() {
        cl_platform_id platform;
        check(clGetPlatformIDs(1, &platform, nullptr));
        cl_device_id device;
        check(clGetDeviceIDs(platform, CL_DEVICE_TYPE_GPU, 1, &device, nullptr));
        cl_device_fp_config caps;
        check(clGetDeviceInfo(device, CL_DEVICE_SINGLE_FP_CONFIG, sizeof(caps), &caps, nullptr));
        if (!(caps & CL_FP_FMA) || !(caps & CL_FP_ROUND_TO_NEAREST))
            throw std::runtime_error("Requires round-to-nearest and FMA");
        cl_int err;
        context = clCreateContext(nullptr, 1, &device, nullptr, nullptr, &err);
        check(err);
        queue = clCreateCommandQueue(context, device, 0, &err);
        check(err);
        const char* text = reinterpret_cast<const char*>(screen_source);
        const size_t size = screen_source_len;
        program = clCreateProgramWithSource(context, 1, &text, &size, &err);
        check(err);
        if (clBuildProgram(program, 1, &device, "-cl-std=CL1.2", nullptr, nullptr)) {
            char log[16384] = {};
            clGetProgramBuildInfo(program, device, CL_PROGRAM_BUILD_LOG, sizeof(log)-1, log, nullptr);
            throw std::runtime_error(log);
        }
        kernel = clCreateKernel(program, "screen", &err);
        check(err);
        const size_t bytes[] = {N*sizeof(float), K*sizeof(int), T*sizeof(float), sizeof(Peaks)};
        for (int i=0; i<4; ++i) {
            buffers[i] = clCreateBuffer(context, i==3 ? CL_MEM_WRITE_ONLY : CL_MEM_READ_ONLY,
                                        bytes[i], nullptr, &err);
            check(err);
            check(clSetKernelArg(kernel, i, sizeof(cl_mem), &buffers[i]));
        }
        ready = true;
    }

    void write(int i, size_t size, const void* src) {
        check(clEnqueueWriteBuffer(queue,buffers[i],CL_TRUE,0,size,src,0,nullptr,nullptr));
    }

    void compute(const float* z, const int* starts, const double* w, Peaks& peaks) {
        std::lock_guard<std::mutex> guard(lock);
        if (!context) init();
        if (!ready) throw std::runtime_error("Partial OpenCL initialization");
        if (positions.empty() || std::memcmp(starts,positions.data(),K*sizeof(int)) ||
            std::memcmp(w,templates.data(),T*sizeof(double))) {
            for (int j=0; j<K; ++j) {
                if (starts[j]<0 || starts[j]>1801-1024-14)
                    throw std::runtime_error("Offset outside stored spectrum");
                double norm=0;
                for (int x=0; x<15; ++x) norm+=std::abs(w[j*15+x]);
                if (!(norm<=4.0)) throw std::runtime_error("Unsupported filter");
            }
            std::vector<float> approximate(w,w+T);
            write(1,K*sizeof(int),starts);
            write(2,T*sizeof(float),approximate.data());
            positions.assign(starts,starts+K);
            templates.assign(w,w+T);
        }
        write(0,N*sizeof(float),z);
        const size_t total = 162*1024, tile = 128;
        check(clEnqueueNDRangeKernel(queue,kernel,1,nullptr,&total,&tile,0,nullptr,nullptr));
        check(clEnqueueReadBuffer(queue,buffers[3],CL_TRUE,0,sizeof(peaks),peaks.data(),0,nullptr,nullptr));
    }
};
}

#ifndef GPU_ENTRY
#define GPU_ENTRY strongest_matched
#endif
extern "C" int GPU_ENTRY(const float* z, int rows, int cols,
                                 const int* starts, const double* weights,
                                 int paths, int taps, int trials, double* out) {
    if (rows!=49 || cols!=1801 || paths!=162 || taps!=15 || trials!=1024) return 1;
    for (int i=0; i<N; ++i) if (!(std::abs(z[i])<=24)) return 2;
    Peaks peaks;
    try {
        static Device gpu;
        gpu.compute(z,starts,weights,peaks);
    } catch (const std::exception& e) {
        std::fprintf(stderr,"Screening failed: %s\n",e.what());
        return 3;
    }
    for (float v : peaks) if (!std::isfinite(v)) return 4;
    // Error per score < 0.05, including FP32 scaling. Compare two estimates,
    // so retain every tile within 0.101 of the coarse maximum.
    const double limit = *std::max_element(peaks.begin(),peaks.end()) - 0.101;
    double best = -std::numeric_limits<double>::infinity();
    for (int p=0; p<162; ++p) {
        int first=8,last=-1;
        for (int tile=0; tile<8; ++tile) if (peaks[p*8+tile]>=limit) {
            first=std::min(first,tile);
            last=tile;
        }
        if (last<0) continue;
        int local[49];
        for (int r=0; r<49; ++r) local[r]=starts[p*49+r]+first*128;
        double result[5];
        int error=exact_search(z,49,1801,local,weights+p*49*15,1,15,(last-first+1)*128,result);
        if (error) return 5;
        if (result[0]>best) {
            best=result[0];
            std::copy(result,result+5,out);
            out[1]=p;
            out[3]+=first*128;
        }
    }
    return std::isfinite(best)?0:6;
}
