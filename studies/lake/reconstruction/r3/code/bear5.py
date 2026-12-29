from metrics4 import *
from scipy.spatial import cKDTree
def profiles():
 r=read(R/'J/after/checks.json')['rear']['bridge_sections']
 return {k:np.array(v['stations'])[:,:3]for k,v in r.items()}
def walk5():
 g=detail('Lantern')
 for k,path in profiles().items():
  if k=='skybridge':continue
  n=np.gradient(path[:,:2],axis=0)[:,::-1]*[-1,1];n=n/np.linalg.norm(n,axis=1)[:,None]
  pts=np.vstack([path+np.c_[n*a,n[:,0]*0]for a in np.linspace(-1.5,1.5,15)])
  t=select(g,lambda k:k.startswith(('R3_','TER_R3_')))
  t['v'][:,2]*=-1;h,q,s=Field(t)(pts,True)
  d=-h-pts[:,2]
  print(k,path[0],path[-1],Counter(q[d<3.25]).most_common(6))
  for key in np.unique(q[d<3.25]):
   mask=(d<3.25)&(q==key);print(key,d[mask].min(),d[mask].max(),pts[mask].min(0).round(2),pts[mask].max(0).round(2))
if __name__=='__main__':walk5()
