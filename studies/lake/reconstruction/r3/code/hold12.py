"""Compare retaining-wall reinstatement, grouped by original construction and actual stair contacts."""
from fitnorth12 import *
from shapely.geometry import Point,LineString,MultiPoint
from shapely.ops import unary_union
from functools import lru_cache
import re
WKEY=['P3_RetainingWalls','STR_RearHighRetaining','STR_RearTerraces']
PKEY=['P3_HighBlock','STR_RearHighKeep','P3_GardenArcadeRear','STR_RearHighGardenReturn']
HKEY=['P3_HighFarPeak','P3_HighFarPeakCap','STR_RearHighFarPeak','P4_Step','P4_StepRoof','STR_RearMiddleStep']
def describe(s):
 return re.sub(r'\d.*','',s.split('_')[1])
def zones():
 q=defaultdict(list)
 for k,(a,f) in wardset3.tagged(False)['P3_RetainingWalls'].items():
  q[describe(k)].append(a)
 for nm in q:
  v=np.vstack(q[nm]);print(nm,len(q[nm]),np.rint(np.r_[v.min(0),v.max(0)]).astype(int).tolist())
@lru_cache(None)
def constraints():
 deck=LineString([lane.at(-3.803),lane.at(11.89)]).buffer(2.16).union(LineString([lane.at(0),lane.at(0,-8.31)]).buffer(2.06))
 threshold=LineString([lane.at(-3.803),lane.at(11.89)]).buffer(1.124).union(LineString([lane.at(0),lane.at(0,-8.31)]).buffer(1.147))
 stairs=LineString(np.asarray([(q[0],q[1]) for q in list(lane.paths().values())[0]]))
 towers={nm:Point(v[:2]).buffer(.5*v[4]) for nm,v in Q.items()}
 return deck,threshold,stairs,towers
def holding(k,v,w,sel,grey,controls):
 tag=wardset3.tagged(grey)[k]
 i=len(v)-sum(len(a)for a,f in tag.values())
 a=w.copy();keep=sel.copy() if sel is not None else np.ones(len(v),bool)
 dec,thr,stair,north=constraints()
 for name,(u,f)in tag.items():
  j=i+len(u);g=describe(name)
  assert np.max(abs(v[i:j]-u))<.001
  if name in wardset3.hold_paths():i=j;continue
  include=True
  poly=MultiPoint(u[:,:2]).convex_hull
  top=u[:,2].max();cen=u.mean(0)
  factor=controls.get(g,controls.get('*',1.))
  if g in ('Oriel','Outshot','Flank','Head','UpperWatch','WatchSlit','WatchSill','WatchJamb','WatchLintel')and not controls.get('gone'):
   include=False
  if top>69.881 and poly.intersects(dec):
   factor=0.
   include=False
  if include and factor>0:
   keep[i:j]=True
   a[i:j,:]=w[i:j,:]+factor*(v[i:j,:]-w[i:j,:])
  i=j
 return a,keep if not keep.all()else None,k
@lru_cache(None)
def changed():
 move,form=scheme()
 return move
def compare(current,other,name,verbose=True):
 r={};nlks=['R3_Range_','R3_Chimes_','R3_Mid_','R3_Observatory_','R3_Rotunda_','R3_Small_','R3_LampGallery_Lamp','R3_LampGallery_Arch','R3_S04_','P3_HighRange']
 for n in ['winter','wide','up','ivy','low','high']:
  width=1683 if n=='winter'else 1024
  def buf(g):
   if n=='ivy':
    j,d=crop3('ivy',eye,None,width,g);return np.r_[g['names'],np.array(['Sky'])],j
   return counts(g,n,width)
  a,t=buf(current)
  z,j=buf(other);oc=(t==-1)&(j!=-1);bg=(t!=-1)&(j==-1)
  relevant=list(nlks)
  if n=='winter':relevant=['P3_RetainingWalls','P5_LowerSteps','P3_TerraceSteps','P3_HighBlock','P4_Step']
  rec={}
  for k in relevant:
   x=np.char.startswith(a,k)[t]
   y=np.char.startswith(z,k)[j]
   rec[k]=[x.sum(),(x&y).sum(),y.sum()]
  r[n]=dict(sky_invasion=oc.sum(),sky_open=bg.sum(),areas=rec)
  if verbose:
   print(n,oc.sum(),bg.sum(),' '.join(k.split('_')[1]+'=%i/%i'%(x[1],x[0]) for k,x in rec.items() if (x[1]!=x[0]and x[0]>20)))
 return r
@lru_cache(None)
def base12():
 g=detail('Gate11')
 return select(g,lambda n:part(n) not in WKEY+PKEY+HKEY)
@lru_cache(None)
def extracted():
 return select(detail('J'),lambda n:part(n)in WKEY+PKEY+HKEY)
def overlay(g,controls):
 move=changed()
 def fn(k,v,grey,m):
  w,sel,n=move(k,v,grey,m)
  if w is None:return w,sel,n
  if k in WKEY:return holding(k,v,w,sel,grey,controls)
  if part(k)in PKEY:w[:,2]+=controls.get('keep',0.)*(v[:,2]-w[:,2])
  if part(k)in HKEY:w[:,2]+=controls.get('old',0.)*(v[:,2]-w[:,2])
  return w,sel,n
 return combine(g,updated(extracted(),'arcade',False,fn))
def test12(control,key,q=None):
 if q is None:q=detail('Gate11')
 t=overlay(base12(),control)
 vis=compare(q,t,key)
 u=treads(t,False)
 routes(t)
 for n in ['wide','winter','up']:diag(t,key,n,TEST[n],w=910)
 dump(study12/(key+'-vis.json'),dict(old=vis,steps=u))
 return t
if __name__=='__main__':
 zones()
 for c,k in [({'gone':1,'keep':1.},'I0'),({'keep':.66,'old':.45},'I1')]:
  test12(c,k)
