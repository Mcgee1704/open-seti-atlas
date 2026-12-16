// Functions mul, rot and the radix 2, 4 and 5 stages come from ../fft.cl.
__kernel void compensate(__global const char4 *data,__global float2 *out,
                         int pol,int steps){
    int i=get_global_id(0),n=get_global_size(0);
    float2 x=convert_float2(pol?data[i].zw:data[i].xy);
    // Relative time in observation spans. Subtract the midpoint as an integer.
    float u=convert_float(i-n/2)/convert_float(n);
    out[i]=steps?mul(x,rot(-3.141592653589793f*(float)steps*u*u)):x;
}

inline void butterfly(float2 a, float2 b, float2 c, float2 d, float2 w, float2 *out) {
    b=mul(b,w);
    float2 w2=mul(w,w);
    c=mul(c,w2);
    d=mul(d,mul(w,w2));
    float2 h=b-d, z=(float2)(h.y,-h.x);
    out[0]=(a+c)+(b+d);
    out[1]=(a-c)+z;
    out[2]=(a+c)-(b+d);
    out[3]=(a-c)-z;
}

// One work item combines two consecutive radix-four Stockham stages.
// Independent input columns share their first twiddle, then transpose in registers.
__kernel void fused(__global const float2 *x,__global float2 *y,int p){
    int i=get_global_id(0),count=get_global_size(0);
    int k=i&(p-1);
    int base=(i-k)*16+k;
    float2 w=rot(-6.283185307179586f*(float)k/(float)(4*p));
    float2 tmp[16];
    #pragma unroll
    for(int m=0;m<4;m++){
        int j=i+m*count;
        butterfly(x[j],x[j+4*count],x[j+8*count],x[j+12*count],w,tmp+4*m);
    }
    #pragma unroll
    for(int l=0;l<4;l++){
        float2 tw=rot(-6.283185307179586f*(float)(k+l*p)/(float)(16*p));
        float2 out[4];
        butterfly(tmp[l],tmp[l+4],tmp[l+8],tmp[l+12],tw,out);
        #pragma unroll
        for(int b=0;b<4;b++)
            y[base+(l+4*b)*p]=out[b];
    }
}
