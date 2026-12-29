"""The eight-arch south curtain, two batteries and east stair.
Local dimensions shared between the detail and layout generators. No world camera offsets."""
from mason3 import *
z0=60.60
z1=64.92
z2=68.88
norb=12
da=2*pi/norb
co,si=cos(da*.5),sin(da*.5)
thick=.512
def stations(X):
 x,y,rot,z,pitch,l,r,d,ra,rb=X
 angle=rot*pi/180;u,t=plane(angle)
 q=np.array([x,y])+t*d
 return angle,q,u,t,q-(4*pitch+ra*co)*u,q+(4*pitch+rb*co)*u
def cut(v,d,dist):
 xy=np.asarray(v);res=[];d=np.asarray(d)
 for i,w in enumerate(xy):
  v=xy[i-1];u=v@d-dist;y=w@d-dist
  if u*y<0:res.append(v+(w-v)*u/(u-y))
  if y>=0:res.append(w)
 return np.array(res)
def lay(b,tag,m,v,z,h,deco=False):
 xy=np.asarray(v)
 b.layers(tag,m,[np.c_[xy,np.full(len(xy),s)]for s in (z,h)],False,deco)
def ledge(b,p,rad,a,z,h,left=False):
 # Abut the existing plateau at y=-14, never lay a second surface across its top.
 v=p+ringpoints(norb,rad,a-da*.5)
 if left:v=cut(v,[0,-1],14.)
 lay(b,'Foot','wall',v,z,h)
def stile(b,p,a,r,j,z,h,lo,span,deck=False):
 # A portal spans up to three facets. Both inner and outer angles are cut at a common width.
 u,t=plane(a+j*da);d,w=plane(a);inner=r-thick
 poly=np.array([p+u*rad*co+t*sign*rad*si for rad,sign in [(inner,-1),(r,-1),(r,1),(inner,1)]])
 if not deck:lay(b,'Head','wall',poly,lo,h)
 for side in (-1,1):
  pt=cut(poly,w*side,p@w*side+span)
  if len(pt)>2:lay(b,'Jambs','wall',pt,z,min(h,lo))
 if not deck and abs(j)<.05:
  b.block('Lintels','trim',p+u*(r*co+.026),lo,lo+.205,.172,span*2+.22,a,True)
def connector(b,p,axis,r,far,z,h,gap=1.035):
 # Longitudinal side walls meet a polygonal drum, including the cutbacks on the adjoining facets.
 u,t=plane(axis);s=r*si;base=r*co
 for sign in [-1.,1.]:
  x=min(s,gap);d=max(x,gap);v=base-(d-s)*math.tan(da)
  outer=base-(far-s)*math.tan(da)
  xy=[(base,d),(base,far),(outer,far),(v,d)]
  q=np.array([p+u*n+t*m*sign for n,m in xy]);lay(b,'CheekReturn','wall',q,z,h)
  # Paving follows the polygon instead of jumping from its face to the flat threshold.
  tri=np.array([p+u*n+t*m*sign for n,m in [(base,s),(base,d),(v,d)]])
  for top in (z0,z1,z2):lay(b,'Threshold','stone',tri,top-.26,top)
def ringwall(b,p,a,r,z,h,level,east=False):
 inner=r-thick
 for j in range(-5,7):
  ang=a+j*da
  if abs(j)<=1:
   stile(b,p,a,r,j,z,h,z+(3.365 if level==0 else 3.022),1.035)
  elif j in (3,4,5) and level==0 and not east:
   stile(b,p,a+4*da,r,j-4,z,h,z+3.08,.975)
  elif j in ((2,3,4,6,-4,-2)if east else(-2,-3,-4,6,3)):
   use=(j==3 if east else j==-3)
   sill=z+(1.73 if level==0 else 1.51)
   if level==0:sill+=.5
   glass=('warm' if use else 'glass' if j in (-3,2) else 'recess')
   portal(b,'Shell',p,ang,inner*co,r*co,r*si,inner*si,z,h,sill,sill+(.69 if level==0 else .865),.275,.54 if level else .441,'wall',.12,glass,2,ns=8,relief=.097,splay=.028)
  else:
   u,t=plane(ang);xy=[p+u*rad*co+t*sign*rad*si for rad,sign in [(inner,-1),(r,-1),(r,1),(inner,1)]]
   lay(b,'Shell','wall',xy,z,h)
def arc(b,l,mat,p,a,e,r,R,z,h,n,decor=False,follow=None):
 # Fan of independent closed sectors including the landing across the polygonal drum entry.
 for i in range(n):
  x=a+(e-a)*i/n;y=a+(e-a)*(i+1)/n
  def at(q,rad):return p+rad*plane(q)[0]
  def o(q):return at(q,R if follow is None else follow(q))
  lay(b,l,mat,[at(x,r),o(x),o(y),at(y,r)],z,h,decor)
def turning(b,p,a,r):
 start=math.radians(45.)
 r0=.821;r1=2.569
 b.cyl('Newel','stone',p,z0,z2+1.14,r0+.003,N=36,phi=a)
 b.cyl('Cap','coping',p,z2+1.14,z2+1.26,r0+.075,N=36,phi=a,decor=True)
 def outside(th):
  delta=(th-a+da*.5)%da-da*.5
  return (r*co)/math.cos(delta)
 for i,(z,h,n) in enumerate([(z0,z1,24),(z1,z2,22)]):
  turn=(2*pi-2*start)/n
  rise=(h-z)/n
  assert abs(rise-.18)<.00001
  for j in range(n):
   phi=a+start+j*turn;level=z+(j+1)*rise
   arc(b,'Treads','stone',p,phi,phi+turn,r0,r1,level-.384,level,2)
   if not b.grey:
    u,t=plane(phi)
    b.block('Nose','trim',p+u*((r0+r1)/2)+t*.034,level-.077,level-.005,r1-r0,.102,phi,True)
    # Consistent rail height across both turns.
    l=p+u*(r1-.085);m=p+plane(phi+turn)[0]*(r1-.085)
    b.rod('Balusters','iron',xyz(l+t*.032,level-.078),xyz(l+t*.032,level+1.0),.035)
    b.rod('Rail','iron',xyz(l,level+1.),xyz(m,level+1.+(rise if j<n-1 else .0)),.042,n=8)
  arc(b,'Landing','stone',p,a-start,a+start,r0,r*co,h-.321,h,18,follow=outside)
  # The slender closing string bears on the inside wall up to the upper embrasures.
  for j in range(3,21):
   phi=a+j*da*.5
   arc(b,'String','wall',p,phi,phi+da*.5,r1,r*co,h-.305,h,3,follow=lambda q:outside(q)-thick*co/cos((q-a+da*.5)%da-da*.5))
 if not b.grey:
  u,t=plane(a+start)
  for z in (z0,z1,z2):
   alpha=a+start if z<z2 else a-start
   end=p+plane(alpha)[0]*(r1-.085)
   if z<z2:b.rod('Rail','iron',xyz(end,z+1.18),xyz(p+plane(alpha-.126)[0]*(r1-.12),z+1.),.042,n=8)
   if z==z2:
    for j in range(8):
     l=plane(a+start)[0];x=r0+j*(r1-r0)/7.
     b.rod('Balusters','iron',xyz(p+l*x,z-.04),xyz(p+l*x,z+1.10),.032)
    b.rod('Rail','iron',xyz(p+l*r0,z+1.10),xyz(p+l*r1,z+1.10),.047,n=8)
def roundhouse(b,p,a,r,h,d,east=False):
 b.select('ScreenEast'if east else 'ScreenWest')
 ledge(b,p,r,a,38.68 if east else 51.18,z0,not east)
 for n,(z,top) in enumerate([(z0,z1),(z1,z2)]):
  ringwall(b,p,a,r,z,top if east else top-.286,n,east)
  if not east:b.cyl('Floors','stone',p,top-.286,top,r,N=norb,phi=a-da*.5)
  # No blind transverse wall between the gallery and the stair.
 connector(b,p,a,r,d,z0,z2)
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
def straight(b,X):
 b.select('ScreenCourt')
 x,y,rot,z,pitch,l,r,d,ra,rb=X;phi,p,u,t,a,c=stations(X);L=pitch*4
 b.block('Foot','wall',p,38.94,z0,2*L,2*d,phi)
 # Upper floor and roof are empty behind real reveals.
 for at in [z1,z2]:
  b.block('Floors','stone',p,at-.286,at,L*2,2*d,phi)
 for j in range(8):
  centre=p+u*((j-3.5)*pitch)
  portal(b,'LanternWalk',centre,phi-pi/2,d-.509,d,pitch*.5,pitch*.5,z1,z2-.286,z-.866,z+.205,.578,.947,'wall',.049,'warm'if j in [1,3,6,7]else'glass',2,ns=12,relief=.153,splay=.04)
  if not b.grey:
   # Lead rounds reflected in the reveals. Small lanterns stand on brackets just inside the opening.
   top=centre-t*(d-.093)
   foot=z-.87
   for qx in [-.115,.115]:
    b.block('Leads','iron',top+u*qx,foot+.006,z+.692,.024,.048,phi,True)
   b.block('Leads','iron',top,z-.313,z-.275,.895,.038,phi,True)
   if j in (1,3,4,6):
    v=top-t*.042+u*(.115 if j in (1,4) else -.115)
    b.cyl('LanternBase','iron',v,foot,foot+.223,.126,.054,N=8,decor=True)
    b.cyl('LanternGlass','gold',v,foot+.223,foot+.528,.084,.095,N=8,decor=True)
    b.cyl('LanternTop','iron',v,foot+.528,foot+.627,.12,.01,N=8,decor=True)
  portal(b,'CourtSide',centre,phi+pi/2,d-.509,d,pitch*.5,pitch*.5,z1,z2-.286,z1+1.006,z1+2.48,.651,.884,'wall',.71,'glass',2,ns=8,relief=.121,splay=.04)
 for j in range(4):
  centre=p+u*((j-1.5)*2*pitch)
  portal(b,'ArrowLoops',centre,phi-pi/2,d-.578,d,pitch,pitch,z0,z1-.286,z0+.538,z0+2.559,1.033,1.806,'wall',.628,'glass',2,ns=10,relief=.162,splay=.071,windows=2)
  if not b.grey:
   # Separate lamps recessed behind the tall lower arches.
   light=centre-t*(d-.092)+u*.226
   b.block('Ledges','iron',light-u*.122,63.196,63.243,.409,.183,phi,True)
   b.cyl('Sconces','iron',light,63.226,63.379,.238,.127,N=8,decor=True)
   b.cyl('Lantern','gold',light,63.379,63.774,.168,.107,N=8,decor=True)
   b.cyl('Sconces','iron',light,63.774,63.902,.189,.042,N=8,decor=True)
  portal(b,'CourtSide',centre,phi+pi/2,d-.578,d,pitch,pitch,z0,z1-.286,z0+1.12,z0+2.84,.59,.821,'wall',.49,'glass',2,ns=8,relief=.13)
 for i in [-1.,1.]:
  cen=p+t*(d-.242)*i
  b.block('Battlement','wall',cen,z2,z2+.599,2*L,.484,phi)
  b.block('Coping','coping',cen,z2+.545,z2+.628,2*L,.594,phi,True)
  count=11
  for j in range(count):
   v=cen+u*((j+.5)*L*2/count-L)
   b.block('Merlons','wall',v,z2+.599,z2+1.258,.693,.484,phi)
   b.block('Caps','coping',v,z2+1.258,z2+1.349,.79,.571,phi,True)
  if not b.grey:
   for h,dx in [(59.975,.184),(60.311,.104),(64.79,.145),(64.934,.082),(68.617,.135)]:
    b.block('Bands','trim',p+t*(d+dx*.31)*i,h,h+.172,2*L,dx*1.13,phi,True)
   for j in range(32):
    pt=cen+u*((j+.5)*L/16-L)+t*.332*i
    b.block('Corbels','trim',pt,68.149,68.604,.279,.258,phi,True,top=(1.19,1.8))
 for j in [-1,1]:
  centre=p+u*(2*pitch*j)-t*(d+.244)
  b.block('Buttress','wall',centre-t*.22,38.41,z0-.216,1.33,1.161,phi,top=(.705,.76))
  b.block('Offsets','trim',centre-t*.159,z0-.216,z0+.208,1.026,.996,phi,top=(.89,.77))
  b.block('Flanks','wall',centre,z0+.208,z1+.323,.854,.712,phi)
  b.block('Hoods','trim',centre,z1+.323,z1+.534,1.01,.821,phi,True)
  b.block('Cap','stone',centre,z1+.494,z1+.895,.927,.741,phi,top=(.86,.334))
def build15(X,grey=False):
 b=Store(grey);phi,q,u,t,a,c=stations(X)
 straight(b,X)
 roundhouse(b,a,phi,X[8],X[5],X[7],False)
 roundhouse(b,c,phi+pi,X[9],X[6],X[7],True)
 return b
