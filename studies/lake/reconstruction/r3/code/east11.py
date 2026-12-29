"""Keep the Grade 2 approach fixed. Move the full reserved volume to the hollow belfry.
Rebuild the porter's court at its surveyed level, including the depth of the doorway.
Three siting tests for the small lantern above the south gallery."""
from great10 import *
import belfry4
from joint11 import study,watch0
from mason3 import Store as Mason
from mason3 import plane as basis
import score8
from solid7 import project
original=np.array([65.,16.])
def station(d):return original+d[1:3]
def collar11(b,c,z0,z1,outer,inner=2.912,m='trim',tag='Drip'):
 b.select('OpenBell')
 for i in range(4):
  n,t=basis(i*pi/2)
  b.block(tag,m,c+n*(outer+inner)/2,z0,z1,outer-inner,2*(outer if i%2 else inner),i*pi/2)
def effect11(k,v,sel,d,width,grey):
 """Shifted shell with a separated springing height, clear stair and an open belfry balcony."""
 n=part(k);c=station(d);z=v[:,2].astype(float)
 if n not in ('STR_ClockBellTower','STUDY_Skyline_ClockAndLanterns','Rear_BelfryDressings','Rear_Bell','Rear_BelfryCrown'):return None
 w=v.copy()
 # Keep the 5.8 m inner room and 2.2 m door. Scale the exterior below the cornice.
 s=width/4.9
 a=v[:,:2]-original
 wide=np.sign(a)*(abs(a)+np.clip((abs(a)-2.90)/(4.9-2.9),0.,1.15)*(width-4.9))
 w[:,:2]=wide+c
 # Everything below the clock lip except the daily walk follows the storey height.
 # The bell clapper must also be above the interior reserve, including the greybox.
 top=132.29+d[3]+d[4]
 h=np.array([63.2,68.25,90.,99.5,103.,106.6,107.3,111.03,115.79,117.,118.6,119.8,132.29,149.])
 levels=np.array([63.2,68.25,90+d[3],99.5+d[3],103.+d[3],106.6+d[3],107.3+d[3],102.54,110.031,110.99,112.18,113.07,top,top+12.5])
 assert np.diff(levels).min()>.31,(h,levels)
 w[:,2]=np.interp(z,h,levels)
 if n=='Rear_Bell':
  w[:,2]=106.231+(z-111.03)*.812
  w[:,:2]=a*.812+c
 if k=='STR_ClockBellTower':
  w[8:40,:2]=c-wide[8:40]
  sel=np.ones(len(v),bool);sel[56:64]=False;sel[96:120]=False
  # Keep the bell crossbeam and bronze in contact across the interior at all heights.
  w[272:280,2]=110.053+(z[272:280]-115.6584)*.87
 if n=='Rear_BelfryCrown':
  w[:,:2]=a*s+c
 return w,sel,k
def deck(d,width):
 c=station(d)
 # Straight diagonal on a horizontal alignment between two cardinal entrances.
 ea=np.array([65.,11.1]);eb=c+[0,width]
 return ea,eb
def stairlink(d,width=4.54):
 a,b=deck(d,width)
 def road(pts,count):return np.vstack([np.linspace(x,y,count,endpoint=False)for x,y in zip(pts,pts[1:])]+[np.array(pts[-1:])])
 # Orthogonal thresholds have the full wall thickness. The deck has parallel straight guards.
 return dict(bell_entry=dict(points=np.c_[road([original,a,b,station(d)],69),np.full(208,64.)],width=.987),bell_clear=dict(points=np.c_[np.linspace(a,b,66)[13:-13],np.full(40,64.)],width=2.046))
def link(b,c,d,width):
 # Face contacts on both level landings. Inset plain masonry and courses around the daylight opening.
 a,e=deck(d,width)
 z=64.;north=e[1]
 b.select('ClockCourt')
 belfry4.coverbridge(b,65.,(11.10+north)/2,6.83,11.10-north,z)
 for k in b.data.keys():
  if k.startswith('R3_ClockCourt_'):
   for v,*_ in b.data[k]:v[:,0]+=(11.10-v[:,1])/(11.10-north)*(c[0]-65.)
 # South return and roofs for the vestibule. Keep body and door of the original landing.
 for z0 in (90.,99.5,106.6):
  collar11(b,c,z0+d[3],z0+d[3]+.699,width+.316,2.924 if z0>106 else width-.46)
 # Upper landing curb and stiffeners on the inside, with 20 cm free between reserve and stone.
 collar11(b,c,106.108,106.303,width-.98,2.846,'stone','Gantry')
 for i in range(4):
  a=i*pi/2;u,t=basis(a)
  for side in [-1,1]:
   b.block('Gantry','iron',c+u*3.30+t*2.658*side,105.10,106.114,.50,.58,a,True,(1.30,1.18))
 # Clapper is below the timber hanger. A real iron strap spans the gap to the head beam.
 b.rod('Pin','iron',xyz(c,109.74),xyz(c,110.92),.134,n=8)
def newwatch(b,d,grey,kind,refz=108.84):
 # Compact turret, below the sightline from the lawn. No primary stair inside this case.
 p=d[10:12];hh=d[12]
 height=hh-12.8
 dx=.84 if kind!='wing' else .91
 for k in list(b.data):
  if not k.startswith('R3_Watch_'):continue
  for v,*_ in b.data[k]:
   v[:,:2]=p+(v[:,:2]-site5)*dx
   v[:,2]=np.interp(v[:,2],[47.,62.89,64.,96.91,106.54,108.84],[35.,62.89,64.,height,height+7.,height+7.74])
  if k.split('_')[-1] in ('Lantern','Copper','Kerb','Stile','Cap','Finial'):del b.data[k]
 # Provide a real blind doorway toward the gallery. Southern watch is accessed from the main gallery at 64 m.
 b.select('Watch')
 b.block('Door','oak',p+[3.235*dx,0.],64.,68.41,.19,2.74*dx)
 b.block('Copper','slate',p,height+7.,height+8.64,7.093*dx,7.093*dx,0,False,(.32,.32))
 for u in ringpoints(4,4.55*dx,pi/4):
  b.rod('Valley','lead',xyz(p+u,height+7.27),xyz(p+u*.193,height+8.69),.098,.064,n=6)
 b.cyl('Kerb','trim',p,height+8.64,height+8.89,1.07*dx,.991*dx,8,pi/8)
 b.cyl('Lantern','warm',p,height+8.89,height+10.11,.782*dx,N=8,phi=pi/8)
 for u in ringpoints(8,.749*dx,pi/8):
  b.rod('Stile','lead',xyz(p+u,height+8.76),xyz(p+u,height+10.15),.061,.049,n=6)
 b.cyl('Cap','slate',p,height+10.11,height+12.61,1.095*dx,.121,8,pi/8)
 b.rod('Finial','lead',xyz(p,height+12.56),xyz(p,hh),.085,.042,n=6,decor=False)
def bodies11(b,d,grey,kind,width):
 c=station(d);guide=station(H5)
 for k in list(b.data):
  if k.startswith(('R3_Transverse_','R3_OpenBell_','R3_ClockCourt_')):del b.data[k]
  if k.startswith('R3_BelfryFoot_'):
   for v,*_ in b.data[k]:
    a=v[:,:2]-guide
    v[:,:2]=np.sign(a)*(abs(a)+np.clip((abs(a)-2.90)/(4.9-2.9),0.,1.15)*(width-4.9))+c
 link(b,c,d,width)
 if kind=='none':
  for k in list(b.data):
   if k.startswith('R3_Watch_'):del b.data[k]
 else:newwatch(b,d,grey,kind)
 return b
def design11(d,leaves=False,kind='shaft',width=4.54,ctor=concept10):
 fn,parts=ctor(d[:10],leaves=leaves)
 def move(k,v,grey,m):
  w,sel,n=fn(k,v,grey,m)
  if w is None:return w,sel,n
  res=effect11(k,v,sel,d,width,grey)
  return res if res is not None else (w,sel,n)
 def forms(grey):
  a=parts(grey);a[3]=bodies11(a[3],d,grey,kind,width)
  return a
 return move,forms
def verify(g,d,W):
 c=station(d)
 for k,val in stairlink(d,W).items():
  path=val['points'];p=path[:,:2];v=np.gradient(p,axis=0);v=v/np.linalg.norm(v,axis=1)[:,None];t=v[:,::-1]*[-1.,1.]
  q=np.vstack([p+b*t for b in [-val['width'],0.,val['width']]])
  f=g['f'];active=(g['v'][f,2].min(axis=1)<66.30)&(g['v'][f,2].max(axis=1)>40.)
  z,n,dzz=Field({**g,'ids':g['ids'][active],'f':f[active]})(q,True)
  m=abs(z-64.)>.004
  print(k,'hits',m.sum(),Counter(n[m].tolist()).most_common(3),q[m][:2].round(3))
 c=station(d)
 # Include face intersections, beyond vertex-only tests.
 tri=g['v'][g['f']];a=xyz(c-2.699,64.101);b=xyz(c+2.699,105.999)
 overlap=np.all(tri.max(1)>a,1)&np.all(tri.min(1)<b,1)
 print('possible reserve issues',Counter(g['names'][g['ids'][overlap]].tolist()))
 v=Field(g,bed)
 print('soil',np.round(v([c,d[10:12]]),3))
def vista(g,label,d,full=False):
 keys=['below','ivy','autumn','winter','low','high']
 data=prepare(g)
 for n in keys:
  z=TEST[n]
  if n=='ivy':z=eye
  if n in ['low','high']:z=cam0[n]
  box={'winter':[885,0,2636,1254],'below':[937,0,1669,341],'ivy':[0,0,1341,953],'autumn':[319,143,1250,824],'low':[5022,0,7420,1753],'high':[4578,0,7196,1420]}[n]
  m,w,h=frustum(n,z,box,846)
  p,alpha=project(g,data,m,w,h)
  Image.fromarray(p).save(R/'pilots'/f'{label}-{n}.png')
def params11(lab):
 d=np.array(read(study/'joint11.json')[lab]['variables'])
 d[8]=0
 if 'lock' in lab:d[5:10]=0.
 return d
def runpilot(key,tag):
 d=params11(key);kind=key.split('_')[0];width=4.54
 g=pilot10(*design11(d,kind=kind,width=width))
 print('eastern trial',tag,d,flush=True)
 verify(g,d,width)
 dump(study/(tag+'-sky.json'),test_zbuffer(g,tag))
 np.savez(M/(tag+'-raw.npz'),**g)
 vista(g,tag,d)
if __name__=='__main__':
 for j,k in enumerate(['shaft_fair_fit','wing_fair_fit','far_fair_fit','shaft_fair_lock']):runpilot(k,'H'+str(j))
