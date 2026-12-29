"""Northeast cross range with a raised gable, continuous ridge and twisted chimney pots.
Bear on the existing east wing at both ends. Keep the weathering off the structural proxy."""
from mason3 import *
from math import radians
A=radians(-2.55)
u,t=plane(A)
middle=np.array([30.913,120.052]);half=7.91;pitch=2.745;run=3.005
height=90.568;spring=height-pitch
def point(a,b):return middle+a*u+b*t
def flue(b,p,base,scale=1.,n=3,angle=A):
 # Three helical brick flues set under separate hollow cowls.
 v,w=plane(angle)
 dx=scale*(n*.369+.117);dy=.582*scale
 b.block('Stack','wall',p,base-1.20*scale,base+.20*scale,dx,dy,angle)
 b.block('StackCap','trim',p,base+.20*scale,base+.33*scale,dx+.15,dy+.156,angle)
 b.block('StackCap','coping',p,base+.33*scale,base+.38*scale,dx+.18,dy+.16,angle)
 for i in range(n):
  c=p+(i-(n-1)*.5)*.37*scale*v
  b.cyl('Pots','wall',c,base+.377*scale,base+1.365*scale,.14*scale,N=10,phi=angle)
  if b.grey:continue
  b.band('Neck','trim',c,base+1.295*scale,base+1.469*scale,.095*scale,.166*scale,12,angle,True)
  b.band('Neck','coping',c,base+1.46*scale,base+1.493*scale,.103*scale,.169*scale,12,angle,True)
  b.cyl('Soot','recess',c,base+1.36*scale,base+1.375*scale,.109*scale,N=12,decor=True)
  for j in range(6):
   layers=[]
   for k in range(11):
    ang=angle+(pi*j/3+k*.25)*(-1 if i%2 else 1)
    a,t0=plane(ang);s=base+(.384+.0912*k)*scale
    layers.append([xyz(c+scale*(a*d+t0*g),s) for d,g in [(.129,-.029),(.158,-.024),(.158,.024),(.129,.029)]])
   b.layers('Pattern','trim',layers,False,True)
def cladding(b,centre,theta,half,span,h,base,rng,label='Slates',opening=None):
 # Hand-sized slate with a broken bond and a raised tail at each overlapping course.
 u,t=plane(theta)
 n=max(6,round(math.hypot(span,h)/.146));m=round(half*2/.254)
 for sg in [-1.,1.]:
  for j in range(n):
   off=(j%2)*.5
   for k in range(m+(j%2)):
    x,y=-half+max(0,k-off)*2*half/m,-half+min(m,k+1.-off)*2*half/m
    if opening is not None and opening(sg,(x+y)/2,j/n):continue
    x+=.004;y-=.004
    a,b0=(j-.052)/n,min(1.,(j+1.20)/n)
    pad=rng.uniform(.001,.011)
    lower=rng.uniform(.007,.016)
    z0=base+h*a+pad;z1=base+h*b0+pad
    f=[(sg*span*(1.-a),z0+lower),(sg*span*(1.-b0),z1),(sg*span*(1.-b0),z1+.017),(sg*span*(1.-a),z0+.017+lower)]
    b.frieze(label,rng.choice(['slateTawny','slateTawny','slatePale','slateDark']),f,centre,theta,x,y,True)
def block10(b):
 b.select('Clerestory')
 # The old northeast gable and porch are lower than this cross range. At the intersection the
 # relieving arch is carried down on two side walls, keeping the existing porch opening.
 for side in [-1.,1.]:
  th=A if side>0 else A+pi
  mid=point(side*(half-.56),0)
  for i in range(2):
   b.block('Foot','dark',mid+t*(i-.5)*3.86,48.,78.52,.71,1.73,A)
  b.block('Lintel','trim',mid,78.52,78.92,.79,5.54,A)
  b.block('Gable','wall',mid,78.92,spring,.62,5.48,A)
  b.frieze('Gable','wall',[(-2.787,spring),(2.787,spring),(0,height-.127)],mid,A,-.303,.303)
  for i in [0,1,2]:
   lo,hi=[(-half+.38,-half+3.76),(-half+3.76,half-2.64),(half-2.64,half-.38)][i]
   b.block('Band','trim',point((lo+hi)/2,side*2.715),spring-.24,spring,.237+hi-lo,.54,A)
  for j in range(6):
   wid=(2*half-1.568)/6
   c=point((j-2.5)*wid,0)
   b.block('Wall','wall',c+side*t*2.381,48.,81.37,wid,.607,A)
   from mason3 import portal
   portal(b,'Window',c,A+side*pi/2,2.061,2.68,wid/2,wid/2,81.37,spring-.19,82.3,85.848,1.04,1.41,shape=.46,glass='leaded',windows=2,deco=2)
 b.frieze('Slate','slate',[(-run,spring),(-run,spring+.066),(0,height),(run,spring+.066),(run,spring)],middle,A,-half,half)
 if not b.grey:
  rng=np.random.default_rng(1922)
  cladding(b,middle,A,half,run,pitch-.066,spring+.066,rng,opening=lambda sg,x,y:sg==1 and abs(x-1.247)<1.20*(1.-y))
  for k in range(36):
   x=-half+(k+.5)*half/18
   b.frieze('Ridge','lead',[(-.149,height-.081),(0,height+.065),(.149,height-.081),(0,height-.097)],middle,A,x-half/36-.002,x+half/36-.004,True)
  for sg in [-1.,1.]:
   p=point(0,sg*(run-.022))
   b.rod('Gutter','lead',xyz(p-half*u,spring+.045),xyz(p+half*u,spring+.045),.092,n=10)
 p=point(1.247,0.)
 theta=A+pi/2
 ridge=height+.286;base=87.85
 b.frieze('Cross','slate',[(-1.53,base),(0,ridge),(1.53,base)],p,theta,.021,3.192)
 b.frieze('Cross','wall',[(-1.49,base-.11),(0,ridge-.061),(1.49,base-.11)],p,theta,2.78,3.134)
 b.block('Bay','wall',p+t*2.811,48.,base-.10,2.993,.641,A)
 if not b.grey:
  rng=np.random.default_rng(211)
  cladding(b,p+1.612*t,theta,1.601,1.535,ridge-base,base,rng,opening=lambda sg,x,y:x<-1.062*(1.-y))
  b.rod('Ridge','lead',xyz(p,ridge),xyz(p+t*3.21,ridge),.072,n=9)
  for side in [-1,1]:
   b.rod('Ridge','trim',xyz(p+side*u*1.524+t*3.182,base-.022),xyz(p+t*3.182,ridge),.084,n=8)
 flue(b,point(-1.877,.23),height+.048)
 flue(b,point(5.997,-.16),height-.197,.75,2)
 return b
