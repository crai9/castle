"""L3d. All heights absolute metres. Profiles are (height,radius)."""
from trace import *
from math import sin,cos,pi,atan2
TOWERS={'S01':(-104.5,70,3.65,37.2,42,53),'S02':(-95.5,75,3.75,43,53.6,63),'S07':(-91,6,3.52,31.8,42,52)}
socket=[-124.5,49.5,23.5]
# Stations of the wall. Positive offsets face into the slope.
ys=np.array([10,14,18,22,26,30,34,38,42,46,50,54,58,62,65.5])
xs=np.interp(ys,[10,22,34,66],[-94,-100.5,-105,-105])
tops=[29,29.4,29.8,30.2,31.2,33.2,35,36.1,36.5,36.9,37.3,37.7,38.1,38.5]
def path(i,w):return [xs[i]+w,ys[i]]
def rect(x,X,y,Y):return [(x,y),(X,y),(X,Y),(x,Y)]
def generate(key,grey,emit):
 def loft(n,a,z,b,Z,mat='wall'):
  assert Z>z,(n,z,Z)
  v=[(*p,z) for p in a]+[(*p,Z) for p in b];l=len(a)
  f=[list(reversed(range(l))),list(range(l,l*2))]+[[i,(i+1)%l,l+(i+1)%l,l+i]for i in range(l)]
  emit(n,mat,v,f)
 def block(n,a,z,Z,m='wall'):loft(n,a,z,a,Z,m)
 def box(n,x,X,y,Y,z,Z,m='wall'):block(n,rect(x,X,y,Y),z,Z,m)
 if key in ('V','J'):
  from variant import V
  towers=V
 else:towers=TOWERS
 for id,(x,y,r,floor,e,tip) in towers.items():
  N=32;step=2*pi/N
  def point(i,a):return (x+a*cos(step*(i-.5)),y+a*sin(step*(i-.5)))
  def disk(a):return [point(i,a) for i in range(N)]
  def drum(tag,a,b,z,Z,mat='wall'):loft(id+tag,disk(a),z,disk(b),Z,mat)
  def ring(tag,a,b,z,Z,mat='wall',skip=()):
   for i in range(N):
    if i in skip:continue
    block(id+tag,[point(i,a),point(i,b),point(i+1,b),point(i+1,a)],z,Z,mat)
  base={'S01':17,'S02':17,'S07':18}[id]
  drum('_Foot',r+.45,r+.25,base,floor-1.2,'dark')
  drum('_Shaft',r+.25,r,floor-1.2,floor)
  lift=2.25 if key=='J' and id=='S01' else 0.
  ring('_Shaft',r-1.6,r,floor,floor+1+lift)
  refine=key in ('V','J') and id in ('S01','S02')
  slots=[2,10,18,22,26,30] if refine else [2,10,17,22,26,30]
  ring('_Shaft',r-1.6,r,floor+1+lift,floor+2.55+lift,skip=slots)
  ring('_Shaft',r-1.6,r,floor+2.55+lift,e-2.9 if id!='S01' else e-.6)
  if id!='S01':
   ring('_Shaft',r-1.6,r,e-2.9,e-1.6,skip=[i for i in range(0,N,4)])
   ring('_Shaft',r-1.6,r,e-1.6,e-.6)
  drum('_Cornice',r,r+.36,e-.6,e,'trim')
  # roof over a continuous stone cap
  if refine:
   # Swept foot to the cone, continuous seating over the cornice.
   drum('_Roof',r+.55,r-.25,e,e+.55,'slate')
   drum('_Roof',r-.25,r-.77,e+.55,e+1.48,'slate')
   drum('_Roof',r-.77,.075,e+1.48,tip,'slate')
  else:
   drum('_Roof',r+.55,r-.12,e,e+.64,'slate')
   drum('_Roof',r-.12,.075,e+.64,tip,'slate')
  if not grey:
   for z in (floor+.8+lift,e-.96):
    # offset bands are radial sleeves
    a=r+.25*(floor-z)/1.2 if z<floor else r
    ring('_Belt',a,a+.13,z,z+.17,'trim')
   if id=='S07':
    for z in [e+1.4,e+2.65,e+4.4]:
     def radius(h):return .075+(r-.195)*(tip-h)/(tip-e-.64)
     for i in range(N):
      def edge(h):return [point(i,radius(h)),point(i,radius(h)+.095),point(i+1,radius(h)+.095),point(i+1,radius(h))]
      loft(id+'_Rib',edge(z),z,edge(z+.17),z+.17,'dark')
   if id!='S01':
    ring('_String',r,r+.10,e-3.1,e-2.96,'trim')
   for i in range(0,N,2):
    block(id+'_Corbel',[point(i-.24,r),point(i-.24,r+.22),point(i+.24,r+.22),point(i+.24,r)],e-1.44,e-.94,'trim')
 # square lookout. West, south and east parapets, reserve a 3.4 m throat on north
 box('N02_Foot',-128,-121,42.5,49.5,11,23.25,'dark')
 box('N02_Deck',-128,-121,42.5,49.5,23.25,23.5,'trim')
 for j,(x,X,y,Y) in enumerate([(-128,-121,42.5,43.3),(-128,-127.2,43.3,49.5),(-121.8,-121,43.3,49.5),(-127.2,-126.2,48.7,49.5),(-122.8,-121.8,48.7,49.5)]):
  box('N02_Parapet',x,X,y,Y,23.5,24.5)
  box('N02_Coping',x,X,y,Y,24.5,24.65,'trim')
 for j in range(5):
  x=-128+j*1.55;box('N02_Merlon',x,x+.8,42.5,43.3,24.65,25.22)
 for x in [-128,-121.8]:
  for y in [44.2,45.7,47.2,48.7]:box('N02_Merlon',x,x+.8,y,y+.8,24.65,25.22)
 if not grey:box('N02_Staff',-126.96,-126.82,43.5,43.64,23.5,27.3,'dark')
 # East retaining return with two true openings. Ends in the slope.
 box('N02_Bays',-121,-113.8,43,44.8,11,17.7,'dark')
 for x,X in [(-121,-120.2),(-118.1,-117.1),(-115,-113.8)]:box('N02_Bays',x,X,43,44.8,17.7,21.9)
 box('N02_Bays',-121,-113.8,43,44.8,21.9,23.1)
 box('N02_Coping',-121,-113.8,43,44.8,23.1,23.4,'trim')
 box('N02_Return',-115.6,-113.8,44.8,48,12,23.1)
 # Two rock-backed curtains or a single stepped run. No implied corridor.
 for i,z in enumerate(tops):
  if key in ('T','V','J') and 4<=i<10:continue
  def strip(a,b):return [path(i,a),path(i,b),path(i+1,b),path(i+1,a)]
  n='S03_Link' if 4<=i<10 else 'S03_End'
  block(n,strip(-.94,.94),13,z-.26)
  block('S03_Cope',strip(-1.03,1.03),z-.26,z,'trim')
  if i in [1,3,6,9,11,13]:
   x,y=path(i,-.94);dx=(xs[i+1]-xs[i])*.25
   def butt(w):return [(x-w,y),(x,y),(x+dx,y+1),(x+dx-w,y+1)]
   loft(n+'Pier',butt(1.12),13,butt(.42),z-.8,'dark')
  if i in [0,13] or (key in ('T','V','J') and i in [3,10]):
   j=i if i in (0,10) else i+1
   a,b=(.94,3.55);step=1.6 if j==i else -1.6
   dx=(xs[i+1]-xs[i])*step/4
   block('S03_Return',[path(j,a),path(j,b),(xs[j]+b+dx,ys[j]+step),(xs[j]+a+dx,ys[j]+step)],13,z-.26,'dark')
 # low breastwork at foot of the slit wall and higher return
 box('S09_Core',-97.8,-84.4,-16.6,-11.6,5,20.25,'dark')
 box('S09_Face',-97.8,-84.4,-18.2,-16.6,5,21.15)
 box('S09_Coping',-97.8,-84.4,-18.3,-16.5,21.15,21.45,'trim')
 box('S09_Return',-97.8,-96.2,-16.6,-11.6,20.25,21.15)
 box('S09_Return',-86,-84.4,-16.6,-11.6,20.25,21.15)
 for i in range(5):
  x=-96.2+3.25*i;z=[25.7,26.5,26.5,28.6,32.4][i];n='S10' if i<3 else 'S11'
  box(n+'_Base',x,x+3.25,-11.6,-9.8,5,z-3.45,'dark')
  for a,b in [(0,1.25),(2,3.25)]:box(n+'_Slits',x+a,x+b,-11.6,-9.8,z-3.45,z-1.25)
  box(n+'_Slits',x,x+3.25,-11.6,-9.8,z-1.25,z-.27)
  box(n+'_Coping',x,x+3.25,-11.7,-9.7,z-.27,z,'trim')
  for a in [0,1.65]:box(n+'_Crown',x+a,x+a+.85,-11.55,-9.85,z,z+.68)
 box('S11_Return',-81.55,-79.95,-9.8,-6.5,10,32.13)

 # A few keyed stone courses on the exposed faces
 if not grey:
  for z in [15.4,19.7]:
   box('S09_Belt',-97.8,-84.4,-18.39,-18.2,z,z+.28,'trim')
  for x in [-97.8,-93.6,-89.4,-85.4]:
   box('S09_Toe',x,x+1,-19.1,-18.2,5,15.4,'dark')
   box('S09_Pier',x,x+1,-18.78,-18.2,15.68,19.7,'dark')
  box('N02_Belt',-128,-121,42.28,42.5,22.7,23,'trim')
  for x in [-128,-122]:
   box('N02_Buttress',x,x+1,41.86,42.5,11,22.7,'dark')
