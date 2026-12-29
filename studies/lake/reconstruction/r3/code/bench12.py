"""Matched near terrain, wall heads, reserved doorway, stair and garden trials. One common physical assembly."""
from site12 import *
from east12 import score12
from ledges4 import scar
from live11 import quick,spur11
import terrace12
from terrace12 import H11,ctrl12,changed12
from check8 import loads4
import shapely
postSite=np.array([-65.166,75.394,76.944,4.034,29.77])
garden=np.c_[post12.path(postSite)]
ch12=dict(terrace12.proposal,fore=.875,back=.585,walk=.014,upper=.094,lower=.08,neck=.34,keep=.49,old=0.)
d12=d11.copy()
d12[:10]+=np.array([-1.328,0.,0.,0.,-1.934,3.428,7.708,2.439,0.,2.128])
def relief(v,rise=1.):
 # Regrade a single connected patch with the outward bank turning low beside the lower stair.
 # The clipped slope is independent of cameras, never a floating shell. Both files use identical samples.
 mask=(v[:,2]>27.)&(v[:,0]>11.)&(v[:,0]<58.)&(v[:,1]>158.)&(v[:,1]<211.)
 q=v[mask].copy();x,y,z=q.T
 edge=np.clip(.33*(x-33.5),-.7,2.76)+195.1
 fl=ease(edge+2.23,edge-3.08,y)*ease(2.086,5.945,np.hypot(np.maximum(0.,x-33.54),np.maximum(0.,195.1-y)))
 pivot=ease(10.9,4.6,np.hypot(x-39.46,(y-189.37)*1.12))
 arch=ease(16.94,7.78,np.hypot(x-33.2,(y-181.71)*1.09))
 bell=ease(11.7,4.7,np.hypot(x-23.8,(y-183.9)*.89))
 bench=np.maximum.reduce([pivot,arch,bell])
 fall=ease(161.,170.,y)*ease(11.2,18.9,x)*ease(30.,43.,z)
 crest=53.689+.238*irregular(x,y)+.229*np.sin(x*.93-y*.13)+.45*ease(194.,184.,y)
 crest+=ease(186.,169.,y)*2.769+bell*3.39-.126*np.maximum(0,x-42.)
 crest-=np.maximum(0,y-194.54)*.414
 z+=rise*fall*fl*bench*np.maximum(0,crest-z)
 w=v.copy();w[mask]=q
 return w
def scar12(g,b,seed=12703):
 terrain=Field(g,bed)
 rng=np.random.default_rng(seed)
 x0=39.46;y0=190.44
 pts=[(26.,183.51),(24.42,188.41),(28.8,185.),(30.63,183.),(34.8,179.19)]
 for a in np.linspace(-2.2,1.64,36):
  a0=a+rng.normal(0,.04)
  for t in range(3):
   r=7.14+t*2.2+rng.uniform(-.17,.72)
   x=x0+cos(a0)*r;y=y0+sin(a0)*r
   if y>193.+np.clip(.33*(x-33.),-.95,3.):continue
   pts.append((x,y))
 b.tag='TER_R3'
 kk=0
 for u,z in zip(pts,terrain(np.array(pts))):
  x,y=u;r0=np.hypot(x-x0,y-y0);c=np.array([x,y,z])
  vec=(np.array([x0,y0])-c[:2])/r0;rad=rng.uniform(.66,2.17)
  h=rng.uniform(.67,2.58)*(.56 if r0<7.99 else 1.)
  if r0<9.:h=min(h,54.97-z)
  if h<.31:continue
  if y>192.:h*=.82
  scar(b,c,vec,rad,rad*rng.uniform(.91,1.42),h,-.08*rad,rng,rng.choice(['stonebed','crag','rock'],p=[.44,.38,.18]),'DomeBedding',max(3.32,.66*h+rad*1.54),rad<1.)
  kk+=1
 return kk
def setup12(d=d12,leaves=False,control=ch12,site=postSite,rise=1.):
 move,forms=H11(d,leaves=leaves)
 change=changed12(move,ctrl12(control))
 def morph(k,v,grey,m):
  w,sel,ren=change(k,v,grey,m)
  if w is None:return w,sel,ren
  if k in ['P3_RockHill','TER_RearCrossingBank']:w=relief(w,rise)
  return w,sel,ren
 def add(grey):return forms(grey)+[post12.build(site,grey)]
 return morph,add
def outcrop12(t,b):
 # Guard the new garden threshold, without regenerating unrelated but seeded areas of crag.
 count=0
 for key,parts in b.data.items():
  if key not in ['TER_R3_Headland','TER_R3_Deep','TER_R3_Needles','TER_R3_Talus','TER_R3_Scree']:continue
  use=[]
  for item in parts:
   v=item[0]
   if v[:,0].min()<-54. and v[:,0].max()>-69.65 and v[:,1].min()<80.1 and v[:,1].max()>70.8 and v[:,2].max()>62.46:count+=1
   else:use.append(item)
  b.data[key]=use
 ss=scar12(t,b);print('bedrock retained',count,'removed and',ss,'added')
def use12(folder,base):
 g=dict(np.load(M/'h11-raw.npz'));g=select(g,lambda k:not k.startswith('TER_R3_'))
 b,rows=clusters(g);face4(g,b);bank8(g,b,folder);spur11(b);outcrop12(base,b)
 return b,rows
def initial12(k='I9',control=ch12,site=postSite,d=d12,rise=1.):
 t=detail('Gate11')
 morph,forms=setup12(d,control=control,site=site,rise=rise)
 t=pilot10(morph,forms)
 b=Mason(False);n=scar12(t,b);print('caps',n)
 t=combine(t,select(detail('Gate11'),lambda k:k.startswith('TER_R3_')),b.model())
 q=bearing(t,site,True)
 e={str(w):treads(t,True,w)for w in [1683,3366]}
 g=bench10.test_zbuffer(t,k)
 posts12(t,16.*(1.-control['walk']))
 routes(t);probe(t,k);quick(t)
 support=loads4(t)
 for name in ['R3_GardenWard_Foot','R3_GardenLoggia_SpringPier','R3_Observatory_Foot']:
  print('embed',name,support[name]['min'])
 measured=dict(visibility=e,garden=q,loads=support,shift=g,control=control,d=d,site=site)
 return t,measured
if __name__=='__main__':
 t,r=initial12();dump(study12/'I9-stats.json',r)
 np.savez(M/'I9-quick.npz',**t)
 keys=['below','above','autumn','ivy','low','high','winter','wide','up','reverse']
 c={**TEST,**camp[1],**cameraSet12(),'ivy':eye}
 for n in keys:
  area={'winter':[3430,0,5630,2650],'low':[2800,50,7419,1835],'above':[1,1,1800,870],'high':[3000,60,6500,1460],'below':[874,0,1683,367]}
  diag(t,'I9',n,p=c[n],w=1080,box=area.get(n))
 for j,c in enumerate(camp):
  nscan(t,c,'I9-'+str(j),False)
