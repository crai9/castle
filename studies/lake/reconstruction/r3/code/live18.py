from drum18 import *
from mason3 import unit
import shapely
from shapely.geometry import MultiPoint, Point
hood18=np.array([25.505,189.941,82.962])
chim18=np.array([-10.389,163.308,103.922])
def lanterns18(b):
 if b.grey:return
 b.select('S05')
 p=np.array(q18['S05'][:2])
 # Glowing bowls at the spring of the little cupola.
 for j in range(12):
  a=np.deg2rad(9.61+30*j);u,t=plane(a)
  if u[0]>.784:continue
  b.rod('LightCups','metal',xyz(p+u*3.644,103.028),xyz(p+u*3.947,103.384),.085,.197,n=8)
  b.rod('LightGlass','warm',xyz(p+u*3.947,103.378),xyz(p+u*3.941,103.47),.143,.121,n=7)
def vent18(b):
 b.select('Flue')
 # Keep a clear square throat through the coping. Check each corner against the roof.
 xy=chim18[:2]
 theta=pi/16;u,t=plane(theta)
 def rect(key,material,z,h,r,ins=.145):
  b.layers(key,material,[[xyz(xy+rr*(u*x+t*y),zz)for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]for rr,zz in [(ins,z),(r,z),(r,h),(ins,h)]],True)
 rect('Stack','wall',100.493,103.648,.309)
 rect('Boot','lead',100.64,101.361,.348,.294)
 rect('Neck','coping',103.648,103.729,.357)
 rect('Cowl','dark',103.729,chim18[2],.401)
 if not b.grey:rect('Lip','trim',103.794,103.855,.428,.379)
 # Slate overlays lap onto the chimney apron.
 for sign in [-1.,1.]:
  b.block('Grille','iron',xy+u*sign*.053,103.864,103.893,.031,.361,theta,True)
def hoodwork18(b):
 b.select('Cowl');p=hood18[:2]
 v=np.array(q18['left'][:2])
 y=unit(p-v);t=np.array([-y[1],y[0]]);a=np.arctan2(y[1],y[0])
 # Two eccentric conic rings form the sloping support. The foot is keyed
 # into the NORTH face of the older landing, above the entire arched span.
 N=16
 levels=[(3.065,77.665,.286),(3.489,78.294,.562),(4.098,78.887,1.031),(np.linalg.norm(p-v),79.176,1.282)]
 b.layers('Corbel','wall',[np.c_[v+y*d+ringpoints(N,r,a),np.full(N,z)]for d,z,r in levels])
 b.cyl('Seat','trim',p,79.176,79.391,1.388,1.367,N,a)
 towerwall(b,p,1.229,.848,8,a,79.391,80.094,[(79.391,80.094,.173,79.529,79.843,.133,.08,1,dict(glass='recess',ns=6,use=lambda j:j in [0,2,6]))])
 b.cyl('Cornice','trim',p,80.094,80.245,1.239,1.364,N,a)
 dome(b,p,80.245,81.744,1.354,N,a,spike=.295)
 b.rod('Pike','metal',xyz(p,81.504),xyz(p,hood18[2]),.117,.046,n=8,decor=False)
 b.rod('Pike','metal',xyz(p,81.902),xyz(p,82.215),.186,.101,n=9)
 # Freestanding weather vane on an offset iron spindle.
 for sign in [-1.,1.]:
  b.rod('Feathers','metal',xyz(p,82.22),xyz(p+t*sign*.254,82.792),.081,.031)
  b.rod('Feathers','metal',xyz(p,82.113),xyz(p+t*sign*.303,82.492),.081,.027)
def extensions18(b):
 hoodwork18(b);vent18(b);lanterns18(b)
def setup18(d=model15.d12,leaves=False):
 move,forms=setup17(d,leaves)
 def augment(grey):
  a=forms(grey)
  b=next(t for t in a if 'R3_S04_Roof'in t.data)
  masonry18(b);extensions18(b)
  return a
 return move,augment
def overlay18(grey=False):
 b=Store(grey).select('S04');north3.head(b,q18['S04']);masonry18(b);extensions18(b)
 return b.model()
def pilot18(grey=False,old=None):
 if old is None:old=detail('Arcade17',grey)
 return combine(select(old,lambda n:not n.startswith('R3_S04_')),overlay18(grey))
def poly18(g,k,z=None):
 p=g['v'][indices(g,k)]
 if z is not None:p=p[np.abs(p[:,2]-z)<.001]
 return MultiPoint(p[:,:2]).convex_hull
def feet18(g,grey=False):
 t=select(g,lambda n:n in ['R3_Flanker_Roof'])
 p=g['v'][indices(g,'R3_Flue_Stack')]
 p=p[(p[:,2]<100.6)&(np.linalg.norm(p[:,:2]-chim18[:2],axis=1)>.4)]
 height=Field(t)(p[:,:2])
 print('flue penetration',np.round(height-100.493,3))
 assert len(p)==4 and np.all(np.isfinite(height)) and min(height)>100.63
 f=poly18(g,'R3_Cowl_Corbel',77.665)
 wall=poly18(g,'R3_Chimes_Shaft',78.56)
 ring=poly18(g,'R3_Cowl_Corbel',79.176)
 inside=ring.intersection(poly18(g,'R3_Chimes_Balcony')).area/ring.area
 foot=wall.intersection(f).area/f.area
 clear=poly18(g,'R3_ChimeLink_Arch').distance(poly18(g,'R3_Cowl_Corbel'))
 h=g['v'][indices(g,'R3_ChimeLink_Arch')][:,2].max()
 above=77.665-h
 core=MultiPoint(np.array(q18['left'][:2])+ringpoints(8,3.371,np.deg2rad(51.8)-pi/8)).convex_hull
 domeclip=core.intersection(poly18(g,'R3_Cowl_Roof')).area
 print('cowl contact', np.round([foot,inside,above,clear,domeclip],4))
 assert foot>.85 and above>.321 and domeclip<.004
 return dict(flue=height-100.493,shaft_fraction=foot,original_floor_overlap=inside,chime_arch_vertical_margin=above,shaft_overlay_m2=domeclip)
def make18(folder='Crown18',tag='p18'):
 prepare17(folder,tag,ctor=setup18,extra=dict(hood=hood18,chimney=chim18,courses=heights18,dormers=proposal18(),lights=lightspec18),desc='North drum with chamber, five cut-in dormers, vent, projecting belfry hood')
if __name__=='__main__':
 if sys.argv[1:]==['trial']:
  for grey in [False,True]:
   g=pilot18(grey)
   if not grey:
    for n,box in [('wide',[1389,1,2171,1170]),('close',[96,916,662,1413]),('up',[478,668,1023,1373]),('up',[1232,94,2010,1123])]:
     diag(g,'experiment18'+str(box[0]),n,pairs15()['core'][n],619,box)
   feet18(g,grey)
 else:make18(*sys.argv[1:])
