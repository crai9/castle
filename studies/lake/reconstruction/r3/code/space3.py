"""Joint coordinates for every image. Target and roll are exact Blender conventions."""
import numpy as np, json,csv,sys,math
from pathlib import Path
from functools import lru_cache
D=Path(__file__).resolve().parent;R=D.parent;repo=R.parents[2];I=R/'inputs';M=R/'measure';A=R/'calibration';V=R/'review'
def read(f):return json.loads(f.read_text())
def dump(f,a):
 f.parent.mkdir(exist_ok=True,parents=True)
 f.write_text(json.dumps(a,indent=1,allow_nan=False,default=lambda o:o.tolist() if hasattr(o,'tolist') else str(o))+'\n')
def table(f,t,r):
 with f.open('w') as stream:
  w=csv.writer(stream);w.writerow(t.split(','));w.writerows(r)
L=read(I/'r1/structure/landmarks.json')
views={'wide':'night-towers-wide','close':'night-towers-close','up':'towers-low-angle','ivy':'ivy-turret','autumn':'lake-autumn','low':'lake','high':'lake-higher','winter':'rear-winter','reverse':'rear-winter','above':'above','below':'below'}
files={n:I/(f+'.png') for n,f in views.items()}
raw=read(I/'references.json')['images']
size={k:np.array(raw[v.name]['size_px']) for k,v in files.items()}
old={'low':'lake26','high':'higher30'}
poses={}
for k,p in read(I/'calibration/measure/angles.json').items():poses[k]=np.array(p)
for k in ['low','high','above','below','winter','reverse']:
 p=L['poses'][old.get(k,k)]
 poses[k]=np.r_[p[:5],0,p[5]]
def axes(p):
 a,t,r=np.deg2rad(p[3:6]);ca,sa,ct,st,cr,sr=np.cos(a),np.sin(a),np.cos(t),np.sin(t),np.cos(r),np.sin(r)
 d=np.array([sa*st,ca*st,-ct]);ri=np.array([ca,-sa,0.]);f=np.array([sa*ct,ca*ct,st])
 return np.stack([ri*cr-d*sr,d*cr+ri*sr,f])
def centre(n,p):return size[n]*.5+(p[7:9] if len(p)>7 else 0)
def focal(n,p):return p[6]*size[n][0]/36.
def pixel(n,p,pts):
 xyz=(np.asarray(pts)-p[:3])@axes(p).T
 return centre(n,p)+xyz[...,:2]*focal(n,p)/xyz[...,2,None]
def uv(n,pts):return pixel(n,poses[n],pts)
def rays(n,p,xy,norm=True):
 u=(np.asarray(xy)-centre(n,p))/focal(n,p)
 d=np.concatenate([u,np.ones((*u.shape[:-1],1))],axis=-1)@axes(p)
 return d/np.linalg.norm(d,axis=-1,keepdims=True) if norm else d
def matrix(n,p=None):
 p=poses[n] if p is None else np.asarray(p);w,h=size[n]
 a,b,c=axes(p)
 sx,sy=(centre(n,p)*2/size[n]-1)
 q=p[6]/18
 raw=np.array([a*q+c*sx,-b*q*w/h-c*sy,c,c])
 return np.c_[raw,-raw@p[:3]]
def frustum(n,p=None,rect=None,width=None):
 w,h=size[n]
 mat=matrix(n,p)
 x,y,u,v=rect if rect is not None else (0,0,w,h)
 mat[0]=(w*mat[0]+(w-u-x)*mat[3])/(u-x)
 mat[1]=(h*mat[1]+(v+y-h)*mat[3])/(v-y)
 return mat,int(width or u-x),int(round((v-y)*(width or u-x)/(u-x)))
def tri(a,pa,b,pb,u,v):
 # Closest points on two rays, avoiding ill-conditioned camera plane inverses.
 r=rays(a,pa,u);s=rays(b,pb,v);c=(r*s).sum(-1);h=pb[:3]-pa[:3]
 x=(r@h-c*(s@h))/(1-c*c);y=(c*(r@h)-s@h)/(1-c*c)
 A=pa[:3]+r*x[...,None];B=pb[:3]+s*y[...,None]
 return (A+B)/2,np.linalg.norm(A-B,axis=-1),x,y
def bundle(names,cam,uvs):
 rs=[rays(n,cam[n],u)[...,None] for n,u in zip(names,uvs)]
 h=np.array([np.eye(3)-r*r.swapaxes(-1,-2) for r in rs])
 xy=np.sum([m@cam[n][:3] for n,m in zip(names,h)],axis=0)
 return np.linalg.solve(np.sum(h,0),xy[...,None])[...,0]
def detail(k='J',grey=False):
 return dict(np.load(R/k/('layout.npz' if grey else 'after/geometry.npz')))
def select(t,fn):
 j=np.flatnonzero([fn(str(s)) for s in t['names']])
 starts=np.searchsorted(t['ids'],j);ends=np.searchsorted(t['ids'],j+1)
 if len(j)==0:return {'names':t['names'][[]],'ids':t['ids'][[]],'v':t['v'][[]],'f':t['f'][[]]}
 f=np.concatenate([t['f'][a:b] for a,b in zip(starts,ends)])
 use=np.zeros(len(t['v']),bool);use[f]=True
 return dict(names=t['names'][j],v=t['v'][use],f=(np.cumsum(use,dtype=np.int32)-1)[f],ids=np.repeat(np.arange(len(j),dtype=np.int32),ends-starts))
def combine(*gs):
 ranges=np.cumsum([0]+[len(a['v']) for a in gs])
 ns=np.cumsum([0]+[len(a['names']) for a in gs])
 return dict(names=np.concatenate([g['names'] for g in gs]),v=np.vstack([g['v'] for g in gs]),f=np.vstack([g['f']+int(i)for g,i in zip(gs,ranges)]),ids=np.concatenate([g['ids']+int(i)for g,i in zip(gs,ns)]))
def indices(t,n):
 j=np.flatnonzero(t['names']==n)[0]
 i0,i1=np.searchsorted(t['ids'],[j,j+1])
 return np.unique(t['f'][i0:i1])
def ground(n):return n.startswith(('TER_','P3_Rock','P4_ApproachRock','P5_Rock','Rear mountain'))
def crop3(n,p,box,w,geom):
 from src.greybox.plate_visibility import raster_faces
 f,d=raster_faces(geom,*frustum(n,p,box,w))
 return np.r_[geom['ids'],-1][f],d
if __name__=='__main__':
 for k in poses:
  test=matrix(k)[[0,1,3]]
  mat=read(R/'J/after/solid-cameras.json').get(old.get(k,k))
  if mat:
   m=np.array(mat)[[0,1,3]]
   print(k,'max axis difference',round(abs(test[:,:3]-m[:,:3]).max(),7))
  assert np.allclose(rays(k,poses[k],size[k]/2),axes(poses[k])[2])
 print('sizes',size)
