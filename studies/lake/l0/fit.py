from helper import *
from math import sin,cos,tan,atan,atan2,pi,degrees,radians
W,H=7420,3392
C=np.array([W/2,H/2])
# HN, HS, KNW, KSW, D and T use near-visible form. D shoulder ends measured at eave, T is X-only across shaft at v=450.
names=['Hall N','Hall S','Keep NW','Keep SW','Drum L','Drum R','Shaft L','Shaft R','Fleche','Keep SE','Drum tip','Bell tip','Dial','East cone','East spire','Hall sill','Gate','Watch','Bastion','Hollow','Rear peak','Needle','Rear lantern','Bell turret','Lion']
obs=np.array([[4196,272],[4360,170],[4816,404],[5009,303],[5266,440],[5574,409],[5582,450],[5928,450],[4572,258],[5240,409],[5394,34],[6682,427],[6705,898],[7007,920],[7268,950],[4255,847],[5116,1311],[1971,2238],[6110,750],[3470,1080],[3548,730],[3066,1524],[3548,730],[6784,1040],[4740,892]],float)
base=np.array([[-54.5,24.6,96.8],[-54.5,15.4,96.8],[-19.9,25.4,101.95],[-19.9,12.6,101.95],[7.2,26,115.6],[7.2,26,115.6],[40.93,35.6,110],[40.93,35.6,110],[-39.4,20,99],[-3.1,12.6,101.95],[7.2,26,142.14],[65,16,132.29],[65,10.78,103.31],[72.63,-21.82,88.45],[98.82,-21.82,94.54],[-59.5,20,69.64],[36.7,-78.85,35.566],[-4.5,-72,36.45],[50.5,-59,60],[-63.8,30.7,72.04],[-15.085,102.406,131.909],[-21.83,160.65,130.55],[6.581,129.912,134.62],[59.3,10,100.24],[-29.43,-2.45,69.1]],float)
# near envelope of drum cornice and regular octagonal corners
def ring(o,n,r,phase=0):
 a=np.arange(n)*(2*pi/n)+phase
 return np.array(o)+np.stack((r*np.cos(a),r*np.sin(a),0*a),axis=1)
drum=ring(base[4],48,5.55)
tall=ring(base[6],8,7.77,atan2(9.6,33.73)+pi/8)
def camera(p):
 x,y,z,a,t,l=p
 a,t=np.radians([a,t]); right=np.array([cos(a),-sin(a),0]); f=np.array([sin(a)*cos(t),cos(a)*cos(t),sin(t)]);up=np.cross(right,f)
 return np.array(p[:3]),np.array([right,-up,f]),l*W/36
def matrix(p):
 o,A,F=camera(p)
 a=np.array([A[0]*F/C[0],-A[1]*F/C[1],A[2],A[2]])
 return np.c_[a,-a@o]
def project(p,xyz):
 o,A,F=camera(p)
 v=(xyz-o)@A.T
 return C+F*v[...,:2]/v[...,2,None]
def ray(p,u,v):
 o,A,F=camera(p)
 return ((u-C[0])/F*A[0]+(v-C[1])/F*A[1]+A[2])
def horizon(p):return C[1]+p[5]*W/36*tan(radians(p[4]))
def points(p):
 d=project(p,drum)[:,0]
 o,A,F=camera(p); b=base.copy()
 b[4:6]=drum[[d.argmin(),d.argmax()]]
 # plane through the perspective centre and sensor row, intersect each vertical rib
 n=A[1]-(450-C[1])/F*A[2]
 t=tall.copy(); t[:,2]-=((t-o)@n)/n[2]
 x=project(p,t)[:,0];b[6:8]=t[[x.argmin(),x.argmax()]]
 return b
def pred(p):return project(p,points(p))
def error(p):return pred(p)-obs
def rms(e):return np.sqrt(np.mean(np.sum(e**2,axis=1)))
def fit(l,reg='free',mode='core',bearing=45):
 # Damped Gauss-Newton. Unknowns X Y Z yaw pitch, lens fixed unless specified. Level sensor, no roll or shift.
 freeL=l is None
 l=l or 37
 d=l*206/25; theta=radians(bearing)
 p=np.array([-40-d*sin(theta),20-d*cos(theta),-8,bearing-degrees(atan(850/(206*l))),degrees(atan(1140/(206*l))),l])
 def res(p):
  E=error(p)
  r=np.r_[E[:6].ravel(),E[6:8,0]]
  if mode=='rightOnly':r=np.r_[E[:6].ravel(),E[7,0]]
  if mode=='noShaft':r=E[:6].ravel()
  if mode=='bell':r=np.r_[r,E[11]]
  if mode=='west':r=E[[0,1,2,3,8,9,15]].ravel()
  if mode=='tips':r=np.r_[r,E[8:12].ravel(),E[15]]
  if reg=='water':r=np.r_[r,2*(horizon(p)-2840)]
  if reg=='datum':r=np.r_[r,2*(horizon(p)-2840),12*(p[2]+4)]
  if isinstance(reg,tuple):r=np.r_[r,1e3*(horizon(p)-reg[0]),1e4*(p[2]-reg[1])]
  return r
 mu=.0001
 for it in range(130):
  b=res(p)
  J=np.column_stack([(res(p+dd)-b)/.0001 for dd in np.eye(6)[:(6 if freeL else 5)]*.0001])
  JTJ=J.T@J
  dp=np.linalg.solve(JTJ+mu*np.diag(np.diag(JTJ)+1e-8),-J.T@b)
  q=p.copy();q[:len(dp)]+=dp
  if q[5]>=10 and q[5]<=180 and q[0]<-70 and q[1]<-40 and np.linalg.norm(res(q))<np.linalg.norm(b):p=q;mu=max(1e-9,mu*.25)
  else:mu*=5
  if np.linalg.norm(dp)<1e-6:break
 return p
def scores(p):
 E=error(p)
 return [np.sqrt((E[:8]**2).sum()/8),rms(E[8:11]),rms(E[11:13]),rms(E[13:15]),np.linalg.norm(E[15])]
if __name__=='__main__':
 for reg in ('free','water','datum'):
  for mode in ('core','bell','west','tips'):
   print(reg,mode,'   x    y    z  yaw  pit  mm | horiz |  core  west  bell  east sill')
   for l in ([18,24,28,35,40,50,65,85,None] if mode=='core' else [24,35,50,None]):
    p=fit(l,reg,mode);print(' '.join('%5.1f'%k for k in p),'| %4d |'%horizon(p),' '.join('%5d'%k for k in scores(p)))
