// Forward Stockham transform. p is the product of the preceding radices.
#pragma OPENCL FP_CONTRACT ON
inline float2 mul(float2 x, float2 w) {
    return (float2)(x.x*w.x-x.y*w.y, x.x*w.y+x.y*w.x);
}
inline float2 rot(float a){
    float c;
    float s=sincos(a,&c);
    return (float2)(c,s);
}
__kernel void unpack(__global const char4 *x,__global float2 *y,int pol){
    int i=get_global_id(0);
    y[i]=convert_float2(pol?x[i].zw:x[i].xy);
}
__kernel void stage(__global const float2 *x,__global float2 *y,int p,int radix){
    int i=get_global_id(0), count=get_global_size(0);
    int k=i&(p-1);
    int out=(i-k)*radix+k;
    float2 w=rot(-6.283185307179586f*(float)k/(float)(radix*p));
    float2 a=x[i], b=mul(x[i+count],w);
    if(radix==2){
        y[out]=a+b;
        y[out+p]=a-b;
        return;
    }
    float2 w2=mul(w,w);
    float2 c=mul(x[i+2*count],w2);
    float2 d=mul(x[i+3*count],mul(w,w2));
    if(radix==4){
        float2 h=b-d;
        float2 z=(float2)(h.y,-h.x);
        y[out]=(a+c)+(b+d);
        y[out+p]=(a-c)+z;
        y[out+2*p]=(a+c)-(b+d);
        y[out+3*p]=(a-c)-z;
    }else{
        float2 e=mul(x[i+4*count],mul(w2,w2));
        float2 h=b+e,j=c+d,u=b-e,v=c-d;
        float2 t=a+0.309016994375f*h-0.809016994375f*j;
        float2 q=a-0.809016994375f*h+0.309016994375f*j;
        float2 l=0.951056516295f*u+0.587785252292f*v;
        float2 m=0.587785252292f*u-0.951056516295f*v;
        float2 il=(float2)(l.y,-l.x),im=(float2)(m.y,-m.x);
        y[out]=a+h+j;
        y[out+p]=t+il;
        y[out+2*p]=q+im;
        y[out+3*p]=q-im;
        y[out+4*p]=t-il;
    }
}
__kernel void power_sum(__global const float2 *x,__global float *p,int pol){
    int i=get_global_id(0);
    float value=dot(x[i],x[i])/(float)get_global_size(0);
    p[i]=pol?p[i]+value:value;
}
