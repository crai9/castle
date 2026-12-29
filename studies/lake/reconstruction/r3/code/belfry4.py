"""Alternative east court. Keep the gallery, the stair house, its lower portal and stair volume at J.
Turn the entry of a separate bell house around the court, open both to the 64 m walk.
"""
from core4 import *
from mason3 import *
from north3 import *
from palm3 import *
G1=np.array([-8.56,-1.85,-18.75,-11.08,-3.11,3.55,10.27,1.2,0.,0.])
G2=np.array([-6.65,0.,0.,0.,-2.31,2.61,7.64,1.15,0.,0.])
def bellpos(d):return np.array([65.,16.])+d[1:3]
def adapt(k,v,grey,d):
 n=part(k)
 if n in ('STR_RoundGrandTower','STUDY_Skyline_RoundTower'):
  # The arch spring and both unaltered stair landings are below the eave. Shorten the conical roof only.
  w=v.copy();w[:,2]+=d[0]*np.clip((v[:,2]-115.58)/(142.14-115.58),0.,1.)
  return w
 if n in ('STR_ClockBellTower','STUDY_Skyline_ClockAndLanterns','Rear_BelfryDressings','Rear_Bell','Rear_BelfryCrown'):
  w=v.copy()
  if k=='STR_ClockBellTower' and d[2]<-12.:
   # Four independent south and north wall solids below the belfry, with one archway.
   assert np.all((v[8:40,:2]>[61.99,11.09])&(v[8:40,:2]<[68.,20.91]))
   w[8:40,:2]=np.array([130.,32.])-w[8:40,:2]
  w[:,:2]+=d[1:3]
  w[:,2]+=d[3]*np.clip((v[:,2]-68.33)/(89.8-68.33),0.,1.)
  w[:,2]+=d[4]*np.clip((v[:,2]-119.81)/(132.29-119.81),0.,1.)
  return w
 if n in ('STR_EastConicalTower','STR_EastSpireTower','STUDY_Skyline_EastLanterns','STR_EastGothicWing','STUDY_Skyline_EastRange'):
  w=v.copy();a=np.clip((32.15-v[:,1])/(32.15+15.4),0.,1.)
  # Rigid wing core and front turrets. Shorten the connecting gallery, preserving the upper abutment.
  if n=='STUDY_Skyline_EastLanterns':
   a=np.where(v[:,0]>65.,1.,0.)
  elif n.startswith(('STR_EastConical','STR_EastSpire')):a[:]=1.
  else:
   # Rigid hall assemblies do not inherit the ramp gradient.
   hall=v[:,1]<-10.8
   if k=='STR_EastGothicWing':
    hall[:]=False;hall[:(76 if grey else 92)]=True
   elif k.startswith('STUDY_Slate_'):
    if v[:,1].min()<-10.5 and v[:,1].max()<-5:hall[:]=True
   a[hall]=1.
  w[:,:2]+=d[5:7][None,:]*a[:,None]
  w[:,2]+=d[7]*np.clip((v[:,2]-38.)/15.,0.,1.)*a
  return w
 return None
def coverbridge(b,x,y,w,d,z):
 # Low open crossing, both openings and approaches stay clear up to the curved walk.
 b.block('Spine','dark',[x,y],44.2,z-.45,w+.26,d)
 b.block('String','trim',[x,y],z-.45,z-.17,w+.49,d)
 b.block('Walk','stone',[x,y],z-.17,z,w+.18,d)
 for side in [-1,1]:
  c=x+side*(w*.5-.17)
  b.block('Kerb','wall',[c,y],z,z+.79,.34,d)
  b.block('Parapet','trim',[c,y],z+.79,z+1.02,.47,d)
  for j in [-1,0,1]:
   b.block('Piers','wall',[c+side*.14,y+j*.31*d],46.,z-.60,.73,.60,0,False,(.71,.8))
   b.block('Piers','trim',[c+side*.14,y+j*.31*d],z-.61,z-.44,.68,.58,0,True)
def stairstation(b,d,ornate=True):
 if d[2]>-12.:return
 bell=bellpos(d);north=bell[1]+4.9
 b.select('StairHouse')
 # Original 2 m wall and 2.2 x 3.8 m opening around the full unmodified 5.4 x 5.4 x 41.9 m reserve.
 x,y=65.,16.;z=64.;r=4.9;C=np.array([x,y])
 def wall(x0,x1,y0,y1,z0,z1,m='wall',tag='Shaft',decor=False):
  b.block(tag,m,C+[(x0+x1)/2,(y0+y1)/2],z0,z1,x1-x0,y1-y0,0,decor)
 wall(-2.9,2.9,-2.9,2.9,63.20,64.,'stone','Base')
 for s in [-1.,1.]:
  lo,hi=sorted([s*2.9,s*r]);wall(lo,hi,-r,r,z,79.)
  lo,hi=sorted([s*1.1,s*2.9]);wall(lo,hi,-r,-2.9,z,67.8)
 wall(-2.9,2.9,-r,-2.9,67.8,79.)
 wall(-2.9,2.9,2.9,r,z,79.)
 # Inset upper turret with a square, airy cap.
 for i in range(4):
  a=i*pi/2;u,t=plane(a)
  for rad,zz,hh,wid in [(4.9,79.,79.42,10.11),(4.38,79.42,79.79,9.17),(3.73,79.79,80.09,8.17)]:
   b.block('Belt','trim',C+u*((rad+2.94)*.5),zz,hh,rad-2.94,wid,a)
  for j in range(4):
   h=80.09+j*6.46;rr=3.76
   portal(b,'Windows',C,a,2.94,rr,3.35,3.35,h,h+6.46,h+1.52,h+3.9,1.17,1.34,glass='glass',windows=2,deco=2)
   b.block('Corner','wall',C+(u+t)*3.56,h,h+6.46,.42,.42,a)
   b.block('Pilaster','trim',C+(u+t)*3.804,h,h+6.46,.361,.361,a,True)
  for j in range(5):
   h=80.09+j*6.46
   b.block('String','trim',C+u*3.75,h,h+.15,.29,7.63,a,True)
 for i in range(4):
  a=i*pi/2;u,t=plane(a)
  b.block('Cornice','trim',C+u*3.48,105.93,106.31,1.12,7.1,a)
 b.block('Slab','trim',C,106.31,106.69,8.37,8.37)
 for j in range(4):
  u,t=plane(j*pi*.5)
  b.block('Merlons','wall',C+u*3.89,106.69,107.04,.42,7.4,j*pi*.5)
  for x0 in [-3.2,-1.61,0.,1.61,3.2]:
   b.block('Crenels','trim',C+u*3.89+t*x0,107.04,107.61,.54,.77,j*pi*.5,True)
 b.block('Hip','slate',C,106.69,109.18,7.03,7.03,0,False,(.47,.47))
 b.block('Perch','lead',C,109.18,109.33,3.42,3.42,0,True)
 b.rod('Finial','metal',np.r_[C,109.18],np.r_[C,111.37],.123,.04,n=8,decor=False)
 # New south foot, full support under the projecting mass.
 b.select('BelfryFoot')
 b.block('Foundation','dark',bell,36.81,61.48,11.51,11.51,0,False,(.888,.888))
 b.block('Plinth','wall',bell,61.48,63.20,10.13,10.13)
 b.block('Collar','trim',bell,63.115,63.20,10.27,10.27)
 for i in range(4):
  a=i*pi/2;u,t=plane(a)
  b.block('Trim','trim',bell+u*3.95,63.20,64.,2.118,10.014 if i%2 else 5.77,a)
 # Link at the original door datum; test both travel directions.
 z0=(north+11.10)/2
 b.select('ClockCourt')
 coverbridge(b,(bell[0]+65.)/2,z0,6.59,11.10-north,64.)
def courtrel(d):
 def newpos(k,v,grey,mode):
  w=adapt(k,v,grey,d)
  if w is None:return works(k,v,grey,mode)
  return w,None,k
 return newpos
def extra4(d=G1,grey=False):
 b=Store(grey);stairstation(b,d)
 return b
def case4(d=G1,grey=False,mode='arcade'):
 return combine(updated(context(grey),mode,grey,courtrel(d)),add_model(mode,grey).model(),field(grey).model(),hothouse(grey).model(),extra4(d,grey).model())
def pilot(tag='belltwo',d=G1):
 q=fit4(fix=d);dump(A/(tag+'.json'),q)
 g=case4(d)
 topo=Field(g,bed)
 for k in ['STR_ClockBellTower','STR_EastConicalTower','STR_EastSpireTower','STR_EastGothicWing','R3_BelfryFoot_Foundation','R3_ClockCourt_Spine']:
  v=g['v'][indices(g,k)];v=v[v[:,2]==v[:,2].min()];print(k,(topo(v)-v[:,2]).min().round(3))
 topmap(g,tag+'-plan',[46,108,-33,42],10)
 crops={'low':[4690,0,7420,1450],'high':[4360,0,6700,1127],'below':[807,0,1660,390],'ivy':[0,0,1540,976],'winter':[733,0,2684,1354],'autumn':[101,210,1150,826],'wide':[870,110,1662,879]}
 for n,box in crops.items():diag(g,tag,n,q['cameras'][n],w=990 if n in ['low','high','ivy']else 801,box=box)
if __name__=='__main__':pilot()
