"""P • annular window courses, lanterns and projecting watch chamber."""
from copper18 import *
from mason3 import towerwall,brackets,tooth,dome,ringpoints
import north3
q18=read(R/'Arcade17/design.json')['anchors']
alpha18=87.83
lightspec18=(16,8.109,8.363,105.688)
heights18=dict(skirt=78.187,bandLow=85.083,bandMid=91.312,warmWindow=98.216,spring=98.818,greatWindows=100.66,arcadeHead=102.52,shortLights=103.48,string=104.71,uplight=105.688,corbels=107.52,parapetBase=108.884)
def masonry18(b):
 b.select('S04')
 for k in list(b.data):
  if k.startswith('R3_S04_') and k.split('_')[-1] not in ('Foot','Skirt','Roof','Finial'):
   del b.data[k]
 p=center18;r=.443*17.764;ri=r-1.58;A=8.882
 face=alpha18*pi/180.;n=14;phi=face-pi/n
 def line(z,rr=r,N=n,off=.18,base=None):
  a=face-pi/N if base is None else base
  b.band('Courses','trim',p,z-.083,z+.073,rr-.065,rr+off,N,a,True)
  b.band('Courses','coping',p,z+.073,z+.151,rr-.032,rr+off+.053,N,a,True)
 def wall(j,z,h,sill,spring,rise,w,panes,focus=False):
  # Five courses on one polygonal core. Attached turrets close the side bays.
  def draw(i,a):return abs(cos(a))<.859
  for i in range(n):
   a=face+i*2*pi/n;u,t=plane(a);c=cos(pi/n);s=sin(pi/n)
   if not draw(i,a):
    dx=np.array([u*v*c+t*w*v*s for v,w in ((ri,-1),(r,-1),(r,1),(ri,1))])+p
    b.layers('Shaft','wall',[np.c_[dx,np.full(4,height)]for height in [z,h]])
   else:
    glazed='recess' if j==0 else 'glass'
    usei=focus and i==0
    v=(96.834,98.245,.656,1.394,2)if usei else (sill,spring,rise,w,panes)
    lo,sp,ht,ap,sub=v
    # Window hoods and reveal splay share the same opening in the walkable export.
    portal(b,'Shaft',p,a,ri*c,r*c,r*s,ri*s,z,h,lo,sp,ht,ap,'wall',.49,'warm' if usei else glazed,2,ns=10,windows=sub,relief=.142,trim='trim',splay=.06)
    if b.grey:continue
    if usei:
     b.block('Lintels','trim',p+u*(c*r+.071),lo-.34,lo-.25,.39,ap+.608,a,True)
     for sign in [-1.,1.]:
      b.block('Lintels','trim',p+u*(c*r+.082)+sign*.624*t,lo-.676,lo-.28,.31,.25,a,True,top=(1.42,1.4))
    if j in [3,4]:
     for dx in (-1,1):
      b.rod('Crocks','coping',xyz(p+u*(c*r+.08)+t*dx*(ap*.5+.122),lo-.02),xyz(p+u*(c*r+.08)+t*dx*(ap*.5+.122),sp+.10),.079,n=8)
    if sub==3:
     for height in np.arange(lo+.657,sp-.123,.721):
      b.block('Bars','iron',p+u*(r*c-.157),height,height+.036,.052,ap,a,True)
 # A short circular shoe beds the 14-sided built wall onto the older 24-sided shaft.
 b.band('Shaft','wall',p,77.,77.102,ri-.024,r+.013,56,phi)
 wall(0,77.102,83.932,79.52,80.34,.31,.455,1)
 wall(1,83.932,87.133,85.518,86.294,.528,1.471,3)
 wall(2,87.133,91.323,88.103,89.035,.427,.574,1)
 wall(3,91.323,96.497,92.711,94.243,.807,1.51,3)
 wall(4,96.497,101.512,98.026,99.884,.788,1.917,3,True)
 for z in [78.187,85.083,91.312]:line(z)
 for i in range(n):
  a=phi+i*2*pi/n;u,t=plane(a)
  if abs(cos(a))>.886:continue
  b.block('Piers','wall',p+u*(r+.014),85.164,101.487,.415,.429,a)
  b.rod('Piers','trim',xyz(p+u*(r+.185),85.281),xyz(p+u*(r+.185),101.398),.108,n=8)
  for z in [85.232,91.372,97.723,101.171]:
   b.block('Piers','trim',p+u*(r+.055),z,z+.248,.527,.648,a,True)
   b.block('Piers','coping',p+u*(r+.055),z+.248,z+.317,.64,.732,a,True)
 # Offset short pointed windows paired above the three lancets.
 line(101.55,r,28,.244)
 towerwall(b,p,r+.058,ri,28,face,101.512,104.723,[(101.512,104.723,.948,102.021,102.973,.752,.38,2,dict(deco=2,relief=.128,glass='recess',splay=.049,ns=8))])
 line(104.71,r+.058,28,.31)
 b.axial('Haunch','wall',p,[(104.723,ri),(104.723,r+.051),(105.048,r+.058),(105.975,8.224),(106.58,8.382),(106.58,ri)],56,phi,True)
 b.band('Moulding','trim',p,105.96,106.127,8.041,8.421,56,phi,True)
 line(106.494,8.386,56,.157)
 # A perforated ring of round-headed corbels. No solid cylinder blocking the openings.
 towerwall(b,p,8.473,ri,48,face,106.58,108.527,[(106.58,108.527,.619,106.729,107.705,.345,.01,1,dict(deco=1,glass='recess',relief=.124,ns=6))])
 brackets(b,p,8.292,107.151,.355,48,face+pi/48,h=.586,w=.35)
 b.axial('Cornice','trim',p,[(108.527,ri),(108.527,8.458),(108.728,8.788),(108.83,A),(108.999,A),(108.999,ri)],48,phi,True)
 b.band('Cornice','coping',p,108.734,108.863,8.584,A+.02,48,phi,True)
 towerwall(b,p,A-.137,ri,32,face,108.999,111.62,[(108.999,111.62,.626,109.453,110.277,.433,.36,2,dict(deco=1,glass='recess',relief=.126,ns=8))])
 b.cyl('Deck','stone',p,111.62,bottom,A-.06,A-.06,48,phi)
 b.band('Parapet','wall',p,bottom,112.421,A-.92,A-.19,48,phi)
 b.band('Parapet','trim',p,112.421,112.578,A-.94,A-.105,48,phi)
 tooth(b,p,A-.156,112.578,113.118,24,.69,1.216,face)
 if not b.grey:
  for j,P in enumerate(points18(*lightspec18)):
   a=np.deg2rad(lightspec18[1]+j*22.5);u,t=plane(a)
   b.block('Spandrel','trim',p+u*8.127,105.103,105.372,.64,.262,a,True,top=(1.,1.49))
   b.rod('Spandrel','metal',xyz(p+u*8.371,105.187),xyz(p+u*8.391,105.593),.058,.203,n=7)
   b.rod('SpandrelLight','warm',xyz(p+u*8.391,105.589),xyz(p+u*8.386,105.697),.167,.087,n=7)
 return patch18(b)
if __name__=='__main__':
 for grey in [False,True]:
  b=Store(grey).select('S04');north3.head(b,q18['S04']);print(masonry18(b));g=b.model()
  print(len(g['f']))
  if not grey:diag(g,'drum18','close',pairs15()['core']['close'],660,[1450,1,2090,1116])
