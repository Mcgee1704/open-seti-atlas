// Keep the final rotation and five-way butterfly in the original order.
// The second layout shares the last 8-point transform across a work group.
inline void power5(float2 a, float2 b, float2 c, float2 d, float2 e,
                   int i, int count, float2 *y) {
    float2 w=rot(-6.283185307179586f*(float)i/(float)(5*count));
    b=mul(b,w);
    float2 w2=mul(w,w);
    c=mul(c,w2);
    d=mul(d,mul(w,w2));
    e=mul(e,mul(w2,w2));
    float2 h=b+e,j=c+d,u=b-e,v=c-d;
    float2 t=a+0.309016994375f*h-0.809016994375f*j;
    float2 q=a-0.809016994375f*h+0.309016994375f*j;
    float2 l=0.951056516295f*u+0.587785252292f*v;
    float2 m=0.587785252292f*u-0.951056516295f*v;
    float2 il=(float2)(l.y,-l.x),im=(float2)(m.y,-m.x);
    y[0]=a+h+j;
    y[1]=t+il;
    y[2]=q+im;
    y[3]=q-im;
    y[4]=t-il;
}

__kernel __attribute__((reqd_work_group_size(128,1,1)))
void finish_checked(__global const float2 *x, __global float *p, int pol, int variant) {
    int t=get_local_id(0),count=get_global_size(0);
    int i=get_global_id(0);
    float2 y[5];
    __local float2 tile[5][8][16];
    volatile __local float2 freeze[128];
    if(variant & 4) {
        int lane=t%16, m=t/16;
        int k=get_group_id(0)*16+lane, span=count/8;
        if(m<5) {
            int from=k+m*span, stride=5*span;
            float2 w=rot(-6.283185307179586f*(float)k/(float)(4*span));
            float2 a[4],b[4];
            butterfly(x[from],x[from+2*stride],x[from+4*stride],x[from+6*stride],w,a);
            butterfly(x[from+stride],x[from+3*stride],x[from+5*stride],x[from+7*stride],w,b);
            #pragma unroll
            for(int j=0;j<4;j++) {
                float2 tw=rot(-6.283185307179586f*(float)(k+j*span)/(float)(8*span));
                float2 d=mul(b[j],tw);
                tile[m][j][lane]=a[j]+d;
                tile[m][j+4][lane]=a[j]-d;
            }
        }
        barrier(CLK_LOCAL_MEM_FENCE);
        i=k+m*span;
        power5(tile[0][m][lane],tile[1][m][lane],tile[2][m][lane],
               tile[3][m][lane],tile[4][m][lane],i,count,y);
    } else {
        power5(x[i],x[i+count],x[i+2*count],x[i+3*count],x[i+4*count],i,count,y);
    }
    #pragma unroll
    for(int r=0;r<5;r++) {
        float2 z=y[r];
        int k=i+r*count;
        float value;
        switch(variant&3) {
        case 0: value=dot(z,z); break;
        case 1: value=fma(z.x,z.x,z.y*z.y); break;
        case 2: value=fma(z.y,z.y,z.x*z.x); break;
        default: {
            freeze[t]=z;
            float2 saved=freeze[t];
            value=dot(saved,saved);
        }
        }
        value/=(float)(count*5);
        p[k]=pol?p[k]+value:value;
    }
}
