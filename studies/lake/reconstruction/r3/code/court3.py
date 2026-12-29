"""Oriel, court and galleries. Through openings in the vaults and on the upper storeys."""
from mason3 import *
from math import atan2,radians
def bays(b,p,r,ri,z,h,phi,N,sill,spring,peak,width,alpha,shape=.32,lead=True):
 # Shallow curved reveals with 3 intervening masonry planes in each bay.
 d=2*pi/N
 assert alpha<d/2
 R=r*cos(alpha);I=ri*cos(alpha);w=r*sin(alpha);v=ri*sin(alpha)
 for j in range(N):
  a=phi+j*d;u,t=plane(a)
  portal(b,'Shaft',p,a,I,R,w,v,z,h,sill,spring,peak,width,shape=shape,glass='warm' if (j==N-1 and z>94) else 'glass',deco=2,ns=12,windows=2,splay=.045,relief=.115)
  # facet returns
  for k in range(3):
   l=a+alpha+(d-2*alpha)*k/3;hi=a+alpha+(d-2*alpha)*(k+1)/3
   U,_=plane(l);V,_=plane(hi)
   corners=[p+U*ri,p+U*r,p+V*r,p+V*ri]
   b.layers('Shaft','wall',[np.c_[corners,np.full(4,val)]for val in (z,h)])
  if b.grey:continue
  if lead and j in (0,1,N-1,N-2):
   c=p+u*(I+.34*(R-I)+.021)
   lights(b,c,t,width-.136,sill+.06,spring+.33,peak*.42)
def lights(b,c,t,width,low,h,rise):
 # Diamond lights on a recessed glazing plane. Clip to rectilinear part of the light.
 if b.grey:return
 zc=(low+h)/2;ht=h-low
 for sign in [-1.,1.]:
  slope=sign*1.98
  for k in np.arange(-.5*(ht+abs(slope)*width)+.21,.5*(ht+abs(slope)*width),.37):
   a,d=sorted([(-ht/2-k)/slope,(ht/2-k)/slope]);a=max(a,-width/2);d=min(d,width/2)
   if d-a<.056:continue
   b.rod('LeadGrid','lead',xyz(c+a*t,zc+slope*a+k),xyz(c+d*t,zc+slope*d+k),.014,n=4)
def oriel(b,q):
 x,y,T,h,D=q;p=np.array([x,y]);phi=radians(77);e=T-h
 N=36;ri=3.86;r=4.87
 from north3 import foot
 foot(b,p,4.40,53.,67.2,24,phi-pi/24)
 towerwall(b,p,4.40,3.42,12,phi,67.2,88.12,
  [(68,73.14,1.16,68.55,71.50,.91,.64,2,dict(deco=2,splay=.075)),
   (74,78.9,1.31,74.7,77.05,.96,.53,2,dict(deco=2,splay=.075)),
   (79.15,83.31,1.33,79.70,81.96,.95,.44,2,dict(deco=2,splay=.075)),
   (83.68,87.83,1.28,84.22,86.59,.93,.37,2,dict(deco=2,splay=.075))])
 for z in [68.,73.37,78.95,83.38]:
  b.band('Girdle','trim',p,z-.14,z,4.27,4.53,N,phi,True)
 b.axial('Haunch','wall',p,[(88.12,3.42),(88.12,4.40),(88.49,4.49),(88.77,4.89),(88.91,4.95),(89.06,4.95),(89.06,ri)],N,phi,True)
 brackets(b,p,4.286,88.83,.59,54,phi,.76,.192)
 b.band('Girdle','trim',p,88.93,89.087,4.81,5.,N,phi,True)
 b.band('Girdle','coping',p,89.087,89.15,4.81,4.973,N,phi,True)
 bays(b,p,r,ri,89.06,93.78,phi,9,89.95,91.95,.75,1.57,.248,.26)
 bays(b,p,r,ri,93.78,98.4,phi,9,94.54,96.62,.73,1.57,.248,.27)
 for j in range(9):
  a=phi+(j+.5)*2*pi/9;u,t=plane(a)
  for level in (91.51,96.05):
   b.block('BeltReturns','trim',p+u*(r-.009),level,level+.134,.213,1.46,a,True)
   b.block('BeltReturns','coping',p+u*(r+.019),level+.134,level+.205,.256,1.5,a,True)
 b.band('Girth','wall',p,98.4,e-.58,ri,r,N,phi)
 b.cyl('Table','trim',p,e-.58,e-.34,r,r+.27,N,phi)
 b.cyl('Table','wall',p,e-.34,e,r+.27,r+.24,N,phi)
 brackets(b,p,r-.06,e-.58,.34,32,phi,.62,.31)
 polygon_roof(b,p,e,T,D*.5,8,phi-pi/8,'sweep',spike=.59)
def one_span(b,p,q,z,h,depth,mat='wall',l='Base',decor=False):
 v=q-p;mid=(p+q)/2
 b.block(l,mat,mid,z,h,np.linalg.norm(v),depth,atan2(v[1],v[0]),decor)
def belt(b,p,q,z,h,depth,m='trim',decor=False):
 one_span(b,p,q,z,h,depth,m,'Courses',decor)
def spanwall(b,p,q,z,h,depth,m='wall',l='Core'):one_span(b,p,q,z,h,depth,m,l)
def covered(b,a,c,d,z,Z,n,window_sill,window_h,arch_h,ratio=.64,shape=.22,panel=False,outer=True):
 # Twin gallery walls. The floor between them is kept open.
 delta=c-a;u=unit(delta);normal=np.array([u[1],-u[0]]);phi=atan2(normal[1],normal[0]);w=np.linalg.norm(delta)/n
 for j in range(n):
  x=a+(j+.5)*delta/n
  for k in (0,1):
   if (k and not outer) or not panel:
    portal(b,'Arch',x,phi+k*pi,d/2-.65,d/2,w/2,w/2,z,Z,window_sill,window_sill+window_h,arch_h,w*ratio,shape=shape,glass=None,ns=12,relief=.12,deco=1)
   else:
    portal(b,'Arch',x,phi+k*pi,d/2-.7,d/2,w/2,w/2,z,Z,window_sill,window_sill+window_h,arch_h,w*ratio,shape=shape,glass='mixed' if False else 'glass',windows=3 if w>3 else 2,ns=12,deco=2,relief=.145)
    if not b.grey and k==0:
     for i in (-1,1):
      pt=x+u*i*.5*w*ratio+normal*(d/2+.045)
      b.rod('SlenderJamb','trim',xyz(pt,window_sill),xyz(pt,window_sill+window_h),.082,n=8)
      b.block('Caps','coping',pt,window_sill+window_h-.08,window_sill+window_h+.051,.256,.26,phi,True)
def vault(b,a,c,h,base,depth,n=1,ratio=.72,rise=3.1,z=0):
 # Each masonry arch runs the full depth of the bridge and has an open underside.
 delta=c-a;u=unit(delta);normal=np.array([u[1],-u[0]]);phi=atan2(normal[1],normal[0]);w=np.linalg.norm(delta)/n
 r=w*ratio*.5
 for j in range(n):
  x=a+(j+.5)*delta/n
  for sign in [-1,1]:
   b.block('SpringPier','wall',x+u*sign*(r+w/2)*.5,base,h-.56-rise,w/2-r,depth,phi+pi/2)
   b.block('SpringBand','trim',x+u*sign*(r+w/2-.085)*.5,h-1.03-rise,h-.69-rise,w/2-r+.09,depth+.21,phi+pi/2,True)
  th=np.linspace(np.pi,0,21);off=np.cos(th)*r
  head=h-.56-rise+np.maximum(0,np.sin(th))*rise
  for l in (-1,1):
   b.block('ArchEnd','wall',x+u*l*(r+w/2)*.5,h-.56-rise,h,w/2-r,depth,phi+pi/2)
  for i in range(len(th)-1):
   profile=[(off[i],head[i]),(off[i+1],head[i+1]),(off[i+1],h),(off[i],h)]
   b.frieze('Vault','wall',profile,x,phi,-depth/2,depth/2)
   if b.grey:continue
   angle=np.array([th[i]-.008,th[i+1]+.008])
   face=np.c_[r*np.cos(angle),h-.575-rise+rise*np.sin(angle)]
   face2=np.c_[(r+.295)*np.cos(angle),h-.56-rise+(rise+.285)*np.sin(angle)]
   for sign in [-1,1]:
    b.frieze('Voussoirs','coping' if i%5==0 else 'trim',np.vstack([face,face2[::-1]]),x,phi,sign*(depth/2-.014),sign*(depth/2+.11))
def guardwall(b,a,c,z,d,h=.9):
 u=unit(c-a);v=np.array([u[1],-u[0]]);alpha=atan2(u[1],u[0])
 for sg in [-1.,1.]:
  off=sg*(d/2-.175)*v
  spanwall(b,a+off,c+off,z,z+h,.35,'wall','Guard')
  belt(b,a+off,c+off,z+h,z+h+.12,.43,'coping')
  L=np.linalg.norm(c-a);n=max(3,round(L/1.45))
  for i in range(n):
   b.block('Guard','wall',a+off+(c-a)*((i+.5)/n),z+h+.12,z+h+.64,.72,.35,alpha)
def crossing(b,a,c,d=3.05):
 # The high connection between the half-seen dome and the belfry.
 b.select('ChimeLink')
 u=unit(c-a);p=a+u*2.65;q=c-u*5.99
 vault(b,p,q,73.42,39.,d,1,.944,2.12)
 belt(b,p,q,73.42,73.86,d+.24)
 covered(b,p,q,d,73.86,77.32,6,74.20,1.81,.54,.60,.31,False)
 belt(b,p,q,77.32,77.58,d+.26)
 guardwall(b,p,q,77.58,d,.52)
def gallery(b,p,short=False):
 # New upper extension reaches the old landing pier. Portal crosses the landing at > 6m clear.
 a=p['range'][:2];c=np.array([6.58,123.21])
 u=unit(c-a)
 start=a+u*3.85;end=c-u*4.10
 b.select('IvyGallery')
 d=4.12
 vault(b,start,end,79.64,55.1,d,1,.842,3.57)
 for z in [79.64,84.09,88.54,92.99]:
  belt(b,start,end,z,z+.23,d+.28,'coping')
  covered(b,start,end,d,z+.23,z+4.45,2,z+.48,2.63,.95,.722,.12,True)
 # Small coved table and alternating battlements
 b.select('IvyGallery')
 belt(b,start,end,97.44,97.96,d+.20,'wall')
 belt(b,start,end,97.96,98.20,d+.37,'trim')
 guardwall(b,start,end,98.2,d,.43)
 for sign in [-1,1]:
  n=np.array([u[1],-u[0]])*sign
  for j in range(25):
   centre=start+(end-start)*(j+.5)/25+n*(d/2+.05)
   b.block('Corbels','trim',centre,97.46,97.95,.143,.212,atan2(u[1],u[0]),True)
def links(b,p):
 # Secondary circulation at the lower level with a clear central court.
 a=p['dome'][:2];q=p['mid'][:2]
 for k,c in [('RotundaLink',q),('RoundLink',p['small'][:2])]:
  v=unit(c-a);start=a+v*4.47;end=c-v*(3.04 if k=='RotundaLink' else 1.99);d=4.37 if k=='RotundaLink' else 3.0
  b.select(k);vault(b,start,end,70.23,47.7 if k=='RotundaLink' else 52.5,d,2,.74,3.13)
  belt(b,start,end,70.23,70.49,d+.29)
  if k=='RotundaLink':
   covered(b,start,end,d,70.49,73.75,6,70.88,1.69,.71,.70,.19,True)
   belt(b,start,end,73.75,74.01,d+.18)
   al=atan2(v[1],v[0])
   b.frieze('Pitch','slate',[(-2.42,74.01),(2.42,74.01),(.31,75.92),(-.31,75.92)],(start+end)/2,al,-np.linalg.norm(end-start)/2,np.linalg.norm(end-start)/2)
  else:guardwall(b,start,end,70.49,d,.81)
def landingtower(b):
 # North-east landing pier. The lower plan retains the footprint of the lantern stair.
 p=np.array([6.58056,123.21]);b.select('Landing')
 b.block('Pier','dark',p,56.,67.8,8.36,8.86)
 for i,z in enumerate([67.8,73.52,79.24,84.96,90.68]):
  for j in range(4):
   phi=j*pi/2;u,v=plane(phi);R=4.18 if not j%2 else 4.43;W=4.43 if not j%2 else 4.18
   # Cut a pair of doorways at the landing connection and gallery levels
   for side in [-1,1]:
    centre=p+v*W*.5*side
    through=(j in (0,2) and i>2)
    portal(b,'Pier',centre,phi,R-1.,R,W/2,W/2,z,z+5.72,z+.17 if through else z+1.15,z+3.78,1.20,2.31,shape=.39,glass=None if through else 'glass',windows=1 if through else 3,deco=2,splay=.06)
  b.block('LandingDeck','stone',p,z,z+.15,6.39,6.92)
  b.block('Courses','trim',p,z-.075,z+.105,8.64,9.12,decor=True)
 b.block('Table','wall',p,96.4,97.05,8.68,9.18)
 b.block('Table','trim',p,97.05,97.28,8.78,9.30)
 for j in range(4):
  phi=j*pi/2;u,v=plane(phi);R=4.18 if not j%2 else 4.43;W=4.43 if not j%2 else 4.18
  b.block('Parapet','wall',p+u*(R-.14),97.28,98.,.52,W*2-.36,phi)
  for i in range(5):
   b.block('Parapet','wall',p+u*(R-.14)+v*(i-2)*(W-.49)*.5,98.,98.75,.52,.86,phi)
def range_section(b):
 # Slanted cross-range between the same bearings, open lower arcade across the court.
 b.select('Arcade')
 a=np.array([4.42,124.92]);c=np.array([-13.52,139.77]);v=unit(c-a)
 d=6.7
 vault(b,a,c,79.64,56.,d,2,.821,4.68)
 for i,z in enumerate([79.64,84.89,90.14]):
  belt(b,a,c,z,z+.29,d+.38,'coping')
  covered(b,a,c,d,z+.29,z+5.25,7,z+.91,2.73,1.23,.69,.08,True)
 belt(b,a,c,95.39,95.63,d+.31,'coping')
 al=atan2(v[1],v[0])
 b.frieze('Roof','slate',[(-3.64,95.63),(3.64,95.63),(.20,97.57),(-.2,97.57)],(a+c)/2,al,-np.linalg.norm(c-a)*.5,np.linalg.norm(c-a)*.5)
 guardwall(b,a,c,95.63,d,.47)
def cheek(b,p):
 # Short terrace connection between two attached western turrets
 a,c=p['S05'][:2],p['S06'][:2];u=unit(c-a)
 b.select('CupolaLink');a=a+u*2.16;c=c-u*2.29
 spanwall(b,a,c,54,82.16,3.16,'dark');belt(b,a,c,82.16,82.47,3.52);guardwall(b,a,c,82.47,3.15,.97)
