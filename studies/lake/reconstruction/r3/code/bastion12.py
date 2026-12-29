"""North-west garden terminal. Alternative positions from stereo and silhouettes.
A walkable eight-sided guard room and arch to the existing garden's uninterrupted 65.4 m edge."""
from mason3 import *
from court3 import vault,spanwall,one_span,belt
from walk10 import lantern
walklevel=65.40
def center(site):return np.array(site[:2],float)
def path(site):
 p=center(site)
 line=np.linspace(np.array([-53.8,p[1]]),p,161)
 return np.c_[line,np.full(len(line),walklevel)]
def chamber(b,site):
 p=center(site);h,r=site[2:4];z=walklevel;z0=site[4]
 b.select('GardenWard')
 # A battered foundation through the rocky shelf. Clear storey access on the east side.
 c=math.cos(pi/8);s=math.sin(pi/8)
 b.axial('Foot','dark',p,[(z0,r+.89),(46.68,r+.89),(47.15,r+.91),(53.24,r+.44),(53.48,r+.34),(53.69,r+.34),(53.79,r)],16,pi/16)
 b.axial('Plinth','wall',p,[(53.79,r),(60.1,r),(60.3,r+.13),(60.56,r+.13),(60.7,r),(64.72,r),(64.9,r+.13),(65.125,r+.13),(65.20,r)],16,pi/16)
 b.axial('Paving','stone',p,[(65.20,r),(z,r)],8,pi/8)
 # True door full height with two sidelights every other face.
 outer=r*c;inner=outer-.613
 for j in range(8):
  a=j*pi/4
  if not j:
   v,t=plane(a)
   half=1.149
   assert inner*s/c>half
   for side in [-1.,1.]:
    ring=np.array([p+v*m+t*d*side for m,d in [(inner,half),(outer,half),(outer,r*s),(inner,inner*s/c)]])
    b.layers('EastJamb','wall',[np.c_[ring,np.full(4,h0)]for h0 in [z,z+3.72]])
   b.block('Lintel','trim',p+v*((outer+inner)*.5),z+3.26,z+3.72,outer-inner,2*half,a)
   for side in [-1.,1.]:
    b.block('Doors','oak',p+v*(inner-.488)+t*side*(half-.033),z+.012,z+3.19,1.08,.068,a,True)
    for hh in [.31,1.04,2.74]:
     b.block('Straps','iron',p+v*(inner-.49)+t*side*(half-.033-.047),z+hh,z+hh+.089,1.068,.028,a,True)
  else:
   portal(b,'Walls',p,a,inner,outer,r*s,inner*s/c,z,z+3.72,z+.912,z+2.44,.636,.864,'wall',.56,'warm'if j==2 else'glass',2,ns=9,relief=.141)
 b.cyl('Mezzanine','stone',p,z+3.72,z+3.95,r,N=16,phi=pi/16)
 walltop=h-1.98
 b.band('UpperBelt','trim',p,z+3.94,z+4.21,r-.43,r+.145,16,pi/16,True)
 rows=[(z+3.95,walltop,.514,z+4.91,walltop-.818,.43,.62,1,dict(use=lambda j:j%2==0,ns=6,glass='recess'))]
 towerwall(b,p,r,r-.66,16,pi/16,z+3.95,walltop,rows)
 brackets(b,p,r-.024,walltop+.36,.38,32,pi/16,.75,.30)
 b.axial('Battery','trim',p,[(walltop,r),(walltop+.31,r+.19),(walltop+.34,r+.37),(walltop+.535,r+.37),(walltop+.614,r+.291)],32)
 parapet(b,p,r+.28,walltop+.614,h-.73,0.,16,.564)
 # Iron beacon. The upper bowl sits just inside the westernmost guard.
 if not b.grey:
  b.axial('Bowl','iron',p,[(walltop+.614,.60),(h-1.13,.43),(h-.855,.392),(h-.57,.89),(h-.415,1.04)],16,decor=True)
  b.axial('Beacon','light',p,[(h-.415,.855),(h-.112,.61),(h+.092,.114)],12,decor=True)
 for a in [.25*pi,.75*pi,1.25*pi,1.75*pi]:
  u,t=plane(a)
  b.block('Batter','wall',p+u*(r+.09),z0,60.125,1.18,1.03,a,top=(.46,.81))
  b.block('Shoe','trim',p+u*(r+.09),60.125,60.60,.66,.94,a,True)
 return b
def bridge(b,site):
 p=center(site)
 b.select('GardenLoggia')
 wall=-57.+(p[1]-72.2)/9.8
 run0=p[0]+site[3]*math.cos(pi/8)
 a=np.array([run0,p[1]]);c=np.array([wall,p[1]]);d=3.586;z=walklevel
 # The pier follows the actual oblique side of the existing paving.
 assert c[0]>a[0]+2.6,(a,c)
 vault(b,a,c,z-.46,min(site[4],16.36),d,1,.733,2.026)
 belt(b,a,c,z-.46,z-.225,d+.118)
 # Route surface ends exactly on the terrace edge, not an overlapping pair of faces.
 plate=np.array([[a[0],a[1]-d/2],[c[0],c[1]-d/2],[c[0],c[1]+d/2],[a[0],a[1]+d/2]])
 # The supporting courses continue under the full stone Walk.
 b.layers('Walk','stone',[np.c_[plate,np.full(4,h)]for h in [z-.225,z]])
 # The western longitudinal walls each contain four open lights.
 for j in range(4):
  m=a+(c-a)*(j+.5)/4
  pitch=(c[0]-a[0])/4
  for side in [-1.,1.]:
   angle=side*pi/2.
   portal(b,'Arcade',m,angle,d/2-.596,d/2,pitch/2,pitch/2,z,z+6.78,z+2.34,z+5.71,.261,.55*pitch,'wall',.12,None,ns=7,relief=.103)
   ctr=m+[0.,side*(d/2-.174)]
   lantern(b,ctr,unit([1,0]),angle,z+5.04,z+5.87)
 belt(b,a,c,z+6.78,z+6.98,d+.187)
 spanwall(b,a,c,z+6.98,z+7.106,d+.056,'lead','Capping')
 for side in [-1.,1.]:
  off=np.array([0.,side*(d-.32)/2])
  spanwall(b,a+off,c+off,z+7.106,z+7.745,.32,'wall','Guard')
  belt(b,a+off,c+off,z+7.745,z+7.887,.43)
 for key,parts in b.data.items():
  if key.startswith('R3_GardenLoggia_'):
   for v,*_ in parts:
    # Adjust the ferrule and upper stone leaves with the same terminus as the treads.
    v[:,0]+=np.clip((v[:,0]-a[0])/(c[0]-a[0]),0,1)*(v[:,1]-p[1])/9.8
 return b
def build(site,grey=False):
 b=Store(grey);chamber(b,site);bridge(b,site)
 return b
