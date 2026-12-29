"""Stationed light quay and a stepped shore connection, north of the existing 16 bays.
All dimensions in metres. The lamps are observations. The route, risers and edge returns are hypotheses.
"""
from quay8 import *
import stadium3 as st
from math import atan2
from mason3 import plane,Store,unit
from ledges4 import scar
P=st.p3.socket()[:2]; U=st.p3.inland; N=-st.p3.axis
S=st.FF-1.80
h=.18;run=.34;H=S-106*h
def at(x,y):return P+U*x+N*y
def rc(p):return (np.array(p)[...,:2]-P)@np.array([U,N]).T
def level(x):return H+h*x
east=[18,17,17,18];ns=[18,18]
pad=1.96
L=-(2*pad+70*run+3*2.76)
south=1.86-2*18*run-2.76
cy=south-1.96
wharf=at(L,cy)
exit0=at(-pad,0.)
Q0=np.array([-127.62,305.57])
end=wharf-1.96*U
delta=end-Q0;length=np.linalg.norm(delta);unit8=unit(delta);cross=np.array([-unit8[1],unit8[0]])
def quay(t,f=0.):return Q0+unit8*t+cross*f
def lamps8():return np.stack([np.r_[quay(t,-1.51),H+1.42]for t in np.linspace(.73,13.0,6)])
def flight8():
 seq=[]
 def f(n,first,count):
  off=south if n else L+pad
  for j,c in enumerate(count):
   for i in range(c):
    first+=1;seq.append((n,off,off+run,level(first),'Rise'))
    off+=run
   if j<len(count)-1:
    seq.append((n,off,off+2.76,level(first),'Landing'));off+=2.76
  assert abs(off-(1.86 if n else -pad))<1e-6
 f(True,0,ns);f(False,36,east)
 return seq
def path8():
 parts={}
 def sample(p,q,z,k=0):
  vec=q-p
  return np.column_stack([np.linspace(p,q,k or int(np.ceil(np.linalg.norm(vec)*12))+1),np.full(k or int(np.ceil(np.linalg.norm(vec)*12))+1,z)])
 def leg(n):
  return np.vstack([sample(at(L,a+.017)if n else at(a+.017,3.82),at(L,b-.017)if n else at(b-.017,3.82),z)for flag,a,b,z,k in flight8()if flag==n])
 parts['quay']=sample(quay(.55),end,H)
 parts['quay_turn']=sample(end,wharf,H)
 parts['north']=np.vstack([sample(wharf,at(L,south-.03),H),leg(True),sample(at(L,1.89),at(L,3.82),level(36))])
 parts['east']=np.vstack([sample(at(L,3.82),at(L+pad-.03,3.82),level(36)),leg(False),sample(at(-pad+.03,3.82),at(0.,3.82),S)])
 parts['gate']=sample(at(0,3.82),at(0,-1.56),S)
 return parts
def harbour(grey):
 b=Store(grey);b.select('Quay')
 angle=atan2(unit8[1],unit8[0]);phi=atan2(U[1],U[0])
 # Timber pier and piled posts, protected stone landing and six lanterns.
 for i,t in enumerate(np.linspace(.57,length-.72,9)):
  for f in [-1.31,1.31]:
   c=quay(t,f)
   b.cyl('Piles','dark',c,-7.6,H-.495,.285,.227,10)
   b.cyl('Bands','metal',c,H-.61,H-.472,.267,N=10,decor=True)
  b.block('Beams','wood',quay(t),H-.50,H-.27,.27,3.66,angle)
 for f in [-1.45,0.,1.45]:b.block('Beams','oak',quay(length/2,f),H-.275,H-.109,length,.184,angle)
 # Slanted top edge ends square to the landing. Fit the four corners to the receiving face exactly.
 def vertex(x,y):
  p=quay(x,y)
  return p if x<length-.001 else p+unit8*((L-pad-rc(p)[0])/(U@unit8))
 def slab(x0,x1,part,z,Z,mat):
  corners=np.array([vertex(t,f)for t,f in [(x0,-1.8),(x1,-1.8),(x1,1.8),(x0,1.8)]])
  b.layers(part,mat,[np.c_[corners,np.full(4,h)]for h in (z,Z)])
 count=int(length/.275)
 nodes=np.linspace(0,length-1.45,count)
 for t,q in zip(nodes,list(nodes[1:])+[length]):
  slab(t,q,'Planks',H-.118,H,'oak')
 for p in lamps8():
  c=p[:2]
  b.cyl('Post','wood',c,H,H+.94,.127,.095,10)
  b.axial('Cap','metal',c,[(H+.86,.118),(H+.98,.118),(H+1.05,.229),(H+1.09,.228)],8)
  b.cyl('Lamp','warm',c,H+1.09,H+1.68,.182,.241,8)
  b.axial('Cap','metal',c,[(H+1.68,.288),(H+1.73,.288),(H+1.99,.069),(H+2.086,.018)],8)
  for k in range(0,8,2):
   v=plane(k*np.pi/4)[0]
   b.rod('Glazing','iron',np.r_[c+v*.182,H+1.09],np.r_[c+v*.235,H+1.7],.022,n=5)
 b.select('QuayStair')
 def piece(x,X,y,Y,z,part='Pad',s=-8.7,mat='wall'):
  c=at(.5*(x+X),.5*(y+Y))
  b.block(part,mat,c,s,z,X-x,Y-y,phi)
 def side(x,X,y,Y,z):
  piece(x,X,y,Y,z+.89,'Rail',z,'dark')
  piece(x-.035,X+.035,y-.035,Y+.035,z+1.026,'Stone',z+.89,'trim')
 for along,a,c,z,k in flight8():
  x,X,y,Y=(L-pad,L+pad,a,c)if along else(a,c,1.86,5.78)
  piece(x,X,y,Y,z-.168,'Core')
  piece(x,X,y,Y,z,k,z-.168,'stone')
  for i in (-1,1):
   if along:
    v=L+1.77*i;side(v-.19,v+.19,y,Y,z)
   else:
    v=3.82+1.77*i;side(x,X,v-.19,v+.19,z)
 # Full turn at each landing. Leave only the three travel openings.
 for x,y,z in [(L,cy,H),(L,3.82,level(36)),(0.,3.82,S)]:
  piece(x-pad,x+pad,y-pad,y+pad,z-.18)
  piece(x-pad,x+pad,y-pad,y+pad,z,'Platform',z-.18,'stone')
  if x==L:
   if y==cy:
    side(x+1.58,x+pad,y-pad,y+pad,z);side(x-pad,x+1.58,y-pad,y-pad+.23,z)
   else:side(x-pad,x-1.58,y-pad,y+pad,z);side(x-1.58,x+pad,y+1.58,y+pad,z)
  else:side(x+1.58,x+pad,y-pad,y+pad,z);side(x-pad,x+1.58,y+1.58,y+pad,z)
 piece(-pad,pad,0,1.86,S-.18)
 piece(-pad,pad,0,1.86,S,'Platform',S-.18,'stone')
 for k in (-1,1):side(k*1.77-.19,k*1.77+.19,0.,1.86,S)
 return b
def grade8(v):
 # Rock drops sharply to the new end steps. Clear cut behind both retaining walls.
 w=v.copy();x,y,z=v.T
 a=(y>279)&(y<350)&(x>-155)&(x<-64)&(z>-12)
 r,n=rc(v[a]).T;q=x[a];p=y[a];b=z[a]
 # Shoulder and broken nose. Keep the fareway clear below the open arcade.
 limit=17.6+1.82*irregular(q,p)+1.37*np.cos(q*.53+n*.22)
 crest=np.clip(np.minimum(limit,16.6+1.10*(r+39)+1.2*irregular(q,p)), -5.5,20.03)
 mask=ease(-57.,-47.,r)*ease(-13.54,-7.,n)*ease(24.,9.,n)*ease(-16.,-22.,r)
 z0=b+mask*np.maximum(0.,crest-b)
 v0=H-1.23+np.clip((n-south)*(.18/.34),0,6.48)
 v0-=np.clip((n-south-6.12)*(.18/.34),0,1.47)*(1-ease(1.,4.,n))
 v0=np.minimum(v0,H-1.25+h*36)
 dx=np.abs(r-L)
 k=ease(6.,2.8,dx)*ease(-22.,-17.5,n)*ease(8.38,4.33,n)
 z0-=k*np.maximum(0,z0-v0)
 v1=level(36)-1.63+.37*np.clip(r-L-2.,0.,33.)
 k=ease(5.5,2.9,np.abs(n-3.82))*ease(-43,-38.,r)*ease(-.13,-1.83,r)
 z0-=k*np.maximum(0,z0-v1)
 # feather the north gate
 sel=ease(5.1,2.75,abs(r))*ease(10.13,6.06,n)*ease(-1.2,.14,n)
 z0-=sel*np.maximum(0,z0-(S-.71))
 # Unbroken bed beneath the entire pier.
 u=(v[a,:2]-Q0)@unit8;t=(v[a,:2]-Q0)@cross
 span=ease(-8.,-2.,u)*ease(length+8,length+2,u)*ease(5.75,3.06,abs(t))
 z0-=span*np.maximum(0,z0+.63)
 w[a,2]=z0
 return w
if __name__=='__main__':
 print(L,wharf,Q0,end,cy,rc(end),S,H)
 print('lamps',lamps8(),pixel('low',TEST['low'],lamps8()).round(),pixel('high',TEST['high'],lamps8()).round())
 print('stairs',[(k,v.shape)for k,v in path8().items()])
 g=harbour(False).model();print(len(g['f']))
