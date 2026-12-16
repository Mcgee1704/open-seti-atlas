// One 256-thread group per row. Values stay in local memory during sorting.
#pragma OPENCL EXTENSION cl_khr_fp64 : enable
#pragma OPENCL FP_CONTRACT OFF
#define ROW 1801
#define N (49*ROW)
inline double select_row(__local double *v, int id) {
    for (int span=2; span<=2048; span*=2) {
        for (int gap=span/2; gap>0; gap/=2) {
            barrier(CLK_LOCAL_MEM_FENCE);
            #pragma unroll
            for (int p=id; p<1024; p+=256) {
                int i = p + (p & -gap);
                double a = v[i], b = v[i+gap];
                v[i] = (i & span) ? fmax(a,b) : fmin(a,b);
                v[i+gap] = (i & span) ? fmin(a,b) : fmax(a,b);
            }
        }
    }
    barrier(CLK_LOCAL_MEM_FENCE);
    double median=v[900];
    barrier(CLK_LOCAL_MEM_FENCE);
    return median;
}
__kernel void normalize_rows(__global const float *raw, __global float *z) {
    int id=get_local_id(0), off=get_group_id(0)*ROW;
    __local double v[2048];
    double y[8];
    #pragma unroll
    for(int k=0;k<8;k++) {
        int i=id+256*k;
        v[i]=y[k]= i<ROW ? log((double)raw[off+i]) : INFINITY;
    }
    double center=select_row(v,id);
    #pragma unroll
    for(int k=0;k<8;k++) v[id+256*k]=fabs(y[k]-center);
    double scale=fmax(1.4826*select_row(v,id),1.0e-6);
    #pragma unroll
    for(int k=0;k<8;k++) {
        int i=id+256*k;
        if(i<ROW) z[off+i]=(float)clamp((y[k]-center)/scale,-12.0,12.0);
    }
}
// Each thread computes one channel's median over time.
__kernel void subtract_channel(__global float *z) {
    int i=get_global_id(0), base=(i/ROW)*N+(i%ROW);
    float v[64];
    #pragma unroll
    for(int j=0;j<64;j++) v[j]= j<49 ? z[base+j*ROW] : INFINITY;
    #pragma unroll
    for(int span=2;span<=64;span*=2) {
        #pragma unroll
        for(int gap=span/2;gap>0;gap/=2) {
            #pragma unroll
            for(int j=0;j<64;j++) if(!(j&gap)) {
                float a=v[j], b=v[j+gap];
                v[j]=(j&span)?fmax(a,b):fmin(a,b);
                v[j+gap]=(j&span)?fmin(a,b):fmax(a,b);
            }
        }
    }
    float center=v[24];
    #pragma unroll
    for(int j=0;j<49;j++) z[base+j*ROW]-=center;
}
