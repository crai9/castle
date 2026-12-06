/* Native-pixel triangle visibility. Clip in homogeneous space before division.
   Called by compare_plates.py with Blender's evaluated projection matrix. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
typedef struct { double x,y,w; } Point;
static void draw(Point a,Point b,Point c,int width,int height,int face,float *depth,int32_t *faces) {
    Point tri[3]={a,b,c};
    for(int i=0;i<3;i++){
        tri[i].x=width*(.5+.5*tri[i].x/tri[i].w);
        tri[i].y=height*(.5-.5*tri[i].y/tri[i].w);
    }
    a=tri[0]; b=tri[1]; c=tri[2];
    double det=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
    if(fabs(det)<1e-10)return;
    int x0=fmax(0,floor(fmin(a.x,fmin(b.x,c.x)))), x1=fmin(width-1,ceil(fmax(a.x,fmax(b.x,c.x))));
    int y0=fmax(0,floor(fmin(a.y,fmin(b.y,c.y)))), y1=fmin(height-1,ceil(fmax(a.y,fmax(b.y,c.y))));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
        double dx=x+.5-a.x,dy=y+.5-a.y;
        double u=(dx*(c.y-a.y)-dy*(c.x-a.x))/det, v=((b.x-a.x)*dy-(b.y-a.y)*dx)/det;
        if(u<0 || v<0 || u+v>1)continue;
        float inv=(1-u-v)/a.w+u/b.w+v/c.w;
        int pixel=y*width+x;
        if(inv>depth[pixel]) {depth[pixel]=inv;faces[pixel]=face;}
    }
}
void raster(const Point *p,const int32_t *idx,int count,int w,int h,float *depth,int32_t *faces) {
    for(int i=0;i<count;i++) {
        Point poly[4]; int n=0;
        for(int j=0;j<3;j++){
            Point a=p[idx[i*3+j]], b=p[idx[i*3+(j+1)%3]];
            if(a.w>=.1)poly[n++]=a;
            if((a.w<.1)!=(b.w<.1)){
                double t=(.1-a.w)/(b.w-a.w);
                poly[n++]=(Point){a.x+t*(b.x-a.x),a.y+t*(b.y-a.y),.1};
            }
        }
        for(int j=2;j<n;j++)draw(poly[0],poly[j-1],poly[j],w,h,i,depth,faces);
    }
}
