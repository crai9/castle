"""Challenge the previous massing with a protected-east control and an independent low-silhouette north court."""
from phase7 import *
from land8 import motion8,route8,harbour,lamps8
import harbour8 as hb
from geom3 import diag,topmap
from math import atan2
from court3 import crossing
from balance8 import bundle8
from basin3 import wet,clearance
from src.greybox.plate_visibility import raster_faces
from solid7 import cam5,locked
from scipy.spatial import cKDTree
import datum3
from read8 import surf
# Do not add mass over the profile of the original East wing in Ridge.
DEF0=np.zeros(10)
DEF1=np.array([-8.3,-2.60,-19.8,-13.36,-3.75,1.76,11.01,-2.51,0.,0.])
domeXY=np.array([38.72,190.21])
def observatory8(shell,grey):
 # One fewer storey and a shorter link. Regenerate the link to match both ends.
 a=datum3.p['eastDome'];fact=.923
 for n in list(shell.data):
  if n.startswith('R3_ChimeLink'):del shell.data[n]
  if n.startswith('R3_Observatory'):
   rec=shell.data[n]
   for j,(v,f,mat,vol,area,decor)in enumerate(rec):
    w=v.copy();w[:,:2]=(v[:,:2]-a[:2])*fact+domeXY
    w[:,2]-=2.77*np.clip((v[:,2]-53.3)/38.,0.,1.)
    rec[j]=(w,f,mat,vol*fact**2,area*fact**2,decor)
 # The shorter span now bears directly into the inner wall.
 crossing(shell,datum3.p['left'][:2],domeXY,3.05)
def clock8(grey):
 b=changes5(grey)
 # Slab and individual corner spurs. Retain the whole stair to 106.0. The first roof was high in both banks.
 for k in ('Hip','Lantern','Stile','Cap','Finial'):
  b.data.pop('R3_Watch_'+k,None)
 for n in ('R3_OpenBell_Drip',):
  for v,*_ in b.data[n]:v[:,2]+=DEF1[3]-H5[3]
 b.select('Watch');c=site5
 b.block('Copper','slate',c,106.54,106.87,7.61,7.61,0.,False,(.671,.671))
 b.block('Kerb','trim',c,106.87,106.97,5.17,5.17)
 b.cyl('Lantern','lead',c,106.97,107.14,.87,.82,8,pi/8)
 b.cyl('Lantern','warm',c,107.14,107.91,.59,N=8,phi=pi/8)
 for u in ringpoints(8,.58,pi/8):
  b.rod('Stile','metal',xyz(c+u,107.09),xyz(c+u,107.94),.049,.041,5)
 b.cyl('Cap','slate',c,107.91,108.58,.78,.12,8,pi/8)
 b.rod('Finial','metal',xyz(c,108.49),xyz(c,108.84),.072,.027,7,False)
 return b
def east8(k,v,grey,d):
 from steeple4 import relocate4
 if part(k) in ('STR_RoundGrandTower','STUDY_Skyline_RoundTower','STR_ClockBellTower','STUDY_Skyline_ClockAndLanterns','Rear_BelfryDressings','Rear_Bell','Rear_BelfryCrown','STR_EastGothicWing','STUDY_Skyline_EastRange','STR_EastSpireTower','STR_EastConicalTower','STUDY_Skyline_EastLanterns','STR_BellTowerTurret'):
  return relocate4(d)(k,v,grey,'arcade' if d[2]<-12 else 'west')[0] if np.any(d)else v
def build8(importance):
 # Protected A/B cameras are identical in both. Distant mountain geometry remains fixed.
 bold=importance=='arcade';d=DEF1 if bold else DEF0
 regular=edited4(importance)
 def motion(k,v,grey,m):
  if grey and k=='TER_RearCrossingBank':
   src=np.load(M/'J-candidate-raw.npz')['P3_RockHill']
   assert np.array_equal(src,v)
   w,sel,ren=motion('P3_RockHill',v,False,m)
   assert not sel and ren=='P3_RockHill'
   return w,sel,k
  ec=east8(k,v,grey,d)
  if ec is not None:
   sel=None
   if k=='STR_ClockBellTower':
    sel=np.ones(len(v),bool);sel[96:112]=False
   return ec,sel,k
  if bold or k.startswith(('West_S07','West_S09','West_S10','West_S11')) or k in ['TER_DistantValley','L2_Water','TER_MainCliffCampus']:
   w,sel,ren=shifted5(k,v,grey,m)
   # Keep the entire winter court elevation in the protected-east control.
   if not bold and k in ['TER_DistantValley','TER_MainCliffCampus']:
    base=regular(k,v,grey,m)[0];take=(v[:,1]>-21.)
    w[take]=base[take]
  else:w,sel,ren=regular(k,v,grey,m)
  if k in ['TER_MainCliffCampus','TER_L2e_Bedding']:w=swale5(w,k)
  if k in ('TER_DistantValley','TER_MainCliffCampus','TER_L2e_Bedding'):w=motion8(w,k)
  if k=='TER_DistantValley':
   w=w.copy()
   a,lat=stad.p3.local(w).T;z=w[:,2]
   wt=ease(-61.14,-65.12,a)*ease(-72.,-69.37,a)*ease(6.23,2.75,abs(lat))*ease(8.,14.,z)
   wt*=ease(-69.84,-67.04,a)*ease(4.96,2.46,abs(lat))
   target=stad.FF-1.822+np.clip(a+66.43,-5.,0.)*.032
   w[:,2]+=wt*(target-z)
  return w,sel,ren
 def forms(grey):
  a=[item for item in pieces4(importance,grey) if not(grey and item.tag=='P3'and'P3_RockHill'in item.data)]
  if bold:
   observatory8(a[0],grey);a[3]=clock8(grey)
  else:
   b=Store(grey);b.select('OpenBell')
   for z in [90.,99.50]:
    for j in range(4):
     phi=j*pi/2;u=plane(phi)[0]
     b.block('Drip','trim',bellpos(d)+u*4.84,z,z+.7,.72,10.4 if j%2 else 8.96,phi)
   a+=[b,poolhouse(grey)]
  return a+[harbour(grey)]
 return motion,forms
def model8(mode,grey=False):
 mover,forms=build8(mode)
 return combine(updated(context(grey),mode,grey,mover),*[a.model()for a in forms(grey)])
def bank8(g,b,d):
 # Nearer rocks from seeded strata can jut very far over the line where the launch meets the water.
 # Keep a physical navigation channel clear. The west bank follows a ragged fixed break.
 shore7(b,d,True)
 cuts=[]
 for n,solids in b.data.items():
  pts=np.stack([s[0] for s in solids]);x,y,z=pts.transpose(2,0,1)
  axis=np.interp(y,[-159,-134,-89,-60,-20,18,62,94,135,172,208],[-152,-154,-150,-146,-143,-138,-132,-127,-122,-118,-119])
  bad=np.any((x<axis)&(y<217.)&(y>-144.)&(z>-.02),axis=1)
  # Low-angle frame exposes a solitary projecting rock across the two closest roofs.
  bad|=np.any((x>-13)&(x<2)&(y>191)&(y<210)&(z>54.),axis=1)
  # Avoid the formerly visible ear on the autumn inlet.
  bad|=np.any((x<-93)&(y<-162)&(z>-.02),axis=1)
  # Do not allow scree to cross the new stair or re-introduce foreground rock above the garden wall.
  bad|=np.any((x<-68)&(y>288)&(y<325.),axis=1)
  q=pixel('below',TEST['below'],pts);bad|=np.any((q[:,:,0]>-2)&(q[:,:,0]<1685)&(q[:,:,1]<260.)&(y>-187.),axis=1)
  for i in np.flatnonzero(bad):cuts.append([n,i,*pts[i].mean(axis=0)])
  b.data[n]=[s for i,s in enumerate(solids)if not bad[i]]
 table(d/'inlet-cuts.csv','zone,part,x,y,z',cuts)
 # Strong stepped headland on the open end behind the quay.
 rng=np.random.default_rng(521990);soil=Field(g,bed)
 xy=rng.uniform([-131.,300.],[-96.,335.],(260,2));z=soil(xy)
 for c,Z in zip(xy,z):
  if Z<-.86 or Z>18.9:continue
  r=rng.uniform(.67,2.17);a,t=hb.rc(c);dx=c-hb.Q0
  if abs(a+36)<2.32+1.49*r and t<8.8:continue
  if -40<a<4 and abs(t-3.82)<2.27+1.57*r:continue
  if abs(dx@hb.cross)<2.26+1.52*r and dx@hb.unit8<hb.length+3.:continue
  if min(np.linalg.norm(c-v)for v in [hb.wharf,hb.at(-36.,3.82)])<3.8+1.6*r:continue
  bias=ease(-109.,-120.,c[0])*.71+.96
  h=r*rng.uniform(.98,1.79)*bias
  scar(b,np.r_[c,Z],plane(rng.uniform(-.18,1.1))[0],r,r*rng.uniform(.68,1.16),h,rng.uniform(-.22,.44)*r,rng,'crag' if r>1.46 else 'stonebed','NorthPoint',r*.881+.62)
 print('cuts8',len(cuts),flush=True)
def pilot8(mode):
 planted(mode)
 t=model8(mode);b,rows=clusters(t);face4(t,b)
 d=R/'pilots'/('q8-'+mode);d.mkdir(exist_ok=True)
 bank8(t,b,d);g=combine(t,b.model())
 np.savez(d/'pilot.npz',**g)
 return g
def inspect8(mode,g):
 wet(g);route8(g)
 for n,box in [('low',[1210,1993,2535,3003]),('high',[1460,1140,2890,2140]),('up',None),('wide',None),('winter',[2500,0,5770,2880]),('below',[820,0,1683,451]),('ivy',None),('37',None)]:
  m=TEST[n]
  diag(g,'q8'+mode,n,m,w=782,box=box)
 print('ready',mode,flush=True)
if __name__=='__main__':
 for mode in sys.argv[1:]:
  g=pilot8(mode)
  inspect8(mode,g)
