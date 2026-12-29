"""Arc-length parameter of the through gallery in metres. Positive y points away from the moonlit face."""
from site4 import *
from arc_readings4 import picks
def polar(deg):return np.array([np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))])
IV=np.array([18.209,119.114]);NT=np.array([-22.027,162.008])
u=polar(167.92139612719467);n=polar(87.83+8*360./14)
p=IV+u*(4.4*np.cos(np.pi/12));q=NT+n*(.443*17.764*np.cos(np.pi/14))
class Sweep:
 def __init__(self,a=16,b=17):
  self.P=P=np.vstack([p,p+u*a,q+n*b,q])
  self.T=t=np.linspace(0,1,2201)[:,None]
  self.C=c=np.c_[(1-t)**3,3*t*(1-t)**2,3*(1-t)*t**2,t**3]@P
  v=np.c_[(1-t)**2,2*t*(1-t),t*t]@np.diff(P,axis=0)
  self.N=(v/np.linalg.norm(v,axis=1)[:,None])[:,::-1]*[-1,1]
  self.S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
  self.L=self.S[-1]
 def pos(self,s,y=0):
  return np.stack([np.interp(s,self.S,c)+np.interp(s,self.S,a)*y for c,a in zip(self.C.T,self.N.T)],axis=-1)
 def bend(self,xyz):
  return np.c_[self.pos(xyz[:,0],xyz[:,1]),xyz[:,2]]
sw=Sweep()
def costs(x,report=False):
 a,b,s0,pitch,y1,H,L,z1,dz=x
 sp=Sweep(a,b);data=[]
 for name in ['wide','close','ivyring','ivynear']:
  ivy=name.startswith('ivy')
  for typ,ps in picks[name].items():
   idx,X,Y=np.asarray(ps).T
   if typ in ['a','d']:idx=idx*3+1
   C=s0+pitch*idx
   alt=({'H':H,'s':L,'h':z1} if ivy else {'H':z1,'s':z1-3.78,'h':z1-dz,'b':z1-dz-4.02,'a':79.46,'d':71.37})[typ]
   pos=np.c_[sp.pos(C,-y1),np.full(len(X),alt)]
   delta=uv(name,pos)-np.c_[X,Y]
   data.extend((delta/(7 if ivy else 1.)).ravel().tolist())
   if report:print(name,typ,np.round(delta,1).T)
 return data
if __name__=='__main__':
 from scipy.optimize import least_squares
 init=[16,17,1.6,3.375,2.57,93.83,90.05,89.75,4.55]
 costs(init,True)
 for k in [.01,2,6]:
  r=least_squares(costs,init,bounds=([16-k,17-k,1.33,3.08,2.5699,93.7,90.01,89.4,4.45],[16+k,17+k,2.37,3.525,2.5701,94.3,90.66,90.02,4.99]))
  print(k,r.x.round(4),r.cost.round(3),Sweep(*r.x[:2]).L)
 costs(r.x,True)
