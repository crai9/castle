"""Recover whole four-generation fans from the original generator and couple them to the new surface."""
from land16 import *
from green3 import originalplants
from scipy.spatial import cKDTree
def sprays16(v):
 # Each primary starts at the same stem. Each has 3 further side shoots.
 a=v.reshape(-1,4,3)
 j=0;spans=[]
 while j<len(a):
  n=np.flatnonzero(np.linalg.norm(a[j:j+30,0]-a[j,0],axis=1)>.0001)[0]
  assert 17<=n<=25
  spans.append((j*4,j*4+16*n))
  j+=n*4
 assert j==len(a)
 return np.array(spans)
def stoneBed16(k):
 return bed(k) or k.startswith(('STUDY_Ascent_FracturedCrag','STUDY_Ascent_Scree'))
def fronds16(t,v,tag=None):
 from grove16 import verge16
 key='STUDY_Foliage_Leaves_Scree_00'
 v0=originalplants()[key];sp=sprays16(v0)
 roots=v0[sp[:,0]];local=local16(roots)
 use=np.flatnonzero((abs(local[:,0]+2.2)<17.)&(abs(local[:,1])<14.5))
 center=roots[use].copy()
 pos=center.copy()
 candidates=np.random.default_rng(501271).uniform([-12.148,-11.528],[7.94,10.503],(5218,2))
 q=p16+candidates@B16
 h,m,s=Field(t,stoneBed16)(q,True)
 p=np.c_[q,h-.071]
 ok=(h>22.)&(h<57.)&(s<1.69)&(verge16(p,np.ones(len(p))*.974)>.0)
 ok&=(candidates[:,1]>-.1)|(candidates[:,0]<-5.46)|(candidates[:,0]>1.674)|(h<38.79)
 p=p[ok];s=s[ok]
 ii=np.flatnonzero(verge16(pos,np.ones(len(pos))*.897)<0)
 keep=np.ones(len(pos),bool);keep[ii]=False
 for i in ii:
  dist=cKDTree(pos[keep,:2]).query(p[:,:2])[0]
  u=np.sqrt(np.sum((p[:,:2]-center[i,:2])**2,axis=1))+.46*abs(p[:,2]-center[i,2])+1.17*s-2.33*dist.clip(max=1.68)
  good=dist>.832
  assert good.any()
  pos[i]=p[np.argmin(np.where(good,u,1.e8))];keep[i]=True
 z,m,s=Field(t,stoneBed16)(pos,True)
 pos[:,2]=z-.071
 for j,i in enumerate(use):
  a,b=sp[i];v[key][a:b]=v0[a:b]-center[j]+pos[j]
 if tag:
  table(M/(tag+'-fronds.csv'),'index,vertex_begin,vertex_end,rx,ry,rz,x,y,z,bed',([i,*sp[i],*center[j],*pos[j],m[j]]for j,i in enumerate(use)))
 print('whole shrubs',len(use),'lateral',len(ii),'ground',np.round([np.min(z),np.max(z)],2))
 return v
