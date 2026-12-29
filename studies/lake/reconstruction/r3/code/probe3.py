from datum3 import *
import subprocess,ctypes
from functools import lru_cache
@lru_cache(maxsize=1)
def native_cast():
 src=D/'probe3.cpp';lib=D/'probe3.dylib'
 if not lib.exists() or src.stat().st_mtime>lib.stat().st_mtime:
  subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib',str(src),'-o',str(lib)],check=True)
 api=ctypes.CDLL(str(lib)).cast3
 P=ctypes.c_void_p;Z=ctypes.c_int
 api.argtypes=[Z,P,P,Z,P,P,P,P];api.restype=None
 return api
class Field:
 def __init__(self,g,fn=None):
  self.g=select(g,fn) if fn else g
  self.f=cv(self.g['f']);self.v=fl(self.g['v']);self.ids=np.r_[self.g['ids'],-1]
  self.names=np.r_[self.g['names'],np.array(['_'])]
 def __call__(self,xy,detail=False):
  q=fl(np.asarray(xy)[...,:2].reshape(-1,2))
  assert np.isfinite(q).all()
  n=len(q);z=np.empty(n);idx=np.empty(n,dtype=np.int32);s=np.empty(n)
  native_cast()(len(self.f),self.f.ctypes.data,self.v.ctypes.data,n,q.ctypes.data,z.ctypes.data,idx.ctypes.data,s.ctypes.data)
  if detail:return z,self.names[self.ids[idx]],s
  return z
def bed(n):return ground(n) or n in ('STR_CampusPlateauSlabs','TER_RearCrossingBank','TER_RearApproachBench')
def test():
 g0=detail();g=model3('arcade');a,b=Field(g0,bed),Field(g,bed)
 roots=np.load(M/'J-L2e.npz')['roots']
 dz=roots[:,2]-a(roots);delta=b(roots)-a(roots);changed=abs(delta)>.01
 print('L2e',np.percentile(dz,[0,1,5,25,50,90,99,100]),np.percentile(dz[changed],[0,5,35,65,95,100]),changed.sum(),delta.min())
 xy=ringpoints(64,1.)
 fs=[]
 for k in g['names']:
  if k.endswith(('_Foot','_SpringPier','_Buttress','_Base','_Pier')) and k.startswith(('R3_','West_')) or k in ('P3_HighLantern','P3_HighRange','R3_WestLantern','P4_MiddleSpire','STR_CampusPlateauSlabs'):
   x=g['v'][indices(g,k)];x=x[x[:,2]<x[:,2].min()+1e-3];fs.append((k,x))
 q=np.vstack([v for k,v in fs]);z,n,s=b(q,True);i=0
 for k,v in fs:
  a0=i;i+=len(v);h=z[a0:i]-v[:,2]
  if h.min()<.15:print(k,len(v),round(h.min(),2),list(set(n[a0:i].tolist())))
if __name__=='__main__':test()
