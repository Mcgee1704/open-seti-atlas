// butterfly() and rot() are the same operations as the archived OpenCL bank.
// A local transpose replaces a global write and read for each 256-point tile.
inline void column16(__private float2 *a, int k, int p) {
    float2 w=rot(-6.283185307179586f*(float)k/(float)(4*p));
    float2 tmp[16];
    #pragma unroll
    for(int m=0;m<4;m++)
        butterfly(a[m],a[m+4],a[m+8],a[m+12],w,tmp+4*m);
    #pragma unroll
    for(int l=0;l<4;l++){
        float2 tw=rot(-6.283185307179586f*(float)(k+l*p)/(float)(16*p));
        float2 out[4];
        butterfly(tmp[l],tmp[l+4],tmp[l+8],tmp[l+12],tw,out);
        #pragma unroll
        for(int b=0;b<4;b++) a[l+4*b]=out[b];
    }
}

__kernel __attribute__((reqd_work_group_size(128,1,1)))
void tile256(__global const float2 *x, __global float2 *y, int p){
    int t=get_local_id(0), m=t/8, lane=t%8;
    int i=get_group_id(0)*8+lane, count=get_global_size(0)/16;
    int k=i&(p-1);
    float2 a[16];
    #pragma unroll
    for(int j=0;j<16;j++) a[j]=x[i+(m+16*j)*count];
    column16(a,k,p);
    __local float2 tile[2048];
    #pragma unroll
    for(int j=0;j<16;j++) tile[j*128+(t^(j*8))]=a[j];
    barrier(CLK_LOCAL_MEM_FENCE);
    #pragma unroll
    for(int j=0;j<16;j++) a[j]=tile[m*128+(t^(j*8))];
    column16(a,k+m*p,16*p);
    int base=(i-k)*256+k+m*p;
    #pragma unroll
    for(int j=0;j<16;j++) y[base+j*16*p]=a[j];
}

// Preserve the last radix-four followed by radix-two butterfly order.
__kernel void tail8(__global const float2 *x,__global float2 *y,int p){
    int i=get_global_id(0), count=get_global_size(0), k=i&(p-1);
    float2 w=rot(-6.283185307179586f*(float)k/(float)(4*p));
    float2 a[4],b[4];
    butterfly(x[i],x[i+2*count],x[i+4*count],x[i+6*count],w,a);
    butterfly(x[i+count],x[i+3*count],x[i+5*count],x[i+7*count],w,b);
    int base=(i-k)*8+k;
    #pragma unroll
    for(int j=0;j<4;j++){
        float2 tw=rot(-6.283185307179586f*(float)(k+j*p)/(float)(8*p));
        float2 d=mul(b[j],tw);
        y[base+j*p]=a[j]+d;
        y[base+(j+4)*p]=a[j]-d;
    }
}
