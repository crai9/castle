"""Survey occluding contours in both lake cameras. The separate high ranges may occlude a second valley."""
from winter11 import *
from watergate9 import gate
from views10 import mountains
from water9 import selections
study12=A/'twelve';study12.mkdir(exist_ok=True)
def profile(t,n,p,full=True,w=2720):
 m,w,h=frustum(n,p,None,w)
 f,d=raster_faces(t,m,w,h)
 ids=np.r_[t['ids'],-1][f];names=np.r_[t['names'],np.array(['Sky'])]
 W,H=size[n];x=np.arange(w);water=(names=='L2_Water')[ids]
 def band(j):
  y=np.argmax(j,axis=0);y[~j.any(axis=0)]=h-1
  depth=1./np.maximum(d[y,x],1.e-8)
  xy=np.column_stack([(x+.5)*W/w,(y+.5)*H/h])
  labs=names[ids[y,x]]
  return dict(i=f[y,x],xy=xy,xyz=p[:3]+rays(n,p,xy,False)*depth[:,None],depth=depth,lab=labs)
 return band(water),band(ids>=0)
def audit(t,n,p,log=True):
 w,m=profile(t,n,p,w=2980);obs=selections(n)
 def comp(q,v,k):
  ix=q['xy'][:,0].searchsorted(v[0][:,0]);j=np.clip(ix,0,len(q['lab'])-1)
  y=q['xy'][j,1];delta=y-v[0][:,1];ids=q['lab'][j]
  if log:print(n,k,round(np.mean(abs(delta))),q['xy'].shape,' '.join('%d:%d%s@%d'%(x,r,s.split('_')[-1][:2],min(99999,d))for x,r,s,d in zip(v[0][:,0],delta,ids,q['depth'][j])))
  return dict(delta=delta,targets=v[0],xyz=q['xyz'][j],face=q['i'][j],lab=ids)
 return [comp(w,obs[0],'wet'),comp(m,obs[1],'hill')]
def ex0():
 t=dict(np.load(M/'h11-raw.npz'))
 p=combine(shoregeom(t),mountains())
 d={}
 for n in ['low','high']:
  d[n]={}
  for title,ct in [('lock',poses[n]),('fit',TEST[n]),('shore',gate[n+'water']),('H8',np.array(read(study/'H8-fit.json')['cameras'][n]))]:
   d[n][title]=audit(p,n,ct,True)
 dump(study12/'crest11.json',d)
if __name__=='__main__':ex0()
