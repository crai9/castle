"""Calibrate the oriel with physical sills, crowns, belt, lower bearings and background."""
from bundle10 import *
from mason3 import plane
from geom3 import diag
from math import pi,cos,sin,radians
O=np.array([18.209,119.114])
n='ivy'
# Manual picks in the original 3414 px gate. The reveal not the panes.
coords=np.array([[1711,232],[2143,202],[2490,230],[1703,570],[2141,573],[2485,565],[1704,795],[2137,793],[2483,769],[1704,1127],[2134,1150],[2473,1092]])
extra=np.array([1507,2548,1166,1159,1284])
# exterior edges of round hood and splayed jamb, used separately
broad=np.array([[1613,350],[1785,350],[2031,350],[2256,350],[2441,350],[2545,350],[1606,932],[1786,932],[2025,932],[2251,932],[2435,918],[2533,920]])
vert=np.array([[311,465,.043],[513,440,.030],[944,380,.026],[1651,330,.001],[2145,492,-.008],[2501,976,-.038],[2943,967,-.056]])
# Sector, radius, sill, H to crown, next sill, H, diameter of light, offset Z, runout width.
default=np.array([77.,4.87,89.95,2.75,94.54,2.81,1.57,0.,.248])
def project(p,z,N):
 phi,r,s1,h1,s2,h2,w,dz,a=z
 pu=radians(phi);angles=pu+2*pi/N*np.arange(-1,2)
 u=np.c_[np.cos(angles),np.sin(angles)]
 tick=u[:,::-1]*[-1.,1.]
 radius=r*cos(a)
 c=O+radius*u
 v=np.vstack([np.c_[c,np.full(3,s+dz)]for s in [s2+h2,s2,s1+h1,s1]])
 te=np.arange(180)*pi/90
 circ=np.c_[O+(r+.113)*np.c_[np.cos(te),np.sin(te)],np.full(len(te),89.093+dz)]
 f=pixel(n,p,circ)
 rim=np.r_[f[:,0].min(),f[:,0].max(),f[f[:,0].argmin(),1],f[f[:,0].argmax(),1],f[:,1].max()]
 # left/right on images are dictated by increasing interior angle.
 swing=(c+u*.075)[:,None,:]+tick[:,None,:]*(np.array([-1.,1.])[:,None]*(.5*w+.115))
 ed=np.vstack([np.c_[swing.reshape(-1,2),np.full(6,s+dz)]for s in [s2+1.67,s1+1.72]])
 return v,rim,ed,circ
def pure(p,z,N,d):
 v,rim,ed,circ=project(p,z,N)
 y=pixel(n,p,v)
 e=pixel(n,p,ed)
 slopeV=(pixel(n,p,ed+[0,0,-.6])-e)
 e[:,0]+=(broad[:,1]-e[:,1])*slopeV[:,0]/slopeV[:,1]
 a,b,u=raw[n]
 w=delta(n,d)
 rear=pixel(n,p,w);width=np.r_[span(n,p,w[3],16.8),span(n,p,w[0],10.6)]
 b0=vert[:,:2];d0=rays(n,p,b0,False)
 q=pixel(n,p,p[:3]+d0*19.-[0,0,1.])
 vc=(q[:,0]-b0[:,0])/(q[:,1]-b0[:,1])
 return dict(crowns=y-coords,sides=e[:,0]-broad[:,0],rim=rim-extra,rear=rear-u,width=width-[451.,164],slope=vc-vert[:,2])
def optimize(N,reg,d,optics=.88,masonry=.78,show=False):
 # Coarse ringing on left mullion and trees on the third bay leave some uncertainty.
 ref=TEST[n].copy();ref[7:]=0.
 sigma=np.r_[[4.,5.,2.6,6.,2.4,.46,3.8,160.,105.],np.array([4.8,.241,.29,.293,.335,.298,.19,.54,.042])*masonry]
 prior=np.r_[ref,default]
 sigmas=dict(crowns=np.array([[11.,19.],[7.,10.],[19.,24.],[10.,13.],[9.,11.],[16.,15.]]*2),sides=np.tile([12.,9.,9.,10.,13.,23.],2),rim=np.array([13,18,24,25,8]),rear=np.array([[34,38],[34,41],[15,14],[28,46],[33,62],[34,56],[17,14]])*optics,width=np.array([20,33])*optics,slope=np.array([.009,.009,.007,.009,.009,.015,.012]))
 def cost(q,report=False):
  t=prior+q*sigma
  p=t[:9];z=t[9:]
  a=pure(p,z,N,d)
  c=np.hstack([(a[k]/s).ravel()for k,s in sigmas.items()])
  rega=q*reg
  if report:
   out=dict(camera=p,shape=z,count=N,errors=a,fit=np.linalg.norm(c),regularized=np.linalg.norm(np.r_[c,rega]))
   if show:print(N,reg,optics,'cost',round(out['regularized'],2),'\n   lens',p.round(3),' oriel',z.round(3),'\n   residual',np.round(a['rear']).astype(int).tolist(),'extents',a['rim'].round(2))
   return out
  return np.r_[c,rega]
 start=np.r_[TEST[n]-ref,np.zeros(9)]/sigma
 bounds=np.r_[[10.]*6,6,5,5,7.5,2.5,5,5,5,5,5,5,3]
 opt=least_squares(cost,start,bounds=(-bounds,bounds),max_nfev=86,loss='soft_l1',f_scale=2.0)
 return cost(opt.x,True)
def batch():
 d=np.array(types['F']);d[:8]=[-9.45,-2.65,-19.89,-12.42,-4.54,2.72,9.35,-2.31]
 q=pure(TEST[n],default,9,d)
 print('OLD',q)
 info={'D':q};rows=[]
 for N in [7,8,9,10]:
  for j,params in enumerate([(1.,1.,.78),(.7,.65,1.),(1.3,.49,.94)]):
   reg,opt,mason=params
   a=optimize(N,reg,d,opt,mason,True)
   key=f'{N}-{j}';info[key]=a
   rows.append([key,a['regularized'],*a['camera'],*a['shape']])
 dump(fitRoot/'oriel.json',info)
 table(fitRoot/'oriel.csv','id,cost,x,y,z,azimuth,tilt,roll,lens,ox,oy,phi,r,z1,h1,z2,h2,w,base,angle',rows)
if __name__=='__main__':batch()
