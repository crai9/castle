"""Test if one rectilinear lens per lake view can reconcile towers and the landing together."""
from quay8 import *
from scipy.optimize import least_squares
import solve3 as sl
import core4 as core
def bundle8(n,new='Lantern7',stiff=1.,unit=False,show=True,w=1.):
 q=read(V/'fit/anchors.json')[n][new];ks=list(q)
 xp=np.array([q[k]['xyz']for k in q]);uvs=np.array([q[k]['target']for k in q])
 if unit:xp[ks.index('Watch'),2]=100.
 sig=np.array([[30,36]if k.startswith('S0')else[69,74] if k not in ['Bell tip','Dial','Watch']else[84,94]for k in ks]);q0=TEST[n]
 lamps=np.array([[-125.8,315.44,1.64],[-113.13,294.98,1.64]])
 islow=n=='low'
 cloud=np.array([[-132.,42.,-.18],[-112.,-61.,-.18],[-87.,-125.,-.18]])
 def fn(a,show=False):
  f=q0+a;dif=pixel(n,f,xp)-uvs
  light=pixel(n,f,lamps)-lamp[n][[0,-1]]
  slopes=np.array([(sl.opaxis(n,f,[x,y])-s)/max(.018,dev*.79)for x,y,s,dev,count in core.sloperec[n]])
  prior=a/np.array([23.,45.,.43 if islow else 6.,3.,5.,.61,3.,275.,275.])*stiff
  z=pixel(n,f,cloud)[:,1]
  if show:
   print(n,np.round(f,2),'lamps',light.round(0).astype(int).ravel(),'water',z.round(),'rms',np.mean((dif**2).sum(1))**.5)
   print(' '.join(k+':'+str(round(dx))+','+str(round(dy))for k,(dx,dy)in zip(ks,dif)))
  return np.r_[(dif/sig).ravel(),(light/[41.,23.]).ravel()*w,slopes,prior]
 res=least_squares(fn,np.zeros(9),max_nfev=140,loss='soft_l1',f_scale=2.15)
 if show:fn(res.x,True)
 return q0+res.x
if __name__=='__main__':
 for stiff in [1.,.34]:
  for n in ['low','high']:bundle8(n,unit=True,stiff=stiff)
