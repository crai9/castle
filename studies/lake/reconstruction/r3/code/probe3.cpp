#include <algorithm>
#include <cmath>
#include <vector>
#include <limits>
// Sample upper surfaces at arbitrary world-space XY stations without quantising slopes to a raster.
// Return exact barycentric heights, face ids and exterior normals. Uses only the private frozen geometry.
extern "C" void cast3(int nf,const int *f,const double *v,int nq,const double *pq,double *out,int *owner,double *slope) {
    if (!nq) return;
    double x0=1e9,x1=-x0,y0=x0,y1=-x0;
    for(int i=0;i<nq;++i){
        x0=std::min(x0,pq[2*i]);x1=std::max(x1,pq[2*i]);
        y0=std::min(y0,pq[2*i+1]);y1=std::max(y1,pq[2*i+1]);
    }
    const double r=std::max(0.62,std::max(x1-x0,y1-y0)/1400.);
    auto col=[=](double x){return int(std::floor((x-x0)/r));};
    auto row=[=](double y){return int(std::floor((y-y0)/r));};
    int w=col(x1)+1,h=row(y1)+1;
    std::vector<int> first(w*h,-1),next(nq,-1);
    for(int i=0;i<nq;++i){
        int j=col(pq[i*2])+w*row(pq[i*2+1]);
        next[i]=first[j];first[j]=i;
        owner[i]=-1;out[i]=-999;slope[i]=0;
    }
    for(int k=0;k<nf;++k) {
        const double *a=v+3*f[3*k],*b=v+3*f[3*k+1],*c=v+3*f[3*k+2];
        double l=std::min({a[0],b[0],c[0]})-1e-7,t=std::min({a[1],b[1],c[1]})-1e-7;
        double u=std::max({a[0],b[0],c[0]})+1e-7,g=std::max({a[1],b[1],c[1]})+1e-7;
        if(u<x0 || g<y0 || l>x1 || t>y1)continue;
        int i0=std::max(0,col(l)),i1=std::min(w-1,col(u)),j0=std::max(0,row(t)),j1=std::min(h-1,row(g));
        double bx=b[0]-a[0],by=b[1]-a[1],bz=b[2]-a[2],cx=c[0]-a[0],cy=c[1]-a[1],cz=c[2]-a[2];
        double det=bx*cy-by*cx;if(std::abs(det)<1e-12)continue;
        double slope2=((by*cz-bz*cy)*(by*cz-bz*cy)+(bz*cx-bx*cz)*(bz*cx-bx*cz))/(det*det);
        for (int j=j0;j<=j1;++j) for(int i=i0;i<=i1;++i) for(int q=first[j*w+i];q>=0;q=next[q]) {
            double x=pq[q*2]-a[0],y=pq[q*2+1]-a[1];
            double s=(x*cy-y*cx)/det,p=(y*bx-x*by)/det;
            if(s< -1e-8||p< -1e-8||s+p>1.00000001)continue;
            double z=a[2]+bz*s+cz*p;if (z>out[q]){out[q]=z;owner[q]=k;slope[q]=std::sqrt(slope2);}
        }
    }
}
