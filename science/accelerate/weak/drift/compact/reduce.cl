// Inputs are nonnegative finite float powers. Propagate invalid data to the host.
#pragma OPENCL EXTENSION cl_khr_fp64 : enable
typedef struct { double total; float peak; int at; } peak_t;
__kernel __attribute__((reqd_work_group_size(128,1,1)))
void reduce_power(__global const float *power, __global peak_t *out) {
    int t=get_local_id(0), w=get_group_id(0);
    peak_t r={0.,-1.f,0};
    for(int k=t;k<4096;k+=128){
        float x=power[w*4096+k];
        r.total+=(x>=0.f && isfinite(x))?(double)x:(double)NAN;
        if(x>r.peak){ r.peak=x; r.at=k; }
    }
    __local peak_t part[128];
    part[t]=r;
    for(int n=64;n>0;n/=2){
        barrier(CLK_LOCAL_MEM_FENCE);
        if(t<n){
            peak_t b=part[t+n];
            r.total+=b.total;
            if(b.peak>r.peak || (b.peak==r.peak && b.at<r.at)){
                r.peak=b.peak; r.at=b.at;
            }
            part[t]=r;
        }
    }
    if(t==0) out[w]=r;
}

// Any value inside the rounding guard triggers a full replay, even on a tie.
// Keep the actual count even if it exceeds the fast-path capacity.
__kernel void collect(__global const float *power, __global const peak_t *peaks,
                      float low, float high, int capacity, __global int *result) {
    int i=get_global_id(0);
    if(peaks[i/4096].peak<low) return;
    float p=power[i];
    if(p>=low){
        if(p<=high) atomic_or(result+1,1);
        int slot=atomic_inc(result);
        if(slot<capacity) result[slot+2]=i;
    }
}

inline float2 input_point(__global const char4 *data,int i,int n,int pol,int step) {
    float2 x=convert_float2(pol?data[i].zw:data[i].xy);
    float u=convert_float(i-n/2)/convert_float(n);
    return step?mul(x,rot(-3.141592653589793f*(float)step*u*u)):x;
}

// Transpose the first 16 outputs per work item into consecutive global writes.
__kernel __attribute__((reqd_work_group_size(128,1,1)))
void first_tile(__global const char4 *data,__global float2 *y,int pol,int step){
    int i=get_global_id(0),t=get_local_id(0),count=get_global_size(0);
    float2 tmp[16];
    #pragma unroll
    for(int m=0;m<4;m++){
        int j=i+m*count;
        float2 in[4];
        #pragma unroll
        for(int k=0;k<4;k++)
            in[k]=input_point(data,j+k*4*count,count*16,pol,step);
        butterfly(in[0],in[1],in[2],in[3],(float2)(1.f,-0.f),tmp+4*m);
    }
    __local float2 tile[128][17];
    #pragma unroll
    for(int l=0;l<4;l++){
        float2 tw=rot(-6.283185307179586f*(float)l/16.f);
        float2 out[4];
        butterfly(tmp[l],tmp[l+4],tmp[l+8],tmp[l+12],tw,out);
        #pragma unroll
        for(int b=0;b<4;b++) tile[t][l+4*b]=out[b];
    }
    barrier(CLK_LOCAL_MEM_FENCE);
    #pragma unroll
    for(int l=0;l<16;l++)
        y[get_group_id(0)*2048+128*l+t]=tile[8*l+t/16][t%16];
}

// Final radix five, using the same operation order as the reference kernels.
__kernel void finish_power(__global const float2 *x,__global float *p,int pol){
    int i=get_global_id(0), count=get_global_size(0);
    float2 w=rot(-6.283185307179586f*(float)i/(float)(5*count));
    float2 a=x[i], b=mul(x[i+count],w);
    float2 w2=mul(w,w);
    float2 c=mul(x[i+2*count],w2);
    float2 d=mul(x[i+3*count],mul(w,w2));
    float2 e=mul(x[i+4*count],mul(w2,w2));
    float2 h=b+e,j=c+d,u=b-e,v=c-d;
    float2 t=a+0.309016994375f*h-0.809016994375f*j;
    float2 q=a-0.809016994375f*h+0.309016994375f*j;
    float2 l=0.951056516295f*u+0.587785252292f*v;
    float2 m=0.587785252292f*u-0.951056516295f*v;
    float2 il=(float2)(l.y,-l.x),im=(float2)(m.y,-m.x);
    float2 y[5]={a+h+j,t+il,q+im,q-im,t-il};
    #pragma unroll
    for(int r=0;r<5;r++){
        float value=dot(y[r],y[r])/(float)(count*5);
        int k=i+r*count;
        p[k]=pol?p[k]+value:value;
    }
}
