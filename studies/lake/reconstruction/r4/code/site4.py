"""Work only from the frozen J and corrected Q geometry. Poses use the original pixel grids."""
import numpy as np
from sources import *
from space3 import axes,indices,select,combine
from src.greybox.plate_visibility import raster_faces
from collections import defaultdict,Counter
I=N/'inputs';M=N/'measure';V=N/'views'
cams=read(I/'poses.json')
for camfile in ['closer.json','study-cameras.json']:
 if (M/camfile).is_file():cams.update(read(M/camfile))
def geometry(v='Q',grey=False):
 p=(I if v in ('Q','J') else N)/v/('grey.npz' if grey else 'detail.npz')
 g=dict(np.load(p))
 if v=='Q':
  key='R3_EastGable_Stooping'
  ix=indices(g,key)
  assert len(ix)==64 and abs(g['v'][ix,1].min()-(153.23-8*.321))<.0001
  g['v'][ix,1]=153.23+(g['v'][ix,1]-153.23)*.266/.321
 assert np.all(np.diff(g['ids'])>=0)
 return g
def dims(n):
 return np.array(cams[n]['size'])
def pose(n):
 return np.array(cams[n]['pose'],float)
def mata(n,po=None):
 w,h=dims(n);p=pose(n) if po is None else np.asarray(po)
 a,b,c=axes(p);sx,sy=(np.r_[p[7:],0,0][:2]*2/[w,h]);q=p[6]/18
 raw=np.array([a*q+c*sx,-b*q*w/h-c*sy,c,c])
 return np.c_[raw,-raw@p[:3]]
def uv(n,pt,po=None,z=False):
 p=pose(n) if po is None else np.asarray(po)
 xyz=(np.asarray(pt)-p[:3])@axes(p).T
 xy=dims(n)*.5+np.r_[p[7:],0.,0.][:2]+xyz[...,:2]*(p[6]*dims(n)[0]/36)/xyz[...,2,None]
 return (xy,xyz[...,2]) if z else xy
def rays(n,xy,po=None,norm=True):
 p=pose(n) if po is None else np.asarray(po)
 u=(np.asarray(xy)-dims(n)*.5-np.r_[p[7:],0,0][:2])/(p[6]*dims(n)[0]/36)
 d=np.concatenate([u,np.ones((*u.shape[:-1],1))],axis=-1)@axes(p)
 return d/np.linalg.norm(d,axis=-1,keepdims=True) if norm else d
def frame(n,width=None,box=None,po=None):
 m=mata(n,po);w,h=dims(n)
 if box is not None:
  l,t,r,b=box
  m[0]=(w*m[0]+(w-r-l)*m[3])/(r-l)
  m[1]=(h*m[1]+(b+t-h)*m[3])/(b-t)
  w,h=r-l,b-t
 return m,round(width or w),round(h*(width or w)/w)
def cast(g,n,width=None,box=None,po=None):
 f,d=raster_faces(g,*frame(n,width,box,po))
 return np.r_[g['ids'],-1][f],1./np.maximum(d,1.e-9)
def subset(g,prefix):return select(g,lambda s:s.startswith(prefix))
def bounds(g):
 j=np.arange(len(g['names']))
 a,b=np.searchsorted(g['ids'],j),np.searchsorted(g['ids'],j+1)
 for i,nam in enumerate(g['names']):
  v=g['v'][g['f'][a[i]:b[i]].reshape(-1)]
  if len(v):yield str(nam),v.min(0),v.max(0)
def brief(s):return s.split('_',2)[0]+'_'+s.split('_',2)[1] if s.startswith(('R3_','West_')) else s
def extent(g,fn=brief):
 d=defaultdict(list)
 for name,l,h in bounds(g):d[fn(name)].extend([l,h])
 return {k:np.array([np.min(v,0),np.max(v,0)]) for k,v in d.items()}
def check():
 for n in cams:
  xy,pt=map(np.array,zip(*cams[n]['checks']))
  assert np.max(abs(uv(n,pt)-xy))<.012,(n,np.max(abs(uv(n,pt)-xy)))
 for k in ['Q','J']:
  g=geometry(k)
  a=extent(g)
  save(M/f'{k}-bounds.json',a)
  save(M/f'{k}-detail.json',{s:[x.tolist(),y.tolist()]for s,x,y in bounds(g)})
  save(M/f'{k}-layout.json',{s:[x.tolist(),y.tolist()]for s,x,y in bounds(geometry(k,True))})
  print(k,len(g['names']),len(a))
  for n in ['autumn','wide','ivy','above','winter','below','high','low','up']:
   print(k,n,pose(n).round(2),dims(n))
   w=1856;ids,z=cast(g,n,w);names=np.r_[g['names'],np.array(['Sky'])]
   hits={}
   for name,ix in zip(g['names'],np.arange(len(g['names']))):
    hits[str(name)]=0
   h=np.bincount((ids+1).reshape(-1),minlength=len(g['names'])+1)
   hits={str(t):int(i)for t,i in zip(g['names'],h[1:]) if i}
   np.savez_compressed(M/f'{k}-{n}.npz',u=ids.astype('int16'),z=z.astype('float32'),names=names)
   grp=Counter()
   for t,i in hits.items():grp[brief(t)]+=i
   save(M/f'{k}-{n}.json',dict(groups=grp.most_common(),hits=hits))
   print('   ',' '.join(t for t,num in grp.most_common(9)))
if __name__=='__main__':check()
