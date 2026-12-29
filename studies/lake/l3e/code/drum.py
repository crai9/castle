"""Two independent upper crag tests. All Z absolute. Radii to polygon vertices."""
from trace import *
from math import sin,cos,pi
# x, y, bottom, floor, radius, roof spring, top, rim, divisions
axes={'S04':(-46.2,118.,34.,59.,7.1,101.,117.2,8.25,48),
      'S05':(-57.,112.,24.,40.,3.75,91.6,93.,4.25,32)}
def parts(key):return {i:axes[i] for i in (['S04'] if key=='D' else ['S04','S05'])}
def slots(i):
 if i=='S04':return [(h,h+2.45,list(range(1,48,4)))for h in (66,74,82,90)]+[(97.2,99.95,list(range(0,48,3)))]
 return [(h,h+1.85,list(range(2,32,4)))for h in (53,64,74.5,82)]+[(88.5,90.7,list(range(0,32,4)))]
def generate(key,grey,emit):
 for id,(x,y,b,F,r,E,Z,A,N) in parts(key).items():
  def point(j,R):
   t=(j-.5)*2*pi/N;return x+R*cos(t),y+R*sin(t)
  def loft(name,mat,v,w,z,h):
   n=len(v);assert h>z
   f=[list(reversed(range(n))),list(range(n,2*n))]+[[j,(j+1)%n,(j+1)%n+n,j+n]for j in range(n)]
   emit(id+'_'+name,mat,[(*p,z) for p in v]+[(*p,h) for p in w],f)
  def disk(name,m,z,h,R,S):
   loft(name,m,[point(j,R) for j in range(N)],[point(j,S) for j in range(N)],z,h)
  def ring(name,m,z,h,R,S,T=None,skip=()):
   for j in range(N):
    if j in skip:continue
    def arc(q):return [point(j,R),point(j,q),point(j+1,q),point(j+1,R)]
    loft(name,m,arc(S),arc(S if T is None else T),z,h)
  disk('Foot','dark',b,F-1.3,r+.38,r+.26);disk('Plinth','trim',F-1.3,F,r+.26,r)
  inner=r-1.6;pre=F
  for z,h,voids in slots(id):
   if h<E-4:
    ring('Wall','wall',pre,z,inner,r)
    ring('Wall','wall',z,h,inner,r,skip=voids)
    pre=h
    if not grey:ring('String','trim',z-.42,z-.19,r,r+.12)
   else:
    ring('Wall','wall',pre,z-1.6,inner,r)
    ring('Spring','trim',z-1.6,z-.46,inner,r,A-.24)
    ring('Spring','trim',z-.46,z,inner,A-.24,A)
    ring('Lights','wall',z,h,inner,A-.13,skip=voids)
    ring('Crown','trim',h,E-.47,inner,A-.13,A)
    disk('Cap','trim',E-.47,E,A,A)
    if not grey:
     ring('String','trim',z-1.97,z-1.68,r,r+.16)
     ring('String','trim',E-.36,E-.14,A,A+.12)
  if id=='S04':
   disk('Roof','slate',E,E+.6,6.66,6.05)
   disk('Roof','slate',E+.6,E+1.6,6.05,5.49)
   disk('Roof','slate',E+1.6,Z,5.49,.075)
  else:disk('Roof','slate',E,Z,A,.12)
