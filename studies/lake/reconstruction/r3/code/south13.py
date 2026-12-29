"""Southern watershed behind the existing valley in the two north-looking-back plates.
Terrain marks use a soft dark edge and are less certain than architectural corners.
A complete joined land solid, with rolling lateral ridges, watershed, and downhill skirt.
"""
from firth13 import *
from mason3 import Store
from scipy.interpolate import PchipInterpolator
# Include usable sky bands only. The middle range is concealed in mist and campus buildings.
snow13={'wide':np.array([[100,333],[180,385],[237,423],[303,436],[370,454],[452,510],[600,610],[678,640],[832,674],[2080,513],[2150,491],[2260,454],[2350,436],[2410,447],[2470,450],[2530,473],[2590,482],[2640,467],[2750,406],[2860,351],[2900,354],[2960,376]]),
 'close':np.array([[100,213],[180,294],[240,326],[290,357],[370,380],[450,394],[600,487],[680,578],[2110,444],[2190,451],[2260,413],[2350,387],[2410,375],[2470,370],[2530,376],[2590,388],[2640,403],[2750,399],[2860,342],[2900,325],[2960,293]])}
def divide13(x):
 return -2487.-.045*x+98.*np.sin((x+220.)/388.)+26.*np.sin((x-94.)/91.)
def survey13():
 pts=[]
 for n,m in snow13.items():
  p=TEST[n];u=rays(n,p,m,False);q=p[:3]+u*2700
  for _ in range(6):
   d=(divide13(q[:,0])-p[1])/u[:,1];q=p[:3]+u*d[:,None]
  pts.extend(q)
 return np.array(sorted(pts,key=lambda a:a[0]))
def knots13():
 a=survey13();s=a[:,0];h=a[:,2]
 x=np.r_[-2980,-2520,-2200,-2070,-1840,-1760,np.arange(-1660,-396,74),-329,-73,243,468,670,892,1027,np.arange(1127,2320,78),2418,2688,3086]
 mid=(x>-396)&(x<1100)
 z=[]
 for i,t in enumerate(x):
  ww=np.exp(-.5*((s-t)/51.)**2)
  z.append((h@ww)/ww.sum() if ww.sum()>1.e-6 else 0.)
 z=np.array(z)
 z[:5]=[130.,426.,536.,621.,715.]
 z[mid]=[470.,368.,304.,266.,285.,305.,335.]
 z[-4:]=[872.,746.,494.,180.]
 z-=np.interp(x,[-2980,-1490,-580,90,1070,1590,2310,3000],[0.,18.,20.,5.,19.,35.,39.,10.])
 return np.column_stack([x,z])
def land13(pts=None,density=1.,grey=False):
 b=Store(grey);b.tag='TER_R3'
 q=knots13()if pts is None else np.array(pts,float)
 nx=int(394*density)+1;ny=int(203*density)+1
 rows,cols=np.mgrid[:ny,:nx]
 x=-3271.+cols*6709./(nx-1);y=-4072.+rows*3267./(ny-1)
 x+=np.where((cols==0)|(cols==nx-1),0,3.3*np.sin(.65*rows+1.06*cols))
 y+=np.where((rows==0)|(rows==ny-1),0,3.6*np.cos(1.3*rows+.814*cols))
 d=y-divide13(x);width=np.where(d>0,1452.,1188.)
 s=x+.16*d+23.*np.sin((y+.5*x)/138.)+11.*np.sin(.024*x-.03*d)
 zz=PchipInterpolator(q[:,0],q[:,1])(np.clip(s,q[0,0],q[-1,0]))
 ribs=.884+.154*np.cos(s/82.)+.092*np.sin(s/41.+d/60.)+.044*np.cos(.065*s-.023*y)
 valley=1.-np.clip((np.hypot(d/width,.025)-.025)*(1.051+ribs-.884),0.,1.3)
 z=zz*valley-18.*(1-valley)
 foothill=188.+.074*np.abs(x)+19.*np.sin(x*.009+y*.006)
 t=y+1579.-64.*np.cos(x/170.)-35.*np.sin(x/87.)
 z=geo.union(z,foothill-405.*(t/699.)**2,61.)
 z+=3.4*np.sin(x*.101+y*.027)+2.4*np.cos(y*.131-.103*x)+2.7*np.sin(.026*x-.041*y)
 edge=geo.ramp(-3260.,-2510.,x)*geo.ramp(3411.,2442.,x)*geo.ramp(-4070.,-3410.,y)*geo.ramp(-836.,-1300.,y)
 # Sink the entire perimeter into the apron, clear of the walkable lake and paths.
 z=np.maximum(-161.,z*edge-111.*(1.-edge))
 top=np.column_stack([x.ravel(),y.ravel(),z.ravel()])
 ix=np.arange(nx*ny).reshape(ny,nx);a=ix[:-1,:-1].ravel();c=a+nx+1
 f=np.vstack([np.c_[a,a+1,c],np.c_[a,c,a+nx]])
 bod=np.r_[ix[0,:-1],ix[:-1,-1],ix[-1,:0:-1],ix[:0:-1,0]]
 foot=top[bod].copy();foot[:,2]=-227.
 u=len(top)+np.arange(len(bod))
 v=np.vstack([top,foot,[[0,-2304,-227.]]]);bot=len(v)-1
 ff=np.vstack([f,np.c_[bod,u,np.roll(u,-1)],np.c_[bod,np.roll(u,-1),np.roll(bod,-1)],np.c_[np.roll(u,-1),u,np.full(len(u),bot)]])
 assert np.min(np.cross(top[f[:,1]]-top[f[:,0]],top[f[:,2]]-top[f[:,0]])[:,2])>1.
 b.add('SouthRange','stonebed',v,ff)
 return b
def grade13(g,p=TEST,w=1820,show=False):
 d={}
 for n,obs in snow13.items():
  sky=profile(g,n,p[n],w=w)[1]
  jj=sky['xy'][:,0].searchsorted(obs[:,0]);q=sky['xy'][jj]
  delta=q[:,1]-obs[:,1]
  d[n]=dict(delta=delta,mean=abs(delta).mean(),median=np.median(abs(delta)),target=obs,xyz=sky['xyz'][jj],first=sky['lab'][jj])
  if show:print(n,round(d[n]['mean'],1),string(delta))
 return d
def sweep():
 base=combine(shoregeom(detail('Court12B')),mountains())
 x=knots13();d={'old':grade13(base,show=True)}
 for i in range(6):
  b=land13(x,density=.92)
  g=combine(base,b.model())
  a=grade13(g,show=True)
  d[str(i)]={'data':a,'ridge':x.copy()}
  s=np.vstack([z['xyz']for z in a.values()]);z=np.hstack([z['delta']for z in a.values()])
  mass=np.exp(-.5*((x[:,None,0]-s[None,:,0])/73.)**2)
  dh=(mass@z)/(mass.sum(1)+.37)
  dh[(abs(x[:,0])>2320)|(x[:,0]<-1818)]=0.
  x[:,1]+=np.clip(1.13*dh,-83.,62.)
 dump(A13/'south.json',d)
if __name__=='__main__':sweep()
