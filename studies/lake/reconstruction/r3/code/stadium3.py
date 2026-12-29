"""Field and stands in full metres. Inherit the previous hand-built arcade and re-dimension its banks independently."""
from site3 import *
from math import sin,cos,pi,radians
from mason3 import skinfaces
survey=read(A/'field-1.5.json')
B=np.array(survey['b']);field_cam={k:np.array(v) for k,v in survey['stations'].items()}
FF=B[3];T=55.5;U=25.5;Q=.64;pitch=.08
F=16.1
# All original component heights above the field remain relative to F. Stone foundations below water are keyed independently.
class Plan:
 def __init__(s,b=B):
  s.mid=b[:2];s.axis,s.inland=axis(b[2]);s.b=b
 def at(s,x,y):return s.mid+x*s.axis+y*s.inland
 def xy(s,t,r,b=-1):
  # Both ends must meet the common 4 m split at the axis. Wider water-side
  # stands stop at ±0.64. Ease the apron to 4 m before the open stair.
  fade=max(0.,min(1.,(1.375-abs(t))/.553))
  w=r*(1.+.5*fade*fade*(3.-2.*fade) if b<0 else 1.)
  return s.at((T+w)*sin(t),b*(U+w)*cos(t))
 def local(s,v):return (np.array(v)[...,:2]-s.mid)@axis(s.b[2]).T
 def pos(s,a,r,z):return np.r_[s.at(a,r),z]
 def socket(s):return s.pos(-T-10.98,0,FF-1.8)
p3=Plan()
def stand(store):
 seen=set()
 def emit(n,m,vs):
  x=np.array(vs,dtype=float)
  key=tuple(sorted(tuple(r) for r in np.round(x,6)))
  assert key not in seen,n
  seen.add(key)
  # Keep the base stone under the water and the plinth at the waterline.
  z=x[:,2]
  if n in ('Impost','Base','Shaft','Reed'):z[z>1.1]+=FF-F
  elif n!='Foot':z[z>0]+=FF-F
  z[z<-1.99]=-8.38
  store.add(n,m,x,skinfaces(4,2),decor=n in TRIM)
 store.select('Field')
 build(p3,store.grey,emit)
 return len(seen)
TRIM=set(['Eaves','Crown','HipTrim','EndCoping','EndString','Course','RailCap','OuterRib','Archivolt','Reed','Impost','Plank','Fence','Handrail','Sand'])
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
  rad=(b-a)*38;c=(h**2-rad**2)/(2*rad)
  def arrow(t):return z+np.sqrt(max(0,(rad+c)**2-(abs((t-(a+b)/2)*48)+c)**2))
  ticks=np.linspace(a,b,13)
  for l,t in zip(ticks,ticks[1:]):
   emit(name,m,[[*p(u,v),w]for v in [r,R] for u,w in [(l,arrow(l)),(t,arrow(t)),(t,Z),(l,Z)]])
 def cap(t,w,H):
  def path(offset):return [p(t-j,12-k/1.5)for j,k in [(offset/73.5,offset),(-offset/73.5,offset),(-offset/73.5,-offset),(offset/73.5,-offset)]]
  for a in [t-w/73.5,t+w/73.5]:
   for r in [12-w/1.5,12+w/1.5]:box('TurretPosts',a-.004,a+.004,r-.135,r+.135,F,H-2.6,'wood')
  brick('Lintel',path(w+.23),H-2.84,H-2.59,'dark')
  brick('Eaves',path(w+.36),H-2.59,H-2.42,'trim',True)
  emit('Hips','slate',[[*a,z]for v,z in [(w+.37,H-2.43),(.53,H)]for a in path(v)])
  brick('Crown',path(.56),H,H+.09,'trim',True)
  for u in [t-w/73.5,t+w/73.5]:
   for r in [12-w/1.5,12+w/1.5]:beam('HipTrim',[*p(u,r),H-2.42],[*p(t+(u-t)*.53/w,12+(r-12)*.53/w),H],.09,'trim',True)
 # Ovoid core in strips across the field with an outer walk and no end seating.
 ticks=np.r_[np.linspace(-pi/2,-Q,33)[:-1],np.linspace(-Q,Q,65),np.linspace(Q,pi/2,33)[1:]]
 # Quads across the short axis. Split narrow end caps with a short flat seam.
 def both(t,r,c):return s.at((T+r)*sin(t),c*(U+r)*max(cos(t),.0004))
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
    box('BackRail',l,h,14.77,15,F,F+(7.8 if side<0 else 5.6),'wood')
    box('RailCap',l,h,14.72,15.12,F+(7.8 if side<0 else 5.6),F+(7.97 if side<0 else 5.77),'oak',True)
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
   sc=1.5 if side<0 else 1.
   rows=int(12*sc)
   run=.76/sc
   rake=(rows-1)*.36+.72
   ceiling=rake+.92
   aisle=j in (1,5,10,14)
   for r in [5.52,9.4,14.58]:
    z=F+.72+max(0,int((r-5.51)/run))*.36
    box('Posts',a,a+.004,r-.085,r+.085,F,z,'wood')
   for u in [a,b-.003]:
    beam('Stringer',[*p(u,5.48),F+.47],[*p(u,14.65),F+rake],.16)
   for i in range(rows):
    y=5.5+run*i;z=F+.72+.36*i
    if aisle:
     for l,h,H in [(y,y+run/2,z-.18),(y+run/2,y+run,z)]:box('Treads',a,b,l,h,H-.23,H,'wood')
    else:
     for l,h in [(a,t),(t,b)]:
      box('Row',l,h,y,y+run,z-.2,z,'wood')
      box('Seat',l,h,y+run-.37/sc,y+run-.01/sc,z,z+.4,'wood')
      box('Plank',l,h,y+run-.40/sc,y+run,z+.4,z+.46,'oak',True)
   if aisle:
    for i in [0,1]:box('Treads',a,b,5.5-run+i*run/2,5.5-run/2+i*run/2,F,F+(i+1)*.18,'wood')
   else:
    for u in [a+.003,b-.003]:box('Fence',u,u+.0025,5.49,5.6,F+.72,F+1.55,'wood',True)
    beam('Handrail',[*p(a,5.54),F+1.55],[*p(b,5.54),F+1.55],.11,'oak',True)
   for r in [15.14]:
    for l,h in [(a,b),(b,a)]:beam('Braces',[*p(l,r),F+.25],[*p(h,r),F+rake+.27],.19,'oak')
    box('Upright',a-.0026,a+.0026,14.98,15.32,F,F+ceiling+.14,'oak')
   if j in [0,15]:
    u=a if j==0 else b
    for i in range(rows):
     y=5.5+i*run;H=F+.72+.36*i
     box('RakeEdge',u-.002,u+.002,y,y+run,H-.23,H+1.03,'wood')
    for r in [5.62,9.36,14.51]:
     box('Frame',u-.003,u+.003,r-.1,r+.1,F,F+.73+int((r-5.5)/run)*.36,'wood')
    for r,R,z,Z in [(5.6,9.36,.7,rake*.545),(9.36,14.56,rake*.54,rake)]:
     for i,h in [(r,R),(R,r)]:beam('Cross',[*p(u,i),F+.08],[*p(u,h),F+(Z if h==R else z)],.16,'oak')
  if side>0:
   for u in [-Q,Q]:box('Corner',u-.003,u+.003,4,5.5,F,F+1.04)
  if side<0:
   for u in [-Q,Q]:
    box('Return',u-.002,u+.002,9,13.4,12.4,13.47)
    box('EndPost',u-.005,u+.005,12.53,13.4,13.47,F-.43)
    box('Corner',u-.003,u+.003,4,5.5,F,F+1.04)
   cap(B[6],2.8,B[8]-FF+F);cap(B[5],3.45,B[7]-FF+F)
 # North exit stair and socket across the break in the parapet.
 for a,b,z in [(-T-10.98,-T-7.58,14.3),(-T-4.18,-T-3.74,F)]+[(-T-4.18-(j+1)*.34,-T-4.18-j*.34,F-.18*(j+1))for j in range(10)]:
  for r,R,top,n in [(-1.8,1.8,z,'Access'),(-2.06,-1.8,z+1.03,'Cheek'),(1.8,2.06,z+1.03,'Cheek')]:
   brick(n,[s.at(t,v)for t,v in [(a,r),(b,r),(b,R),(a,R)]],-2,top)
 # Round sand areas, flush in perception. Only the detail pass carries markings.
 if not grey:
  for sign in [-1,1]:
   for a,b in zip(np.linspace(-1.568,1.568,61),np.linspace(-1.568,1.568,61)[1:]):
    brick('Sand',[s.at(sign*43.2+10.425*sin(t),c*10.8*cos(t)) for t,c in [(a,-1),(b,-1),(b,1),(a,1)]],F-.04,F+.008,'sand')
def field(grey=False):
 b=Store(grey);stand(b);return b
if __name__=='__main__':
 for grey in [True,False]:
  b=field(grey);g=b.model()
  print(len(g['names']),len(g['v']),len(g['f']),g['v'].min(0),g['v'].max(0))
  print('deck',FF,p3.socket())
 for n in ['36','37']:
  diag(g,'stands',n,field_cam[n],w=985)
