"""Physical redevelopment of the northeast range from 3 visible window reveals,
their sills, the blind bay at the return, two courses and the corbel ring."""
from court3 import *
from north3 import foot
from picks10 import O,eye,shape
from mason3 import *
from panes11 import pane
import numpy as np
phi,r,s1,h1,s2,h2,w,dz,alpha=shape
phi=radians(phi);ri=3.80;centre=O;sector=pi/4;R=r*cos(alpha);I=ri*cos(alpha)
end=np.array([6.58,123.21]);along=unit(end-O);out=np.array([along[1],-along[0]]);face=atan2(out[1],out[0])
def row(b,z,h,sill,span):
 spring=sill+span-.837
 for j in range(8):
  a=phi+j*sector;u,t=plane(a)
  portal(b,'Shaft',O,a,I,R,r*sin(alpha),ri*sin(alpha),z,h,sill,spring,.837,w,shape=.322,glass=None,deco=0,ns=16,windows=2,splay=.045,relief=.111)
  for k in range(4):
   p0=a+alpha+(sector-2*alpha)*k/4
   p1=p0+(sector-2*alpha)/4
   l=plane(p0)[0];q=plane(p1)[0]
   points=[O+l*ri,O+l*r,O+q*r,O+q*ri]
   b.layers('Shaft','wall',[np.c_[points,np.full(4,lev)]for lev in (z,h)])
  if b.grey:continue
  pane(b,O,a,I,R,w,sill,spring,.837,.322,16,'lanternLight'if j==7 and sill>94 else 'roseGrey',.045,.153,.192,2)
  # chamfered orders, reeded stop and inclined sill
  def layer(off,dep):
   xz=arch(.5*w+off,sill-off,spring,.837+off,.29,16)
   return np.c_[O+(R+dep)*u+xz[:,0,None]*t,xz[:,1]]
  for lo,hi,a0,a1,mat in [(-.015,.048,-.01,.038,'trim'),(.048,.086,.006,.103,'coping'),(.086,.14,.006,.067,'trim'),(.14,.186,-.012,.021,'trim')]:
   b.frame('Hoods',mat,[layer(lo,a0),layer(hi,a0)],[layer(lo,a1),layer(hi,a1)],True)
  b.frieze('Sills','coping',[(-.26,sill-.34),(.38,sill-.23),(.39,sill-.07),(-.26,sill-.021)],O+u*R,a-pi/2,-w/2-.219,w/2+.219,True)
  for j0 in [-1,1]:
   p=O+u*(R+.082)+t*(w*.5+.055)*j0
   b.rod('Colonettes','trim',xyz(p,sill-.04),xyz(p,spring+.024),.051,n=8)
   b.block('Key','coping',p,spring-.08,spring+.038,.133,.153,a,True)
def openings(b,q):
 x,y,T,h,D=q
 assert np.linalg.norm(O-[x,y])<1.e-3
 e=T-h
 b.select('Range')
 foot(b,O,4.40,53.,67.2,24,phi-pi/24)
 towerwall(b,O,4.4,3.42,12,phi,67.2,88.12,
  [(68,73.14,1.16,68.55,71.5,.91,.64,2,dict(deco=2,splay=.075)),
   (74,78.9,1.31,74.7,77.05,.96,.53,2,dict(deco=2,splay=.075)),
   (79.15,83.31,1.33,79.7,81.96,.95,.44,2,dict(deco=2,splay=.075)),
   (83.68,87.83,1.34,84.14,86.56,.87,.30,2,dict(deco=2,splay=.075))])
 for z in [68.,73.37,78.95,83.38]:b.band('Girdle','trim',O,z-.14,z,4.27,4.53,48,phi,True)
 b.axial('Haunch','wall',O,[(88.12,3.42),(88.12,4.4),(88.49,4.46),(88.77,4.66),(88.91,r+.041),(89.06+dz,r+.041),(89.06+dz,ri)],48,phi,True)
 b.band('Girdle','trim',O,88.92,89.087+dz,r-.06,r+.113,64,phi,True)
 b.band('Girdle','coping',O,89.087+dz,89.15+dz,r-.06,r+.127,64,phi,True)
 # Narrow arcaded frieze beneath the overhang. A moulding rounds into the spring of each arch.
 if not b.grey:
  for j in range(50):
   a=phi+j*pi/25;u,t=plane(a);outer=r+.026
   hw=outer*math.tan(pi/50)
   # The old brackets left dark rectangular slots. Rounded spring and capital.
   arch0=np.linspace(0.,pi,9);xx=.187*np.cos(arch0);zz=88.559+.243*np.sin(arch0)
   for s in [-1.,1.]:
    pos=O+u*4.587+t*s*(.187+hw)*.5
    b.block('Console','trim',pos,88.064,88.561,.528,hw-.187+.003,a,True,top=(1.,1.02))
   for i in range(8):
    p=[(xx[i+1],zz[i+1]),(xx[i],zz[i]),(xx[i],88.94),(xx[i+1],88.94)]
    b.frieze('Console','trim',p,O,a,4.406,outer,True)
   for s in [-1.,1.]:
    b.block('Console','trim',O+u*4.597+t*s*(.187+hw)*.5,88.558,88.94,.508,hw-.187+.003,a,True)
 row(b,89.06+dz,93.78,s1+dz,h1);row(b,93.78,98.4,s2+dz,h2)
 if not b.grey:
  for j in range(8):
   a=phi+j*sector
   for lev in [91.69,96.18]:
    for k in range(8):
     p0=a+.2025+(sector-.405)*(k+.5)/8
     u=plane(p0)[0];wid=r*(sector-.405)/8
     b.block('BeltReturns','trim',O+u*(r-.016),lev,lev+.086,.146,wid+.017,p0,True)
     b.block('BeltReturns','coping',O+u*(r+.014),lev+.086,lev+.137,.166,wid+.022,p0,True)
 b.band('Girth','wall',O,98.4,e-.58,ri,r,48,phi)
 b.cyl('Table','trim',O,e-.58,e-.34,r,r+.3,48,phi)
 b.cyl('Table','wall',O,e-.34,e,r+.3,r+.29,48,phi)
 brackets(b,O,r-.06,e-.58,.39,32,phi,.62,.31)
 polygon_roof(b,O,e,T,D*.5,8,phi-pi/8,'sweep',spike=.59)
def overlap(b,q):
 # The two-storey gallery continues round the landing. Two exterior blind bays flank the tall middle light.
 p=O;u=along;d=4.12;wd=2.757
 a=O+4.455*u;end1=O+u*(4.455+3*wd);mid0=O+u*8.32
 b.select('IvyGallery')
 vault(b,O+u*3.86,mid0,79.64,55.1,d,1,.846,3.55)
 # Lower landing remains in the same footprint and supports the existing arcade.
 b.select('Landing')
 p0=np.array([6.58056,123.21])
 b.block('Pier','dark',p0,56.,67.8,8.36,8.86)
 for i,z in enumerate([67.8,73.52]):
  for j in range(4):
   th=j*pi*.5;av,at=plane(th);rr=4.18 if j%2==0 else 4.43;W=4.43 if j%2==0 else 4.18
   for side in [-1.,1.]:
    portal(b,'Pier',p0+at*W*.5*side,th,rr-1.,rr,W/2,W/2,z,z+5.72,z+1.15,z+3.78,1.20,2.31,shape=.39,glass='glass',windows=3,deco=2,splay=.06)
  b.block('LandingDeck','wall',p0,z,z+.15,6.39,6.92)
  b.block('Courses','trim',p0,z-.075,z+.105,8.64,9.12,decor=True)
 b.block('Table','trim',p0,79.24,79.64,8.58,9.14)
 # West bearing integrates with the adjoining long range at X=4.42. No second wall behind the windows.
 c=end1+along*.93
 spanwall(b,mid0,c,79.64,79.955,5.79,'trim','LandingDeck')
 for z1,z2 in zip([79.64,84.89,90.14],[84.89,90.14,95.39]):
  p2=end1+along*.462
  for sign in [-1.,1.]:
   b.block('Pier','wall',p2+sign*out*.5*(2.86-.34),z1,z2,.947,2.519,face+pi/2)
   b.block('Joint','trim',p2+sign*out*2.81,z1,z2,.995,.245,face+pi/2,True)
  b.block('Deck','stone',(end1+mid0)*.5,z1+.025,z1+.19,4.41,3.28,face+pi/2)
 b.block('LandingDeck','trim',p2,95.39,96.27,1.08,5.94,face+pi/2)
 spanwall(b,c,end1,96.27,98.58,5.04,'wall','Coping')
 b.select('IvyGallery')
 spanwall(b,O+along*3.92,a,79.64,98.39,d,'wall','Joint')
 for z in [79.64,84.62,89.61]:
  belt(b,a,end1,z,z+.193,d+.29,'coping')
  for i in range(3):
   q=a+(i+.5)*u*wd
   for j in range(2):
    glass='leaded' if i==1 or j else None
    sill=z+.412;spring=sill+2.546;h=1.271
    portal(b,'Arch',q,face+pi*j,d/2-.718,d/2,wd/2,wd/2,z+.193,z+4.98,sill,spring,h,2.456,shape=.06,glass=None,windows=4,ns=18,deco=2,relief=.152)
    if glass:pane(b,q,face+pi*j,d/2-.718,d/2,2.456,sill,spring,h,.06,18,'azure',.0,.204,.182,4)
    if j or b.grey:continue
    for side in [-1,1]:
     center=q+out*(d/2+.059)+side*u*wd*.456
     b.rod('Columns','trim',xyz(center,sill),xyz(center,spring),.076,n=9)
     b.block('Caps','coping',center,spring-.071,spring+.084,.261,.243,face,True)
    if not glass:
     # masonry infill set behind a deep arch
     b.block('Blind','wall',q+out*1.612,z+.326,z+4.505,.415,wd-.15,face)
     b.block('Belt','trim',q+out*1.79,spring-.08,spring+.071,.306,2.52,face,True)
  spanwall(b,a,end1,z+.215,z+.349,d-.31,'stone','Walk')
 spanwall(b,a,end1,94.59,97.98,d,'wall','Band')
 for z,wd0 in [(94.596,.16),(94.73,.068),(95.32,.127),(95.482,.153),(97.25,.112),(97.78,.113)]:
  belt(b,a,end1,z,z+wd0,d+.324,'trim'if z<97.2 else'coping',True)
 for i in range(15):
  q=a+u*(i+.5)*wd*.2
  if not b.grey:
   portal(b,'Frieze',q,face,2.011,2.186,wd*.1,wd*.1,95.62,96.69,95.719,96.189,.268,.365,shape=0.,glass=None,deco=0)
   b.block('Console','coping',q+out*2.178+u*wd*.1,95.71,96.187,.154,.087,face,True)
 guardwall(b,a,end1,97.98,d,.39)
 # Set an actual hipped low roof inside the parapet. No white slots through the parapet above the frieze.
 axis=atan2(along[1],along[0])
 for sign in [-1,1]:
  b.frieze('Pitch','slateDark',[(0,99.513),(0,99.662),(1.74*sign,98.172),(1.74*sign,98.023)],(a+end1)/2,axis,-4.54,4.52)
  for j in range(10):
   a0=.1*j;a1=a0+.103
   z1=99.666-1.491*a0;z2=99.666-1.491*a1
   b.frieze('Capping','slateTawny' if j%2==1 else 'slateDark',[(a0*1.74*sign,z1),(a0*1.74*sign,z1+.021),(a1*1.74*sign,z2+.038),(a1*1.74*sign,z2+.004)],(a+end1)/2,axis,-4.53,4.52,True)
 for sign in [-1.,1.]:
  b.frieze('End','wall',[(-1.736,98.02),(1.736,98.02),(0.,99.617)],(a+end1)/2,axis,sign*3.921,sign*4.447)
 # Return the coping over each merlon and break its lower edge with a setback.
 for side in [-1.,1.]:
  for i in range(6):
   q=a+u*(i+.5)*wd/2+out*side*1.877
   b.block('ParapetCap','coping',q,98.986,99.098,.846,.462,axis,True,top=(.986,.936))
def make10(grey,stations):
 b=Store(grey);openings(b,stations['range']);overlap(b,stations)
 return b
