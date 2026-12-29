"""Restore the actual postern and its protected treads independently of the lower curtain wall.
Screen reinstatement in both directions with three-dimensional original assemblies."""
from hold12 import *
from src.rear.geometry import curtain as post
from src.rear.mass import xy as loc
def sector(k):
 name=describe(k) if "_" in k else k
 for prefix in ['RockToe','East','CurtainLow','CurtainTurn','CurtainWalk','CurtainBack','Curtain','MiddleWatch','WestShelf','WestTerrace','WestButt','West','Verge','UpperReturn','Bend','Rake','Stop','Break','Scroll','Inner','Rib','Niche','ShelfFin','Spur','Outshot','Oriel','Head','Flank','UpperWatch','Watch']:
  if name.startswith(prefix):return 'Flight' if prefix in ('RockToe','East')else prefix
 return name
@lru_cache(None)
def spans(grey,n):
 dec,thr,stair,north=constraints()
 ri=[]
 for k,(v,f)in wardset3.tagged(grey)[n].items():
  xy=MultiPoint(v[:,:2]).convex_hull
  ri.append((k,len(v),xy.distance(thr),v.min(0),v.max(0)))
 return ri
def change12(k,v,w,sel,grey,controls):
 i=len(v)-sum(q[1]for q in spans(grey,k));a=w.copy()
 use=sel.copy() if sel is not None else np.ones(len(v),bool)
 for name,t,dist,lo,hi in spans(grey,k):
  j=i+t;g=sector(name)
  factor=controls.get(g,controls.get('*',0.))
  if hi[2]>69.84 and dist<.364:factor=0.
  if factor:
   if not use[i]and not controls.get('gone'):i=j;continue
   if factor>=.9999:use[i:j]=True
   a[i:j]=w[i:j]+factor*(v[i:j]-w[i:j])
  i=j
 return a,use if not np.all(use)else None,k
def changed12(fn,controls):
 def motion(k,v,grey,m):
  w,sel,n=fn(k,v,grey,m)
  if w is None:return w,sel,n
  if k in WKEY:return change12(k,v,w,sel,grey,controls)
  z=0
  if part(k)in PKEY:z=controls.get('keep',0.)
  if part(k)in HKEY:z=controls.get('old',0.)
  if z:w=w.copy();w[:,2]=w[:,2]+z*(v[:,2]-w[:,2])
  return w,sel,n
 return motion
@lru_cache(None)
def parts12():
 return changed()
def geom12(controls):
 return updated(extracted(),'arcade',False,changed12(parts12(),controls))
def posts12(g,displacement,debug=True):
 q=np.array([[*loc(x,y),z-displacement]for x,y,z in post.FLIGHT])
 L=q[:,:2]
 v=np.gradient(L,axis=0);t=v[:,::-1]*[1,-1]/np.linalg.norm(v,axis=1)[:,None]
 pts=np.vstack([q+np.c_[t*s,np.zeros(len(q))]for s in [-1.35,0.,1.35]])
 f=g['f'];tri=g['v'][f]
 z0=q[:,2].min();z1=q[:,2].max()
 use=(tri[:,:,2].min(1)<z1+2.6)&(tri[:,:,2].max(1)>z0-2.)
 z,n,d=Field({**g,'f':f[use],'ids':g['ids'][use]})(pts,True)
 m=abs(z-pts[:,2])>.01
 if debug:print('postern',m.sum(),Counter(n[m].tolist()),pts[m][:2].round(3))
 return m.sum()
@lru_cache(None)
def ref12(n,w):
 return counts(detail('J')if n=='winter'else detail('Gate11'),n,w)
@lru_cache(None)
def rest12(n,w):
 m,w,h=cam5(n,w);g=base12()
 f,d=raster_faces(g,m,w,h)
 k=np.r_[g['ids'],-1][f]
 return np.r_[g['names'],np.array(['Sky'])],k,d
def view12(g,n,w):
 base,ix,z=rest12(n,w)
 m,w,h=cam5(n,w)
 f,d=raster_faces(g,m,w,h)
 idx=np.r_[g['ids'],-1][f]
 return np.concatenate([base,g['names']]),np.where((f!=-1)&((ix<0)|(d>z)),idx+len(base),np.where(ix<0,len(base)-1,ix))
def lamps12(g):
 ret=[]
 for n in ['wide','close']:
  p=TEST[n];pts=pixel(n,p,lane.lights10()[2:7+int(n=='close')])
  box=np.r_[pts.min(0)-3.,pts.max(0)+3.].astype(int)
  z=(lane.lights10()[2:7+int(n=='close')]-p[:3])@axes(p)[2]
  ids,d=crop3(n,p,box,box[2]-box[0],g);x,y=(pts-box[:2]).astype(int).T
  dist=1./np.maximum(1.e-12,d[y,x])
  ret.extend((z-dist).tolist())
 return np.array(ret)
def area12(g,n,w=929):
 base,i=ref12(n,w);t,j=view12(g,n,w)
 holds={}
 if n=='winter':keys=['P3_RetainingWalls','P3_HighBlock','P3_TerraceSteps','P5_LowerSteps']
 else:keys=['R3_Range_','R3_Small_','P3_HighRange','R3_Rotunda_','R3_Mid_','R3_S04_','R3_LampGallery_']
 for k in keys:
  a=(base==k if k[-1]!='_'else np.char.startswith(base,k))[i];b=(t==k if k[-1]!='_'else np.char.startswith(t,k))[j]
  holds[k]=[int(a.sum()),int((a&b).sum()),int(b.sum())]
 return holds
def summary12(g,ctrl,label,verbose=True):
 areas={k:area12(g,k,1683 if k=='winter'else 800)for k in ['winter','wide','up']}
 def perc(n):return [round(100*y/max(1,x)) for x,y,z in areas[n].values()]
 w=areas['winter'];row=[w['P3_RetainingWalls'][1],w['P3_HighBlock'][1],w['P3_TerraceSteps'][1],w['P5_LowerSteps'][1],int((lamps12(g)>0).sum()),*perc('wide'),*perc('up')]
 if verbose:print(label,' '.join(str(x) for x in row),flush=True)
 return dict(areas=areas,controls=ctrl,values=row)
def study13(k,ctrl,views=True):
 g=geom12(ctrl);t=combine(base12(),g)
 disp=16.*(1.-ctrl.get('Flight',0.))
 info=summary12(g,ctrl,k)
 if views:
  posts12(t,disp)
  routes(t)
  for n in ['wide','up','winter']:
   diag(t,k,n,TEST[n],w=946)
 return info
if __name__=='__main__':
 res={}
 for k,c in [('I2',{}),('I3',dict(Flight=1.)),('I4',dict(Flight=1.,CurtainLow=1,CurtainBack=1,CurtainTurn=.35,keep=.89)),('I5',dict(Flight=1.,CurtainLow=1,CurtainBack=1,CurtainTurn=1,**{'*':.52}))]:
  res[k]=study13(k,c,k!='I2')
 dump(study12/'I2-5.json',res)
 keys=sorted(set(sector(k) for k in wardset3.tagged(False)['P3_RetainingWalls']))
 print('sectors',keys)
 for nam in keys+['old','keep']:
  ctrl=dict(gone=1);ctrl[nam]=1.
  res[nam]=summary12(geom12(ctrl),ctrl,nam)
 dump(study12/'sectors.json',res)
