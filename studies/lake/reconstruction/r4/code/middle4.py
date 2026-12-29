"""Match the accepted sub-solids by tag. Carry their materials through local edits."""
from site4 import *
from functools import lru_cache
from src.rear.upper.common import ShellBuilder
from src.rear.geometry import middle
from src.rear.approach.assemble import _p4_bucket_name as bucket
from src.greybox.rear_approach_layout import layout_parts
from shapely.geometry import MultiPoint,Polygon
@lru_cache(None)
def groups(grey):
 if grey:return {k:v.parts for k,v in layout_parts().items() if k.startswith('STR_RearMiddle')}
 b=ShellBuilder();middle.build(b)
 d=defaultdict(dict)
 for tag,p in b.parts.items():d[bucket(tag)][tag]=p
 return dict(d)
def slices(k,v,grey):
 parts=groups(grey)[k]
 i=len(v)-sum(len(p) for p,_ in parts.values())
 assert i==0,(k,i)
 for t,(p,f)in parts.items():
  j=i+len(p);p=np.asarray(p)
  assert abs(v[i:j,:2]-p[:,:2]).max()<1e-4,(k,t,i)
  yield t,slice(i,j)
  i=j
def measure():
 d={}
 for grey in [False,True]:
  g=geometry('Q',grey)
  for k,parts in groups(grey).items():
   if "Spire" in k or k=="P4_LeftGable":continue
   v=g['v'][indices(g,k)]
   try:stats=list(slices(k,v,grey))
   except AssertionError as e:print('mismatch',e);continue
   if grey:continue
   for t,s in stats:
    h=v[s]
    shape=MultiPoint(h[:,:2]).convex_hull
    d[t]=[k,h.min(0).tolist(),h.max(0).tolist(),list(shape.exterior.coords) if shape.geom_type=='Polygon' else []]
    if shape.area>26 and h[:,2].max()>74 and h[:,0].min()<47 and h[:,1].max()>78:
     print(t, 'x/y/z',h.min(0).round(1),h.max(0).round(1),'area',int(shape.area))
 save(M/'middle-parts.json',d)
if __name__=='__main__':measure()
