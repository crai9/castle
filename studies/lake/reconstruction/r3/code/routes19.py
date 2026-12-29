"""On the two reopened solids, check support, real overhead and crossing obstructions."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def actual19(g,paths):
 tri=g['v'][g['f']]
 take=np.all(tri.max(1)>np.array([1.,149.,62.49]),axis=1)&np.all(tri.min(1)<np.array([18.41,186.12,80.]),axis=1)
 ids,remap=np.unique(g['f'][take],return_inverse=True)
 bvh=BVHTree.FromPolygons(g['v'][ids].tolist(),remap.reshape(-1,3).tolist(),all_triangles=True)
 names=g['names'][g['ids'][take]]
 report={}
 for key,route in paths.items():
  if key in ['north_gallery','turning_bay']:continue
  errors=[];hmax=0.;hmin=10.;bad=set();n=0;cross=0;ff={}
  line=np.asarray(route['points'])
  for width in [-1.,-.5,0.,.5,1.]:
   P=line.copy()
   P[:,:2]+=np.asarray(route['offsets'])*route['width']*width
   for i,a in enumerate(P):
    n+=1
    q,_,j,_=bvh.ray_cast(a+[0,0,2.17],(0.,0.,-1.),3.)
    if j is None:
     errors.append([i,width,'missing'])
    else:
     k=str(names[j]);e=abs(q.z-a[2]);hmax=max(hmax,float(e))
     if e>.003:errors.append([i,width,k,float(e)])
     ff[k]=ff.get(k,0)+1
    q,_,j,length=bvh.ray_cast(a+[0,0,.191],(0.,0.,1.),10.)
    if j is not None:
     h=length+.191;hmin=min(hmin,h)
     if h<2.18:errors.append([i,width,'ceiling',str(names[j]),h])
   for span in (P,P[::-1]):
    for p,q in zip(span,span[1:]):
     for h in (.247,1.145,1.933):
      u=Vector(q-p)
      if u.length<1.e-6:continue
      cross+=1
      _,__,j,___=bvh.ray_cast(Vector(p)+Vector((0.,0.,h)),u.normalized(),u.length)
      if j is not None:bad.add(str(names[j]))
  report[key]=dict(samples=n,bearing=ff,vertical_error=hmax,min_head=hmin,issues=errors[:9],blocked=sorted(bad),crossing_tests=cross)
  print('NORTH STAIRS',key,n,round(hmax,6),round(hmin,3),str(errors[:3]),bad,flush=True)
 return report
