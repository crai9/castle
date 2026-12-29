"""Q • two supported, open doorways and a lower double arcade to the stair in the rotunda."""
from test19 import *
from math import atan2, radians
import north3
from mason3 import Z,arch
z19=66.338
cap19=70.49
ctr19=rot19
az19=theta19
rotR=5.2465
wallR=4.001
n19=12
slit19=128.9
def tab19(b,key,mat,p,a,d,ri,ro,z,h,dec=False):
 u,t=plane(a)
 quad=np.array([p+plane(a+sign*d)[0]*r for r,sign in [(ri,-1),(ro,-1),(ro,1),(ri,1)]])
 b.layers(key,mat,[np.c_[quad,np.full(4,j)]for j in (z,h)],decor=dec)
def walls19(b,p,a,extent,ri,ro,z,h,n=12):
 for i in range(n):
  da=extent/n
  tab19(b,'Retainer','wall',p,a+da*(i+.5),da/2,ri,ro,z,h)
def floor19(b,p,ri,ro,z,h,a,e,n=12,name='Deck',mat='stone',decor=False):
 for j in range(n):tab19(b,name,mat,p,a+(e-a)*(j+.5)/n,(e-a)/(2*n),ri,ro,z,h,decor)
def connect19(b):
 a=rot19+axis19*4.874;c=small19-axis19*2.163
 b.select('RoundLink')
 vault(b,a,c,z19-.26,52.5,3.064,2,.734,2.371)
 belt(b,a,c,z19-.26,z19,3.231)
 # Leave the ends solid up to the exterior jambs. Sockets continue across both stone thresholds.
 start=a+axis19*.471;end=c-axis19*.516
 covered(b,start,end,3.051,z19,z19+2.702,8,z19+.367,1.264,.712,.622,.354,True)
 for off in (-1.,1.):
  delta=east19*off*1.202
  for f,l in [(a-.391*axis19,start),(end,c+.085*axis19)]:
   spanwall(b,f+delta,l+delta,z19,z19+2.702,.646,'wall','Jamb')
  for j in range(1,8):
   x=start+(end-start)*j/8+off*east19*1.546
   b.block('Nibs','trim',x,z19,z19+2.639,.249,.211,theta19,True)
   b.block('Nibs','coping',x,z19+2.198,z19+2.444,.306,.263,theta19,True)
 belt(b,a,c,z19+2.702,z19+2.848,3.261)
 lane.weather(b,(a+c)/2,z19+2.848,69.726,3.319,np.linalg.norm(c-a),theta19)
def turret19(b):
 # The cone is retained. A continuous lower stone drum carries the floor and window.
 b.select('Small')
 a=theta19+pi;N=8;p=small19;r=2.625
 for l in ['Foot','Shaft','Skirt','Brackets']:b.data.pop('R3_Small_'+l,None)
 north3.foot(b,p,r,57.,z19,N,a-pi/N)
 b.cyl('Floor','stone',p,z19-.002,z19,2.441,N=N,phi=a-pi/N)
 # West and north, an offset slit and two straight loops in the fitted stone.
 for i in range(N):
  angle=a+i*2*pi/N;u,t=plane(angle)
  if i==0:
   portal(b,'Shaft',p,a,1.751,2.442,1.017,.725,z19-.009,69.78,z19,68.962,.319,1.423,shape=.375,glass=None,deco=1,ns=10)
   continue
  if i==1:
   # Equal depth across the splayed slit. Shift the centre toward the western edge.
   ri=1.743;ro=r*cos(pi/N);dx=.514
   ey=p+t*dx
   va=[p+u*ri-t*(ri*np.tan(pi/N)),p+u*ro-t*r*sin(pi/N),p+u*ro+t*(dx-.49),p+u*ri+t*(dx-.356)]
   b.layers('Shaft','wall',[np.c_[va,np.full(4,z)]for z in [z19,69.78]])
   portal(b,'Shaft',ey,angle,ri,ro,.49,.356,z19,69.78,66.819,67.318,.187,.342,shape=.21,glass='warm',ns=6,relief=.093,splay=.039)
  elif i in [3,5,7]:
   portal(b,'Shaft',p,angle,1.746,r*cos(pi/N),r*sin(pi/N),1.746*np.tan(pi/N),z19,69.78,67.56,68.114,.198,.309,glass='recess',ns=6,relief=.091)
  else:tab19(b,'Shaft','wall',p,angle,pi/N,1.891,r,z19,69.78)
 b.band('Shoe','trim',p,69.515,69.711,2.447,2.677,N,a-pi/N)
 brackets(b,p,r-.14,69.8,.38,N*2,a-pi/N,.682,.314)
def hood19(b):
 # Continuous hollow copper roof, cut a high entrance from the lamp gallery.
 p=rot19;theta=theta19-pi/12
 low=71.42;peak=78.905;rise=peak-low;Rr=5.3275
 gate=73.576
 zt=np.arcsin((gate-low)/rise)
 levels=np.r_[np.linspace(.0,zt,4),np.linspace(zt,1.5,10)[1:]]
 k=24
 for i in range(k):
  a=theta+i*2*pi/k
  in_gate=i in [3,4,5]
  for j,(m,n)in enumerate(zip(levels,levels[1:])):
   if in_gate and j<3:continue
   sec=[]
   for v in [m,n]:
    h=low+rise*sin(v);r=Rr*cos(v)
    sec.append([xyz(p+plane(a+off)[0]*(r-s),h)for off,s in [(0.,.216),(0.,0.),(2*pi/k,0.),(2*pi/k,.216)]])
   b.layers('Roof','copper',sec)
   if i%2==0:b.rod('Ridges','lead',sec[0][1],sec[1][1],.061,n=7)
  if not in_gate:
   tab19(b,'Table','trim',p,a+pi/k,pi/k,wallR,5.424,cap19,71.13)
   tab19(b,'Table','wall',p,a+pi/k,pi/k,wallR,5.431,71.13,low)
   if i%2:
    u=plane(a)[0];c=p+u*5.321
    b.block('CrownPosts','trim',c,low,low+.462,.312,.369,a,True)
    b.rod('CrownPosts','trim',xyz(c,low+.462),xyz(c,low+1.32),.21,.018,n=5)
 b.cyl('TopPlate','copper',p,low+rise*sin(1.5)-.11,peak,.438,.371,k,theta)
 # Stone jambs meet both sides of the gallery. The non-radial landing is wider to the east.
 d=lane.at(-3.803)
 for sign in [1.,-1.]:
  start=d+lane.t*sign*1.511
  axis=theta+pi/12*(3 if sign==1 else 6)
  joint=p+plane(axis)[0]*4.966
  spanwall(b,start+lane.u*.09,joint,cap19,73.653,.594,'wall','PortalWall')
  spanwall(b,start+lane.u*.125,joint,73.522,73.849,.768,'trim','PortalBand')
 for lowz,hi,r,mat in [(cap19-.272,cap19,4.695,'stone'),(73.58,73.946,4.725,'trim')]:
  xy=MultiPoint([d+lane.u*.11+lane.t*sign*1.788 for sign in [1.,-1.]]+[p+plane(theta+i*pi/12)[0]*r for i in [3,6]]+[p+plane(theta+4.5*pi/12)[0]*3.477]).convex_hull
  vv=np.array(xy.exterior.coords)[:-1]
  b.layers('Threshold','stone'if mat=='stone'else'trim',[np.c_[vv,np.full(len(vv),z)]for z in (lowz,hi)])
 # A stepped weathering course above the portal, buried ends under the dome and lamp gallery.
 b.block('Canopy','slate',d-lane.u*.375,73.89,74.424,3.167,1.145,lane.phi,False,(.884,.616))
def upper19(b):
 # A 24-riser flight descending around the inside edge, 1.74 m usable width.
 p=rot19;n=24;ds=np.deg2rad(8.32)
 a=np.deg2rad(12.);w=1.876;d=3.882
 da=(cap19-z19)/n
 floor19(b,p,1.54,4.065,cap19-.285,cap19,np.deg2rad(-73.28),a,11,'Landing')
 floor19(b,p,3.995,5.287,cap19-.199,cap19,np.deg2rad(-76.2),np.deg2rad(-32.1),6,'LandingReturn')
 for i in range(n):
  th=a+ds*i;z=cap19-da*(i+1)
  if i<n-1:tab19(b,'Flight','stone',p,th+ds*.5,ds*.5,w,d,z-.248,z)
  for j in [w+.054,d-.046]:
   u=plane(th+.5*ds)[0];pos=p+u*j
   b.rod('Pickets','iron',xyz(pos,z-.079),xyz(pos,z+1.008),.034,n=7)
   b.rod('Rail','oak',xyz(p+plane(th)[0]*j,z+da*.5+1.),xyz(p+plane(th+ds)[0]*j,z-da*.5+1.),.059,n=7)
  if i%3==0 and i<n-2:
   tab19(b,'Carriage','wall',p,th+.5*ds,.462*ds,d-.206,4.092,z-.458,z-.203)
 for i in range(11):
  t=np.deg2rad(-73.28)+(a+np.deg2rad(73.28))*i/11
  y=np.deg2rad(-73.28)+(a+np.deg2rad(73.28))*(i+1)/11
  u=plane(t)[0];v=plane(y)[0]
  b.rod('Pickets','iron',xyz(p+u*1.647,cap19-.058),xyz(p+u*1.647,cap19+1.),.04,n=7)
  b.rod('Rail','oak',xyz(p+u*1.647,cap19+1.),xyz(p+v*1.647,cap19+1.),.064,n=7)
def round19(b):
 b.select('Rotunda')
 for name in list(b.data):
  if name.startswith('R3_Rotunda_') and not name.endswith(('_Foot','_Finial','_Skirt')):del b.data[name]
 p=rot19;d=pi/12;r=rotR;ri=wallR
 towerwall(b,p,r,ri,12,theta19,61.62,z19-.264,[(61.712,z19-.308,1.442,62.652,64.79,.979,.44,2,dict(deco=2,splay=.099,glass='glass'))])
 b.cyl('Floor','stone',p,z19-.264,z19,r+.072,N=12,phi=theta19-d)
 for i in range(n19):
  a=theta19+i*2*d
  args=(b,'Shaft',p,a,ri*cos(d),r*cos(d),r*sin(d),ri*sin(d),z19-.005,cap19)
  if i==0:portal(*args,z19,68.969,.312,1.661,glass=None,shape=.293,ns=12,relief=.113)
  elif i==2:tab19(b,'Shaft','wall',p,a,d,ri,r,z19,cap19)
  else:portal(*args,z19+.695,69.213,.862,1.55,glass='glass',shape=.385,ns=12,windows=2,deco=2,splay=.092)
 for z in [62.004,z19-.324]:b.band('Cords','trim',p,z,z+.217,r-.048,r+.132,12,theta19-d,True)
 for j in range(36):
  a=theta19+2*pi*j/36;u=plane(a)[0]
  if j in [5,6,7,8]:continue
  b.block('Shoulder','trim',p+u*5.212,70.045,70.491,.341,.19,a,True,top=(1.564,1.476))
 hood19(b)
 upper19(b)
def replace19(b):
 for k in list(b.data):
  if k.startswith('R3_RoundLink_'):del b.data[k]
 turret19(b);connect19(b);round19(b)
def stairpts19():
 p=rot19
 # Centre paths. Distances along the centre and the two edges are tested separately.
 start=lane.at(-3.36)
 q=np.array([start,lane.at(-3.81),p+[2.523,-3.222],p+[2.583,-2.48],p+plane(np.deg2rad(-25))[0]*2.91])
 def interp(q,n=26):return np.concatenate([np.linspace(a,b,n,endpoint=False) for a,b in zip(q,q[1:])])
 run=np.array([p+plane(a)[0]*2.91 for a in np.deg2rad(np.linspace(-25,12.,24))])
 top=np.vstack([interp(q),run[:-1]])
 curved=[(a,z19+(23-i)*.173)for i in range(24)for a in np.deg2rad(np.linspace(12+(i+.1)*8.32,12+(i+.9)*8.32,5))]
 low=np.array([p+plane(a)[0]*2.91 for a in np.deg2rad(np.linspace(212.,251.3812,36))])
 bottom=np.vstack([low[:-1],np.linspace(p+2.91*axis19,small19,251)])
 return dict(vestibule=np.c_[top,np.full(len(top),cap19)],stairs=np.array([xyz(p+plane(a)[0]*2.91,z)for a,z in curved]),low=np.c_[bottom,np.full(len(bottom),z19)])
def runcheck19(g,verbose=True,width=.595):
 out={}
 paths=stairpts19()
 # Triangles near the walk. The local vertical interval is varied per riser.
 tr=g['v'][g['f']]
 take=np.all(tr.max(1)>np.array([2.,155.,65.99]),axis=1)&np.all(tr.min(1)<np.array([16.8,185.9,80.]),axis=1)
 s={**g,'f':g['f'][take],'ids':g['ids'][take]}
 tri=tr[take]
 lo=tri[:,:,2].min(1);hi=tri[:,:,2].max(1)
 del tr
 for key,line in paths.items():
  v=np.gradient(line[:,:2],axis=0)
  across=(v[:,::-1]*[-1.,1.])/np.linalg.norm(v,axis=1)[:,None]
  probes=np.vstack([line+np.c_[across*k*width,np.zeros(len(v))]for k in [-1.,-.5,0.,.5,1.]])
  hit=[];hmin=99.;total=0;bad=Counter()
  for z in np.unique(probes[:,2]):
   p=probes[probes[:,2]==z]
   mask=(hi<=z+2.578)&(hi>=z-1.)
   z0,k,_=Field({**s,'ids':s['ids'][mask],'f':s['f'][mask]})(p,True)
   lower=abs(z0-p[:,2])>.003
   mask2=(lo>z+.001)&(lo<z+6.)
   h,j,_=Field({**s,'v':s['v']*[1.,1.,-1.],'ids':s['ids'][mask2],'f':s['f'][mask2]})(p,True)
   delta=-h-z
   hmin=min(hmin,delta.min())
   tall=delta<2.18
   total+=int(np.sum(lower|tall))
   if lower.any():
    bad.update(k[lower]);hit.extend([list(np.r_[pt,zact])for pt,zact in zip(p[lower],z0[lower])])
   if tall.any():bad.update(j[tall])
  if verbose:print(key,len(probes),total,round(hmin,3),bad.most_common(6),np.round(hit[:1],3))
  out[key]=dict(count=len(probes),bad=total,bearing=bad,failed=hit[:16],head_min=hmin)
 return out
def up19(grey=False):
 b=Store(grey)
 north3.cone(b.select('Small'),q18['small'],'small')
 north3.cupola(b.select('Rotunda'),q18['dome'])
 replace19(b)
 return b
def test19(grey=False,prev=None):
 if prev is None:prev=detail('Crown18',grey)
 return combine(select(prev,lambda n:not n.startswith(('R3_Rotunda_','R3_Small_','R3_RoundLink_'))),up19(grey).model())
def preview19():
 c=pairs15()['core']
 for grey in [True,False]:
  t=test19(grey)
  runcheck19(t)
  if not grey:
   exposed19(t,c)
   for k in 'NU':
    n=orig13[k];diag(t,'landing19',n,c[n],783,boxes19[k])
if __name__=='__main__':preview19()
