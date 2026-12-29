"""Cut the lattice against both reveals. Converging diagonal families retain the same physical spacing."""
from mason3 import *
def clip(poly,u,b):
 # Intersections of a convex lancet and its infinite lead line in local tangent & elevation.
 p=np.asarray(poly);q=np.roll(p,-1,axis=0)
 d=p@u-b;e=q@u-b
 k=((d>=0)&(e<0))|((d<0)&(e>=0))
 if not np.any(k):return
 hits=p[k]+(q[k]-p[k])*(d[k]/(d[k]-e[k]))[:,None]
 a=np.array([u[1],-u[0]])
 start=hits[np.argmin(hits@a)];end=hits[np.argmax(hits@a)]
 if np.linalg.norm(end-start)<.047:return
 return start,end
def pane(b,p,ang,d,R,width,sill,spring,rise,shape,ns,tint,splay=.0,depth=.144,step=.218,rods=2):
 if b.grey:return
 n,t=plane(ang);z=R-depth;ratio=depth/(R-d);c=np.array(p)
 k=splay*ratio;w=width*.5-k
 shape0=arch(w,sill+k,spring,rise-k,shape,ns)
 def world(xy,y=0):return np.c_[c+(z+y)*n+np.array(xy)[:,0,None]*t,np.array(xy)[:,1]]
 b.layers('Lights',tint,[world(shape0,-.021),world(shape0)],False,True)
 # Replicate the lead lines with actual depth, including the rounded top and the spring.
 for slot in (-1.,1.):
  u=np.array([1.,.465*slot]);k0=shape0@u
  for j in range(-24,25):
   off=j*step+.5*(sill+spring)*u[1]
   if off<=k0.min() or off>=k0.max():continue
   seg=clip(shape0,u,off)
   if seg is None:continue
   a,h=seg;ex=.017*unit(h-a)
   b.rod('LeadGrid','cames',*world([a-ex,h+ex],.005 if slot>0 else .004),.00925,n=5)
 # Iron saddle bars. Each meets the jamb at its own depth.
 for lev in ([sill+.96,sill+1.93]if rods==2 else[sill+1.114,spring-.062]):
  b.block('LeadStays','cames',c+n*(z+.011),lev-.011,lev+.011,.023,2*w+.007,ang,True)
 # Reveal trim is lighter than the leading. Y forks crown the flanking oriel only.
 if rods==2:
  top=spring+rise*.349
  b.block('Tracery','trim',c+n*(z+.085),sill-.026,top+.02,.196,.098,ang,True)
  b.block('Tracery','coping',c+n*(z+.159),sill-.016,top,.05,.063,ang,True)
  for sign in [-1.,1.]:
   c1=shape0[1+int(ns*(.25 if sign<0 else .75))];c1=c1+[sign*.022,.017]
   t0=np.linspace(0,1,9)[:,None];arr=(1-t0)**2*np.array([0,top-.018])+2*t0*(1-t0)*np.array([sign*.20,top+.382])+t0**2*c1
   for v,x in zip(arr,arr[1:]):b.rod('Tracery','trim',*world([v,x],.088),.058,n=9)
 else:
  for j in [-.5,0,.5]:
   a,b0=clip(shape0,np.array([1.,0.]),j*w)
   b.rod('Tracery','trim',*world([a-[0,.022],b0+[0,.022]] if a[1]<b0[1]else[a+[0,.022],b0-[0,.022]],.065),.052,n=9)
  b.block('Tracery','trim',c+n*(z+.056),spring-.08,spring+.019,.196,width+.01,ang,True)
