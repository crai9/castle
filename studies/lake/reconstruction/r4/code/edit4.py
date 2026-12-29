"""One edit list for host inspections, hashed private meshes, and the Blender candidate."""
from site4 import *
from keys4 import code
def transform(g,ops,grey=False):
 names=[];verts=[];faces=[];count=[];idx=0
 for j,nam in enumerate(g['names']):
  k=str(nam)
  a,b=np.searchsorted(g['ids'],[j,j+1]);f=g['f'][a:b]
  if not len(f):continue
  base=int(f.min());stop=int(f.max())+1;v=g['v'][base:stop]
  w,m0,n=v,None,k
  for fn in ops:
   if n is None:break
   w,m,n=fn(n,w,grey)
   if m is not None:m0=m if m0 is None else (m0&m)
  if n is None:continue
  f=f-base
  if m0 is not None:
   ok=m0[f]
   assert np.all(ok.all(1)==ok.any(1)),k
   f=(np.cumsum(m0,dtype=np.int32)-1)[f[ok.all(1)]];w=w[m0]
  assert len(f),k
  names.append(n);verts.append(w);faces.append(f+idx);idx+=len(w);count.append(len(f))
 return dict(names=np.array(names),v=np.vstack(verts).astype(np.float32),f=np.vstack(faces).astype(np.int32),ids=np.repeat(np.arange(len(names),dtype=np.int32),count))
def merge(base,*pieces):
 rows=[c.model() if hasattr(c,'model') else c for c in pieces if c]
 g=combine(base,*rows)
 g['v']=g['v'].astype(np.float32);g['f']=g['f'].astype(np.int32);g['ids']=g['ids'].astype(np.int32)
 assert len(set(g['names']))==len(g['names']),[k for k,n in Counter(g['names']).items() if n>1]
 assert np.isfinite(g['v']).all()
 return g
def comparable(g,grey=False):
 x=transform(g,[],grey)
 for k in ('names','v','f','ids'):
  assert np.array_equal(x[k],g[k]),(k,x[k].shape,g[k].shape)
if __name__=='__main__':
 for grey in (True,False):comparable(geometry('Q',grey))
