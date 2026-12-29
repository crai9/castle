"""Refine only the big under-sampled cells. Bisect common edges once and propagate to neighbouring triangles."""
from space3 import *
VAL='TER_DistantValley'
def refine(v,f):
 orig=np.arange(len(f),dtype=np.int32)
 bounds=((-119,-8,147,397),(-150,-8,-410,-176))
 def marked(v):
  x,y,z=v.T
  return ((x>-105)&(x<-4)&(y>148)&(y<383)&(z>-9))|((x>-176)&(x<21)&(y>-383)&(y<-94)&(z>-15))
 sel=marked(v)[f].any(axis=1)
 # Initial active one-ring, avoiding any nonlocal change to the mountain ranges.
 m=np.zeros(len(v),bool);m[f[sel]]=True
 use=m[f].any(axis=1);f0=f[~use];o0=orig[~use];orig=orig[use];f=f[use]
 for _ in range(5):
  edges=np.stack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1)
  edges=np.sort(edges,axis=2).reshape(-1,2)
  A=v[edges[:,0]];B=v[edges[:,1]];c=(A+B)*.5
  span=np.max(np.abs(A[:,:2]-B[:,:2]),axis=1)
  take=marked(c)&(span>np.where(c[:,1]>0,1.80,2.67))
  if not take.any():break
  upd,idx=np.unique(edges[take],axis=0,return_inverse=True)
  ids=np.full(len(edges),-1,np.int32);ids[take]=len(v)+idx
  v=np.vstack([v,v[upd].mean(1)])
  E=ids.reshape(-1,3);cnt=(E>=0).sum(1)
  out=[f[cnt==0]];refs=[orig[cnt==0]]
  for i in range(3):
   for j in (1,2):
    mask=((cnt==j)&(E[:,i]>=0)&(E[:,(i-1)%3]<0))
    if not mask.any():continue
    a,b,c=np.roll(f[mask],-i,axis=1).T
    m,n,q=np.roll(E[mask],-i,axis=1).T
    gen=[(a,m,c),(m,b,c)] if j==1 else [(a,m,c),(m,b,n),(m,n,c)]
    for t in gen:out.append(np.column_stack(t));refs.append(orig[mask])
  full=cnt==3
  a,b,c=f[full].T;m,n,q=E[full].T
  for tri in [(a,m,q),(m,b,n),(n,c,q),(m,n,q)]:
   out.append(np.column_stack(tri));refs.append(orig[full])
  f=np.vstack(out);orig=np.concatenate(refs)
 return v,np.vstack([f0,f]),np.concatenate([o0,orig])
def create(grey):
 name='layout' if grey else 'candidate'
 raw=np.load(M/f'J-{name}-raw.npz');m=np.load(M/f'J-{name}-extra.npz')
 v,f,source=refine(raw[VAL],raw[VAL+'_f'])
 # All edges touched by refinement come in pairs with both opposing windings.
 print(name,len(v),len(f),len(source))
 edge=np.column_stack((f.ravel(),f[:,[1,2,0]].ravel()))
 e=np.sort(edge,axis=1)
 keys=e[:,0].astype(np.int64)*len(v)+e[:,1]
 orig=np.argsort(keys).reshape(-1,2);a,b=edge[orig].transpose(1,0,2)
 assert np.array_equal(a,b[:,::-1]),np.count_nonzero(a!=b[:,::-1])
 np.savez(M/f'valley-{name}.npz',v=v,f=f,mi=m['valley_mi'][source],smooth=m['smooth'][source])
@lru_cache(None)
def finer(grey):
 fname=M/('valley-'+('layout' if grey else 'candidate')+'.npz')
 if not fname.exists():create(grey)
 return dict(np.load(fname))
def context(grey):
 g=detail('J',grey);q=finer(grey)
 return combine(select(g,lambda k:k!=VAL),dict(v=q['v'],f=q['f'],names=np.array([VAL]),ids=np.zeros(len(q['f']),np.int32)))
if __name__=='__main__':
 for grey in [False,True]:create(grey)
