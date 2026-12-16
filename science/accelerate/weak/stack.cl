#pragma OPENCL FP_CONTRACT OFF
// One group covers 128 center frequencies of a single rate and phase.
__kernel __attribute__((reqd_work_group_size(128,1,1)))
void search(__global const float *z, __global const int *offset,
            __global const float4 *weights, __global float4 *out) {
    int id=get_group_id(0), lane=get_local_id(0);
    int h=id/8, col=(id%8)*128+lane;
    float on=0, ref=0, best=-INFINITY, weakest=INFINITY, high=-INFINITY;
    for(int s=0;s<6;s++){
        float total=0;
        #pragma unroll 7
        for(int t=0;t<49;t++){
            int r=s*49+t, a=h*294+r;
            int k=r*1801+offset[a]+col;
            float4 w=weights[a];
            total+=w.x*z[k]+w.y*z[k+1]+w.z*z[k+2];
        }
        if(s%2==0){on+=total;best=fmax(best,total);weakest=fmin(weakest,total);}
        else {ref+=total;high=fmax(high,total);}
    }
    #ifdef REPEAT
    float second=(weakest-fmax(0.f,high-10.5f))/7.f;
    #else
    float second=(on-ref)*0.05832118435198043f;
    #endif
    float2 v=(float2)((best-ref/3.f)*0.12371791482634838f,
                      second);
    int2 ix=(int2)(col);
    __local float2 peaks[128];
    __local int2 indices[128];
    peaks[lane]=v;
    indices[lane]=ix;
    for(int n=64;n>0;n/=2){
        barrier(CLK_LOCAL_MEM_FENCE);
        if(lane<n){
            float2 b=peaks[lane+n];
            int2 j=indices[lane+n];
            ix=select(ix,j,(b>v)|((b==v)&(j<ix)));
            v=fmax(v,b);
            peaks[lane]=v;
            indices[lane]=ix;
        }
    }
    if(!lane)out[id]=(float4)(v,convert_float2(ix));
}
