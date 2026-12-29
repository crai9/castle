"""East wing with a 30-degree turn into the stair. First gallery lower register based
on five arch-head readings from the lawn and four repeated points of light from the lake."""
from mason3 import *
import battlement15 as base
from battlement15 import ledge,stile,lay,turning,ringwall,roundhouse,da,si,co,norb,z0,z1,z2,connector
from siting17 import DX17,D17,stage17
arc17=np.array([-6.014,-3.21,-.962,1.296,5.424])
heights17=np.array([64.218,64.408,64.421,64.407,64.232])
lantern17=np.array([[-5.47,63.18],[-1.441,63.006],[1.838,63.016],[5.544,62.704]])
buttresses17=[-4.56,2.461]
def elbow17(X):
 phi,c,u,t,a,b=stage17(X)
 axis=phi+pi-da
 e,w=plane(axis)
 join=b+e*X[9]*co
 start=c+u*4.*X[4]
 return start,u,t,b,e,w,axis,join
def porch17(b,X):
 o,u,t,at,e,w,alpha,h=elbow17(X)
 # Continue both courses around the change in angle. The turret entrance spans three
 # facets on the outside. A horizontal landing is preserved at the inside.
 d=X[7];r=X[9]
 width=1.233
 connector(b,at,alpha,r,width,z0,z2)
 quad=[o-t*d,h+w*width,h-w*width,o+t*d]
 assert min((np.array(quad)[1:3]-o)@u)>.05
 lay(b,'Knuckle','wall',quad,38.86,z0)
 for z in (z1,z2):
  lay(b,'Landing','stone',quad,z-.286,z)
 for sign in (-1.,1.):
  def flank(width1,width2):
   return [o+t*d*sign,h-w*width*sign,h-w*width2*sign,o+t*width1*sign]
  lay(b,'Knuckle','wall',flank(d-.512,1.033),z0-.007,z2+.758)
  lay(b,'Coping','coping',flank(d-.576,.997),z2+.752,z2+.852,True)
  for z in [60.052,64.734,68.462]:
   lay(b,'Coping','trim',flank(d-.578,.955),z,z+.081,True)
def mantel17(b,X):
 phi,p,u,t,a,q=stage17(X)
 for c,angle,r,H,east in [(a,phi,X[8],X[5],False),(q,phi+pi-da,X[9],X[6],True)]:
  b.select('ScreenEast'if east else'ScreenWest')
  # Keep above the topmost embrasure and below the open battlement walk.
  under=z2-.089
  for j in range(5,norb*3-4):
   g=angle+j*(da/3.)
   side=(g-angle+da*.5)%da-da*.5;rim=(r*co)/cos(side)
   d,l=plane(g)
   b.block('Brackets','trim',c+d*(rim+.008),under-.624,under,.468,.254,g,True,top=(1.48,1.19))
  for j in range(2,norb-1):
   th=angle+j*da;d,l=plane(th)
   if not east or j in (1,norb-1):
    upper=under+.147
   else:upper=under+.41
   # Each piece returns along the meeting radius and has a small outward drip.
   def course(r0,r1,h):
    return [xyz(c+v*plane(th+k*da*.5)[0],h)for v,k in [(r0,-1),(r1,-1),(r1,1),(r0,1)]]
   for h,H2,width in [(under-.088,under+.104,.347),(under+.096,upper+.048,.287)]:
    b.layers('Ledge','coping',[course(r-.091,r+width,h),course(r-.091,r+width,H2)],decor=True)
   if east:
    b.layers('Weathering','lead',[course(r-.007,r+.32,upper+.037),course(r-.007,r+.048,upper+.527)],decor=True)
def treatment17(b,X):
 # Lower tracery, inset window lights and a coherent row of arches on the courtyard face.
 phi,p,u,t,a,c=stage17(X)
 d=X[7];L=4*X[4]
 border=np.r_[-L,-4.568,-2.119,.159,3.37,L]
 def slab(name,m,x0,x1,z,h,front=True):
  side=-1 if front else 1
  b.block(name,m,p+u*(x0+x1)*.5+t*side*(d-.2895),z,h,x1-x0,.579,phi)
 for j,(x,H) in enumerate(zip(arc17,heights17)):
  centre=p+u*x;gap=min(x-border[j],border[j+1]-x)
  span=[1.611,1.417,1.404,1.309,1.332][j]
  portal(b,'ArrowLoops',centre,phi-pi/2,d-.578,d,gap,gap,z0,z1-.286,z0+.576,H-.994,.994,span,'wall',.892,'glass',1,ns=12,relief=.144,splay=.079,windows=(2 if j<4 else 1))
  for l,r in [(border[j],x-gap),(x+gap,border[j+1])]:
   if r-l>.001:slab('Spandrel','wall',l,r,z0,z1-.286)
 for j in range(4):
  pitch=X[4]
  centre=p+u*((j-1.5)*2*pitch)
  portal(b,'CourtSide',centre,phi+pi/2,d-.578,d,pitch,pitch,z0,z1-.286,z0+1.12,z0+2.84,.59,.821,'wall',.49,'glass',2,ns=8,relief=.13)
 if not b.grey:
  for offset,h in lantern17:
   light=p-t*(d+.192)+u*offset
   b.block('Ledges','iron',light+t*.132,h-.276,h-.213,.18,.467,phi,True)
   b.cyl('Sconces','iron',light,h-.222,h-.143,.065,.134,N=8,decor=True)
   b.cyl('Lantern','gold',light,h-.149,h+.148,.123,.097,N=8,decor=True)
   b.cyl('Sconces','iron',light,h+.139,h+.226,.138,.029,N=8,decor=True)
def build17(X,grey=False):
 phi,p,u,t,a,c=stage17(X)
 b=Store(grey)
 front17(b,X)
 roundhouse(b,a,phi,X[8],X[5],X[7],False)
 bend17(b,c,phi+pi-da,X[9],X[6],X[7],True,X)
 mantel17(b,X)
 return b

def bend17(b,p,a,r,h,d,east,X):
 b.select('ScreenEast'if east else 'ScreenWest')
 ledge(b,p,r,a,38.68 if east else 51.18,z0,not east)
 for n,(z,top) in enumerate([(z0,z1),(z1,z2)]):
  ringwall(b,p,a,r,z,top if east else top-.286,n,east)
  if not east:b.cyl('Floors','stone',p,top-.286,top,r,N=norb,phi=a-da*.5)
  # No blind transverse wall between the gallery and the stair.
 porch17(b,X)
 if east:turning(b,p,a,r)
 # The rooftop walk is open at the junction. Crenels stand above a continuous low guard.
 guard=h-.942
 for j in range(-5,7):
  if abs(j)<=1:stile(b,p,a,r,j,z2,guard,guard,1.035,True)
  else:
   u,t=plane(a+j*da);poly=[p+u*rad*co+t*si*sign*rad for rad,sign in [(r-.59,-1),(r,-1),(r,1),(r-.59,1)]]
   lay(b,'Crown','wall',poly,z2,guard)
  if j!=0:
   at=a+j*da;u,t=plane(at);v=p+u*(r*co-.285)
   b.block('Merlon','wall',v,guard,h,.563,.858 if east else .793,at)
   b.block('Copes','coping',v,h,h+.092,.651,.943 if east else .881,at,True)
   if j not in (-1,1):
    b.block('Copes','trim',v,guard-.127,guard,.736,r*si*2+.02,at,True)
 if not b.grey:
  for z in ((56.83,60.34,64.66,66.07,guard-.42) if east else (60.28,64.62,66.13,guard-.32)):
   # Skip the connecting facets to preserve all portals.
   for j in range(-4,6):
    if j in [-1,0,1]:continue
    if not east and (j in [3,4,5]and 60.6<z<63.9):continue
    ang=a+j*da;u,v=plane(ang)
    b.block('Belt','trim',p+u*(co*r+.031),z,z+.126,.173,si*r*2+.083,ang,True)
    if z>65.:b.block('Weathering','coping',p+u*(co*r+.056),z+.126,z+.206,.151,si*r*2+.048,ang,True,top=(.56,1.))

def front17(b,X):
 b.select('ScreenCourt')
 x,y,rot,z,pitch,l,r,d,ra,rb=X;phi,p,u,t,a,c=stage17(X);L=pitch*4
 b.block('Foot','wall',p,38.94,z0,2*L,2*d,phi)
 # Upper floor and roof are empty behind real reveals.
 for at in [z1,z2]:
  b.block('Floors','stone',p,at-.286,at,L*2,2*d,phi)
 for j in range(8):
  centre=p+u*((j-3.5)*pitch)
  portal(b,'LanternWalk',centre,phi-pi/2,d-.509,d,pitch*.5,pitch*.5,z1,z2-.286,z-.689,z+.164,.442,.817,'wall',.049,'warm'if j in [1,3,6,7]else'glass',2,ns=12,relief=.153,splay=.04)
  if not b.grey:
   # Lead rounds reflected in the reveals. Small lanterns stand on brackets just inside the opening.
   top=centre-t*(d-.093)
   foot=z-.69
   for qx in [-.115,.115]:
    b.block('Leads','iron',top+u*qx,foot+.006,z+.506,.024,.048,phi,True)
   b.block('Leads','iron',top,z-.296,z-.258,.787,.038,phi,True)
   if j in (1,3,4,6):
    v=top-t*.042+u*(.115 if j in (1,4) else -.115)
    b.cyl('LanternBase','iron',v,foot,foot+.223,.126,.054,N=8,decor=True)
    b.cyl('LanternGlass','gold',v,foot+.223,foot+.528,.084,.095,N=8,decor=True)
    b.cyl('LanternTop','iron',v,foot+.528,foot+.627,.12,.01,N=8,decor=True)
  portal(b,'CourtSide',centre,phi+pi/2,d-.509,d,pitch*.5,pitch*.5,z1,z2-.286,z1+1.006,z1+2.48,.651,.884,'wall',.71,'glass',2,ns=8,relief=.121,splay=.04)
 treatment17(b,X)
 for i in [-1.,1.]:
  cen=p+t*(d-.242)*i
  b.block('Battlement','wall',cen,z2,z2+.599,2*L,.484,phi)
  b.block('Coping','coping',cen,z2+.545,z2+.628,2*L,.594,phi,True)
  count=11
  for j in range(count):
   v=cen+u*((j+.5)*L*2/count-L)
   b.block('Merlons','wall',v,z2+.599,z2+1.097,.693,.484,phi)
   b.block('Caps','coping',v,z2+1.097,z2+1.188,.79,.571,phi,True)
  if not b.grey:
   for h,dx in [(59.975,.184),(60.311,.104),(64.79,.145),(64.934,.082),(68.617,.135)]:
    b.block('Bands','trim',p+t*(d+dx*.31)*i,h,h+.172,2*L,dx*1.13,phi,True)
   for j in range(32):
    pt=cen+u*((j+.5)*L/16-L)+t*.332*i
    b.block('Corbels','trim',pt,68.149,68.604,.279,.258,phi,True,top=(1.19,1.8))
 for dx in buttresses17:
  centre=p+u*dx-t*(d+.244)
  b.block('Buttress','wall',centre-t*.22,38.41,z0-.216,1.33,1.161,phi,top=(.705,.76))
  b.block('Offsets','trim',centre-t*.159,z0-.216,z0+.208,1.026,.996,phi,top=(.89,.77))
  b.block('Flanks','wall',centre,z0+.208,z1-.158,.854,.712,phi)
  b.block('Hoods','trim',centre,z1-.158,z1+.058,1.01,.821,phi,True)
  b.block('Cap','stone',centre,z1+.045,z1+.358,.927,.741,phi,top=(.86,.334))
