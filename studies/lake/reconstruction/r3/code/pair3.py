from space3 import *
import cv2 as cv
from scipy.optimize import least_squares
from track import err
from scipy.spatial.transform import Rotation
# Two-frame geometry with normalized relative camera. t is direction from 1 to 2 in 1 coordinates.
def skew(t):
 x,y,z=t;return np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
def rel(a,b):
 T=axes(a)@(b[:3]-a[:3])
 return np.r_[T[:2]/T[2],Rotation.from_matrix(axes(b)@axes(a).T).as_rotvec(),a[6],b[6],centre('wide',a)-size['wide']/2,centre('close',b)-size['close']/2]
def inv(f,u,v,n):
 s=36/(f*size[n][0]);return np.array([[s,0,-(u+size[n][0]*.5)*s],[0,s,-(v+size[n][1]*.5)*s],[0,0,1]])
def F(x):
 tx,ty,rx,ry,rz,L,H,u,v,U,V=x
 return inv(H,U,V,'close').T @ Rotation.from_rotvec(x[2:5]).as_matrix() @ skew([tx,ty,1]) @ inv(L,u,v,'wide')
def data():
 d=np.load(A/'tracks.npz')
 s=np.load(A/'night-sift.npz')
 xy=np.r_[d['u'],s['u'][s['k']]]
 q=np.r_[d['v'],s['v'][s['k']]]
 val=((xy[:,0]//130+2*(xy[:,1]//130))%5==1)
 return xy,q,val
def solve(u,v,val,scheme=0,initial=None):
 r=rel(poses['wide'],poses['close']) if initial is None else np.array(initial)
 xy,z=u[~val],v[~val]
 n=len(xy)
 def fun(t):
  x=scheme(t) if scheme else t
  return err(F(x),xy,z)
 fit=least_squares(fun,r,loss='soft_l1',f_scale=.5,method='lm' if False else 'trf',max_nfev=65)
 p=scheme(fit.x) if scheme else fit.x
 ev=err(F(p),u,v)
 return p,np.percentile(abs(ev[val]),[50,80,95]),np.mean(np.minimum(abs(ev[val]),2)),fit.cost/n
def pair(cam,rel,gap):
 q=rel[:2];T=np.r_[q,1];r=axes(cam)
 t=cam[:3]+r.T@T*gap/np.linalg.norm(T)
 m=Rotation.from_rotvec(rel[2:5]).as_matrix()@r
 a=math.atan2(m[2,0],m[2,1]);theta=math.asin(m[2,2]);roll=math.atan2(m[0,2],-m[1,2])
 if a<0:a+=math.pi*2
 return np.r_[t,np.rad2deg([a,theta,roll]),rel[6],rel[9:11]]
if __name__=='__main__':
 u,v,val=data()
 print('dataset',len(u),'check',sum(val))
 p0=rel(poses['wide'],poses['close'])
 print('reference',p0.round(5),np.percentile(abs(err(F(p0),u[val],v[val])),[50,80,95]))
 fits={}
 for kind in ['width','height','free','leftCrop','rightCrop','offset','xy','freeOffset','full']:
  def scheme(t):
   x=t.copy()
   if kind=='width':x[6]=x[5]
   if kind not in ['free','width','freeOffset','full']:x[6]=x[5]*1546**-1*1550*2986/2998
   if kind in ['leftCrop','rightCrop']:x[7],x[9]=(-1 if kind=='leftCrop' else 1)*np.array([211,208])
   if kind in ['offset','xy','freeOffset']:x[9]=x[7]-3
   if kind in ['xy','freeOffset']:x[10]=x[8]
   return x
  p,ev,mean,cost=solve(u,v,val,scheme)
  print(kind, 't/R',p[:5].round(4),p[5:].round(2),'check',ev.round(3),round(mean,4),'cost',round(cost,5),flush=True)
  fits[kind]=dict(rel=p,check=ev,mean=mean,cost=cost)
 dump(A/'relative.json',fits)
