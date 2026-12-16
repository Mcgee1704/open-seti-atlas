// Approximate features for prioritization only. No rejection based on these scores.
__kernel void moments(__global const float *power,__global float2 *stats) {
    int r=get_group_id(0),i=get_local_id(0);
    float2 s=0;
    for(int j=i;j<1801;j+=128) {
        float v=native_log2(power[r*1801+j])-20.0f;
        s+=(float2)(v,v*v);
    }
    __local float2 partial[128];
    partial[i]=s;
    for(int k=64;k>0;k/=2){
        barrier(CLK_LOCAL_MEM_FENCE);
        if(i<k) partial[i]+=partial[i+k];
    }
    if(!i){
        float2 m=partial[0]/1801.0f;
        stats[r]=(float2)(m.x+20.0f,rsqrt(fmax(m.y-m.x*m.x,1.e-10f)));
    }
}

// Two feature sets with eight predictors each. Neither matches the full grid.
__kernel void fast_features(__global const float *x,__global const float2 *stats,
                            __global float8 *features) {
#if TRACKS == 3
    int s=get_global_id(0)/3072, i=get_local_id(0), col=get_global_id(0)%1024+388;
    int slope=((get_global_id(0)/1024)%3-1)*2;
    float2 prev[12];
    prev[0]=0;
    #pragma unroll
    for(int j=1;j<12;j++) prev[j]=INFINITY;
    float2 a=-INFINITY,b=-INFINITY,c=-INFINITY,d=-INFINITY;
    for(int t=0;t<49;t++){
        int r=s*49+t;
        float3 v=(native_log2(vload3(0,x+r*1801+col+(t-24)*slope-1))-stats[r].x)*stats[r].y;
        float2 p=prev[0]+(float2)(v.y,(v.x+v.y+v.z)*0.57735027f);
        a=fmax(a,p-prev[1]);
        b=fmax(b,p-prev[3]);
        c=fmax(c,p-prev[7]);
        d=fmax(d,p-prev[11]);
        #pragma unroll
        for(int j=11;j>0;j--)prev[j]=prev[j-1];
        prev[0]=p;
    }
    __local float8 tiles[128];
    tiles[i]=(float8)(a*0.70710678f,b*0.5f,c*0.35355339f,d*0.28867513f);
#else
    int s=get_global_id(0)/1024, i=get_local_id(0), col=get_global_id(0)%1024+388;
    float2 u=-INFINITY,v=-INFINITY,w=-INFINITY;
    float2 a=-INFINITY,b=-INFINITY,c=-INFINITY,d=-INFINITY;
    for(int t=0;t<49;t++){
        int r=s*49+t;
        float2 z=(native_log2(vload2(0,x+r*1801+col))-stats[r].x)*stats[r].y;
        float2 p=(float2)(z.x,(z.x+z.y)*0.70710678f);
        a=fmax(a,p);
        b=fmax(b,p+u);
        c=fmax(c,p+u+v);
        d=fmax(d,p+u+v+w);
        w=v;v=u;u=p;
    }
    __local float8 tiles[128];
    tiles[i]=(float8)(a,b*0.70710678f,c*0.57735027f,d*0.5f);
#endif
    for(int k=64;k>0;k/=2) {
        barrier(CLK_LOCAL_MEM_FENCE);
        if(i<k) tiles[i]=fmax(tiles[i],tiles[i+k]);
    }
    if(!i) features[get_group_id(0)]=tiles[0];
}
__kernel void logistic(__global const float8 *f,__global const float *model,
                       __global float *out,__global float8 *training){
    int i=get_global_id(0);
    float8 best=f[i*8*TRACKS];
    for(int j=1;j<8*TRACKS;j++) best=fmax(best,f[i*8*TRACKS+j]);
    training[i]=best;
    float8 w=vload8(0,model);
    out[i]=dot(w.lo,best.lo)+dot(w.hi,best.hi)+model[8];
}
