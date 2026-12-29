from trace import *
from math import sin,cos,pi,radians
cfg={'E':(-163,104,18)}
F=16.1;Q=.64;pitch=.08
class Plan:
 def __init__(s,k):
  s.k=k;x,y,t=cfg[k];s.mid=np.array([x,y]);s.axis=np.array([sin(radians(t)),-cos(radians(t))]);s.inland=s.axis[::-1]*[-1,1]
 def at(s,x,y):return s.mid+x*s.axis+y*s.inland
 def xy(s,t,r,b=-1):return s.at((37+r)*sin(t),b*(17+r)*cos(t))
 def data(s):
  return dict(center=s.mid,axis=s.axis,grass=[74,34],height=F,arc=[-Q,Q],standDepth=11,rows=12,waterBays=16,caps=[[*s.xy(t,12),z] for t,z in [(-.52,25.85),(.52,27.55)]],socket=[*s.at(-47.98,0),14.3],outward=-s.axis)
 def hit(s,v,pad):
  a=v[...,:2]-s.mid;x=np.abs(a@s.axis);y=np.abs(a@s.inland)
  return ((x/(41+pad))**2+(y/(21+pad))**2<1)|((x<31.8+pad)&((x/(53+pad))**2+(y/(33+pad))**2<1))|((x<48+pad)&(y<2.35+pad))
def build(s,grey,emit):
 def brick(n,xy,z,Z,m='wall',det=False):
  if det and grey:return
  emit(n,m,[[*a,h] for h in (z,Z) for a in xy])
 def box(n,a,b,r,R,z,Z,m='wall',det=False):
  brick(n,[p(a,r),p(b,r),p(b,R),p(a,R)],z,Z,m,det)
 def beam(n,a,b,w,m='wood',det=False):
  if grey and det:return
  a=np.array(a);b=np.array(b);d=b-a;d/=np.linalg.norm(d)
  x=np.cross(d,[0,0,1] if abs(d[2])<.95 else [1,0,0]);x*=w/2/np.linalg.norm(x);y=np.cross(d,x)
  emit(n,m,[t+h for t in (a,b)for h in (-x-y,x-y,x+y,-x+y)])
 def hc(a,b,r,R,z,Z,h,name,m='wall',det=False):
  if det and grey:return
  rad=(b-a)*24;c=(h**2-rad**2)/(2*rad)
  def arrow(t):return z+np.sqrt(max(0,(rad+c)**2-(abs((t-(a+b)/2)*48)+c)**2))
  ticks=np.linspace(a,b,13)
  for l,t in zip(ticks,ticks[1:]):
   emit(name,m,[[*p(u,v),w]for v in [r,R] for u,w in [(l,arrow(l)),(t,arrow(t)),(t,Z),(l,Z)]])
 def cap(t,w,H):
  def path(offset):return [p(t-j,12-k)for j,k in [(offset/49,offset),(-offset/49,offset),(-offset/49,-offset),(offset/49,-offset)]]
  for a in [t-w/49,t+w/49]:
   for r in [12-w,12+w]:box('TurretPosts',a-.004,a+.004,r-.19,r+.19,F,H-2.6,'wood')
  brick('Lintel',path(w+.23),H-2.84,H-2.59,'dark')
  brick('Eaves',path(w+.36),H-2.59,H-2.42,'trim',True)
  emit('Hips','slate',[[*a,z]for v,z in [(w+.37,H-2.43),(.53,H)]for a in path(v)])
  brick('Crown',path(.56),H,H+.09,'trim',True)
  for u in [t-w/49,t+w/49]:
   for r in [12-w,12+w]:beam('HipTrim',[*p(u,r),H-2.42],[*p(t+(u-t)*.53/w,12+(r-12)*.53/w),H],.09,'trim',True)
 # Ovoid core in strips across the field with an outer walk and no end seating.
 ticks=np.r_[np.linspace(-pi/2,-Q,33)[:-1],np.linspace(-Q,Q,65),np.linspace(Q,pi/2,33)[1:]]
 # Quads across the short axis. Split narrow end caps with a short flat seam.
 def both(t,r,c):return s.at((37+r)*sin(t),c*(17+r)*max(cos(t),.0004))
 for a,b in zip(ticks,ticks[1:]):
  rect=[both(t,0,c)for t,c in [(a,-1),(b,-1),(b,1),(a,1)]]
  brick('Core',rect,-3.8,F-.42,'dark')
  brick('Turf',rect,F-.42,F,'grass')
 for side in [-1,1]:
  def p(t,r):return s.xy(t,r,side)
  for a,b in zip(ticks,ticks[1:]):
   box('Apron',a,b,0,4,-4.5,F-.36,'dark')
   box('Walk',a,b,0,4,F-.36,F,'sand')
   if abs((a+b)/2)>Q:
    if (a+b)/2> -pi/2+.09:
     box('EndWall',a,b,3.77,4,F,F+.98,'wall')
     box('EndCoping',a,b,3.71,4.06,F+.98,F+1.08,'trim',True)
    box('EndString',a,b,4,4.1,F-.42,F-.18,'trim',True)
  # Sixteen structural bays with paired lancets above. Gallery remains open behind.
  for j in range(16):
   a=-Q+j*pitch;b=a+pitch;t=(a+b)*.5
   for l,h in zip(np.linspace(a,b,5),np.linspace(a,b,5)[1:]):
    if side<0:
     box('Retaining',l,h,4,11.75,-7.25,11.98,'dark')
     box('Gallery',l,h,4,15,11.98,12.4)
     box('InnerWall',l,h,4,9,12.4,F-.43)
     box('Deck',l,h,4,15,F-.43,F)
     box('Course',l,h,15,15.26,11.99,12.38,'trim',True)
     box('Course',l,h,15,15.22,F-.44,F+.03,'trim',True)
    else:
     box('HillBase',l,h,4,15,-3,F-.44,'dark')
     box('HillDeck',l,h,4,15,F-.44,F)
    box('BackRail',l,h,14.77,15,F,F+5.6,'wood')
    box('RailCap',l,h,14.72,15.12,F+5.6,F+5.77,'oak',True)
   if side<0:
    hc(a+.012,b-.012,13.35,15,10.04,11.98,1.69,'WaterArch')
    hc(a+.012,b-.012,15,15.15,10.04,11.88,1.69,'OuterRib','trim',True)
    hc(a+.012,b-.012,11.75,13.35,9.96,11.98,1.63,'Vault','dark')
    for l,h in [(a,t),(t,b)]:
     for u,v in [(l,l+.006),(h-.006,h)]:box('Piers',u,v,13.4,15,12.4,F-.43)
     box('Sill',l+.006,h-.006,13.4,15,12.4,13.35,'dark')
     hc(l+.006,h-.006,13.4,15,14.58,F-.43,.89,'Arcades')
     hc(l+.006,h-.006,15,15.09,14.58,F-.52,.89,'Archivolt','trim',True)
    for u in ([a,b]if j==15 else [a]):
     box('Foot',u-.016,u+.016,11.75,15.57,-7.25,-1.08,'dark')
     box('Base',u-.0135,u+.0135,11.75,15.34,-1.08,.64,'dark')
     box('Shaft',u-.012,u+.012,11.75,15,.64,11.98)
     box('Reed',u-.006,u+.006,15,15.38,.64,11.98,'wall',True)
     for z in [.64,9.87,11.79]:box('Impost',u-.009,u+.009,15,15.51,z,z+.17,'trim',True)
   # Timber rake. Four radial stair aisles split five seating blocks.
   aisle=j in (1,5,10,14)
   for r in [5.52,9.4,14.58]:
    z=F+.72+max(0,int((r-5.51)/.76))*.36
    box('Posts',a,a+.004,r-.085,r+.085,F,z,'wood')
   for u in [a,b-.003]:
    beam('Stringer',[*p(u,5.48),F+.47],[*p(u,14.65),F+4.68],.16)
   for i in range(12):
    y=5.5+.76*i;z=F+.72+.36*i
    if aisle:
     for l,h,H in [(y,y+.38,z-.18),(y+.38,y+.76,z)]:box('Treads',a,b,l,h,H-.23,H,'wood')
    else:
     for l,h in [(a,t),(t,b)]:
      box('Row',l,h,y,y+.76,z-.2,z,'wood')
      box('Seat',l,h,y+.39,y+.75,z,z+.4,'wood')
      box('Plank',l,h,y+.36,y+.76,z+.4,z+.46,'oak',True)
   if aisle:
    for i in [0,1]:box('Treads',a,b,4.74+i*.38,5.12+i*.38,F,F+(i+1)*.18,'wood')
   else:
    for u in [a+.003,b-.003]:box('Fence',u,u+.0025,5.49,5.6,F+.72,F+1.55,'wood',True)
    beam('Handrail',[*p(a,5.54),F+1.55],[*p(b,5.54),F+1.55],.11,'oak',True)
   for r in [15.14]:
    for l,h in [(a,b),(b,a)]:beam('Braces',[*p(l,r),F+.25],[*p(h,r),F+4.94],.19,'oak')
    box('Upright',a-.0026,a+.0026,14.98,15.32,F,F+5.74,'oak')
   if j in [0,15]:
    u=a if j==0 else b
    for i in range(12):
     y=5.5+i*.76;H=F+.72+.36*i
     box('RakeEdge',u-.002,u+.002,y,y+.76,H-.23,H+1.03,'wood')
    for r in [5.62,9.36,14.51]:
     box('Frame',u-.003,u+.003,r-.1,r+.1,F,F+.73+int((r-5.5)/.76)*.36,'wood')
    for r,R,z,Z in [(5.6,9.36,.7,2.52),(9.36,14.56,2.5,4.68)]:
     for i,h in [(r,R),(R,r)]:beam('Cross',[*p(u,i),F+.08],[*p(u,h),F+(Z if h==R else z)],.16,'oak')
  if side>0:
   for u in [-Q,Q]:box('Corner',u-.003,u+.003,4,5.5,F,F+1.04)
  if side<0:
   for u in [-Q,Q]:
    box('Return',u-.002,u+.002,9,13.4,12.4,13.47)
    box('EndPost',u-.005,u+.005,12.53,13.4,13.47,F-.43)
    box('Corner',u-.003,u+.003,4,5.5,F,F+1.04)
   cap(-.52,2.44,25.85);cap(.52,2.99,27.55)
 # North exit stair and socket across the break in the parapet.
 for a,b,z in [(-47.98,-44.58,14.3),(-41.18,-40.74,F)]+[(-41.18-(j+1)*.34,-41.18-j*.34,F-.18*(j+1))for j in range(10)]:
  for r,R,top,n in [(-1.8,1.8,z,'Access'),(-2.06,-1.8,z+1.03,'Cheek'),(1.8,2.06,z+1.03,'Cheek')]:
   brick(n,[s.at(t,v)for t,v in [(a,r),(b,r),(b,R),(a,R)]],-2,top)
 # Round sand areas, flush in perception. Only the detail pass carries markings.
 if not grey:
  for sign in [-1,1]:
   for a,b in zip(np.linspace(-1.568,1.568,61),np.linspace(-1.568,1.568,61)[1:]):
    brick('Sand',[s.at(sign*28.8+6.95*sin(t),c*7.2*cos(t)) for t,c in [(a,-1),(b,-1),(b,1),(a,1)]],F-.04,F+.008,'sand')
