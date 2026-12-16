// Each group covers a subset of paths for one window and one spectral width.
#pragma OPENCL FP_CONTRACT OFF
__kernel __attribute__((reqd_work_group_size(128,1,1)))
void search(__global const float *prefix, __global const short *shifts,
            __global const int8 *jobs, __global float4 *result) {
    int id=get_group_id(0), lane=get_local_id(0);
    int8 j=jobs[id];
    int width=j.s0, step=j.s1, base=j.s2, first=j.s3, count=j.s4, rate0=j.s5;
    float4 best=(float4)(-INFINITY);
    int4 arg=(int4)(2147483647);
    int ncol=1024/step;
    for(int k=first+lane; k<first+count; k+=128){
        int r=rate0+k/ncol;
        int left=base+(k%ncol)*step;
        int edge=abs((int)shifts[49*r]);
        if(left<edge || left+width+edge>33545) continue;
        float y[49];
        float sum=0, spike=-INFINITY;
        #pragma unroll
        for(int t=0;t<49;t++){
            int p=t*33546+left+shifts[49*r+t];
            float v=prefix[p+width]-prefix[p];
            y[t]=v;
            sum+=v;
            spike=fmax(spike,v);
        }
        // A single integration carries no drift information.
        if(r!=rate0) spike=-INFINITY;
        float mu=sum/49.0f;
        float g=-INFINITY, tri=-INFINITY, pulse=-INFINITY;
        // GENERATED_TEMPLATES
        float4 value=(float4)(spike,g,tri,pulse);
        arg=select(arg,(int4)(k),value>best);
        best=fmax(best,value);
    }
    __local float4 scores[128];
    __local int4 ids[128];
    scores[lane]=best;
    ids[lane]=arg;
    for(int s=64;s>0;s/=2){
        barrier(CLK_LOCAL_MEM_FENCE);
        if(lane<s){
            float4 b=scores[lane+s];
            int4 ix=ids[lane+s];
            int4 pick=(b>best)|((b==best)&(ix<arg));
            arg=select(arg,ix,pick);
            best=fmax(best,b);
            scores[lane]=best;
            ids[lane]=arg;
        }
    }
    if(!lane){
        result[id*2]=best;
        result[id*2+1]=convert_float4(arg);
    }
}
