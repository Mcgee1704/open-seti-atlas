// Single-core offline checker. stdin: N interleaved signed-byte IQ pairs.
// stdout: direct and FFT arrays in that order, each [2,N/2] little-endian doubles.
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>
typedef struct { double r,i; } z;
static inline z mul(z a,z b){return (z){a.r*b.r-a.i*b.i,a.r*b.i+a.i*b.r};}
static void fft(z *x,int n,z *roots,int inv){
    for(int i=1,j=0;i<n;++i){
        int b=n/2;
        for(;j&b;b>>=1)j^=b;
        j^=b;
        if(i<j){z t=x[i];x[i]=x[j];x[j]=t;}
    }
    for(int m=1;m<n;m*=2)for(int j=0;j<n;j+=2*m)
        for(int k=0;k<m;++k){
            z w=roots[k*(n/(2*m))];
            if(inv)w.i=-w.i;
            z a=x[j+k],b=mul(x[j+k+m],w);
            x[j+k]=(z){a.r+b.r,a.i+b.i};
            x[j+k+m]=(z){a.r-b.r,a.i-b.i};
        }
}
static double now(int type){
    struct timespec t;clock_gettime(type,&t);return t.tv_sec+1e-9*t.tv_nsec;
}
int main(int argc,char **argv){
    if(argc!=2)return 1;
    int n=atoi(argv[1]);
    if(n<8||n>131072||(n&(n-1)))return 2;
    int8_t *raw=malloc(4*n);
    double *u=malloc(n*sizeof(double)),*out=malloc(n*sizeof(double));
    z *x=malloc(2*n*sizeof(z)),*roots=malloc(n*sizeof(z));
    if(!raw||!u||!out||!x||!roots||fread(raw,4,n,stdin)!=(size_t)n||getchar()!=EOF)return 3;
    for(int run=0;run<6;++run){
        double t=now(CLOCK_MONOTONIC),cpu=now(CLOCK_PROCESS_CPUTIME_ID);
        if(run)for(int j=0;j<n;++j){
            double a=-acos(-1.)*j/n;
            roots[j]=(z){cos(a),sin(a)};
        }
        for(int s=0;s<2;++s){
            double mean=0,var=0;
            for(int i=0;i<n;++i){
                int8_t *a=raw+4*i;
                int p=a[0]*a[0]+a[1]*a[1],q=a[2]*a[2]+a[3]*a[3];
                u[i]=s?(p+q?(double)(p-q)/(p+q):0):log1p(p+q);
                mean+=u[i];
            }
            mean/=n;
            for(int i=0;i<n;++i){u[i]-=mean;var+=u[i]*u[i];}
            var/=n;
            if(!var)return 4;
            if(run){
                for(int i=0;i<2*n;++i)x[i]=(z){i<n?u[i]:0,0};
                fft(x,2*n,roots,0);
                for(int i=0;i<2*n;++i)x[i]=(z){x[i].r*x[i].r+x[i].i*x[i].i,0};
                fft(x,2*n,roots,1);
            }
            for(int k=1;k<=n/2;++k){
                double dot=0;
                if(run)dot=x[k].r/(2*n);
                else{
                    #pragma omp simd reduction(+:dot)
                    for(int i=0;i<n-k;++i)dot+=u[i]*u[i+k];
                }
                out[s*(n/2)+k-1]=dot/(var*sqrt(n-k));
            }
        }
        fprintf(stderr,"%d %.9f %.9f\n",run,now(CLOCK_MONOTONIC)-t,now(CLOCK_PROCESS_CPUTIME_ID)-cpu);
        if((run==0||run==5)&&fwrite(out,sizeof(double),n,stdout)!=(size_t)n)return 5;
    }
    return fflush(stdout)!=0;
}
