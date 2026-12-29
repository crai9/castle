"""Third trial. Fit the square watch room identified in both lake frames. Carry the full stair void inside."""
from packet4 import *
import datum3 as datum
import belfry4
from mason3 import *
from court3 import covered,belt
site5=np.array([51.09,6.45])
# Slightly narrow the distance to the true three-plate bell. Keep the north door on the original bridge datum.
H5=np.r_[H3]
def tower5(b):
 x,y=site5
 b.select('Watch')
 c=site5
 b.block('Foot','dark',c,47.,62.89,8.12,8.13)
 b.block('Plinth','wall',c,62.89,63.7,7.85,7.82)
 b.block('Base','stone',c,63.7,64.,7.66,7.66)
 # Clear stair inner chamber 5.84 m square, two real doors opening at right angles.
 u=2.92;r=3.76
 for j in range(4):
  a=j*pi*.5;q,t=plane(a);wid=(u if j%2 else r)
  if j==0:
   for s in [-1,1]:
    center=c+q*(r+u)*.5+t*s*(wid+1.37)*.5
    b.block('Shaft','wall',center,64.,68.41,r-u,wid-1.37,a)
   b.block('Shaft','wall',c+q*(r+u)*.5,68.41,70.11,r-u,2*wid,a)
  else:
   portal(b,'Shaft',c,a,u,r,wid,wid,64.,70.11,65.67,68.42,.92,1.19,glass='glass',deco=2)
  for i in range(4):
   z=70.11+i*6.57
   portal(b,'Shaft',c,a,u,r,wid,wid,z,z+6.57,z+1.39,z+4.34,1.18,1.77,glass='glass',windows=2,deco=2)
   b.block('Course','trim',c+q*(r+.039),z,z+.171,.261,2*r+.17,a,True)
  for k in range(7):
   o=c+q*(r+.21)+t*(k-3)*1.071
   b.block('Quoin','trim',o,95.44,96.31,.71,.35,a,True,(1.57,1.32))
  for z,h,deep,w in [(96.39,96.69,4.29,8.62),(96.69,96.91,4.69,9.18)]:
   b.block('Brackets','trim',c+q*(u+deep)*.5,z,h,deep-u,w if j%2 else 5.84,a)
  for side in [-1,1]:
   b.block('Coin','trim',c+q*3.72+t*(3.366*side),64.,95.94,.54,.584,a,True)
  for jx in [-1,0,1]:
   d=c+t*(2.9266666667*jx)
   portal(b,'Watchroom',d,a,3.49,4.39,1.4633333334,1.4633333334,96.91,105.57,99.08,102.82,1.09,1.75,glass='warm',windows=2,deco=2)
   b.block('Groove','trim',d+q*4.445,97.13,97.47,.25,2.92,a,True)
  for z,z1,depth in [(105.57,105.97,4.51),(105.97,106.36,4.71)]:
   b.block('Belt','trim',c+q*(3.49+depth)*.5,z,z1,depth-3.49,2*depth if j%2 else 6.98,a)
  b.block('Curb','wall',c+q*4.24,106.36,106.82,.327,8.51,a)
  corner=c+(q+t)*4.081
  b.block('Pier','trim',corner,104.93,107.32,.631,.631,a,True)
  b.rod('Spur','lead',xyz(corner,107.23),xyz(corner,108.18),.19,.046,n=7)
 b.block('Ceiling','trim',c,106.36,106.54,8.88,8.88)
 b.block('Hip','slate',c,106.54,108.40,8.055,8.055,0,False,(.288,.288))
 b.cyl('Lantern','lead',c,108.38,108.59,1.05,1.,8,pi/8)
 b.cyl('Lantern','warm',c,108.59,110.09,.803,N=8,phi=pi/8)
 for u0 in ringpoints(8,.80,pi/8):
  b.rod('Stile','metal',xyz(c+u0,108.55),xyz(c+u0,110.2),.081,.09,5)
 b.cyl('Cap','slate',c,110.09,111.79,.99,.101,8,pi/8)
 b.rod('Finial','metal',xyz(c,111.74),xyz(c,112.33),.087,.027,7,False)
 # Connect east opening to the bell causeway with a real portal. Full-width central walking deck.
 b.select('Transverse')
 xe=63.70-6.77*.5;xx=x+3.76
 delta=xe-xx;ctr=np.array([(xe+xx)/2,y])
 b.block('Pier','dark',ctr,50.88,63.46,delta,4.31)
 b.block('Floor','stone',ctr,63.46,64.,delta,4.18)
 # Parapets guard the terrace on both sides, returning to the bridge kerbs.
 for s in [-1,1]:
  c=ctr+np.array([.216,s*1.868])
  b.block('Apron','wall',c,64.,64.74,delta+.432,.32)
  b.block('Coping','trim',c,64.74,64.91,delta+.573,.476)
 return b
def changes5(grey):
 # Retain only the entrance lobby at the 64 m socket, all four original 2 m walls and the lower landing.
 b=eastern(H5,grey)
 # Replace both solid false floors through the bell shaft with wall-only cornices.
 b.select('OpenBell')
 for z0 in [90.,99.50]:
  z=z0+H5[3]
  for ii in range(4):
   a=ii*pi/2;n=plane(a)[0]
   b.block('Drip','trim',bellpos(H5)+n*4.84,z,z+.7,.72,10.4 if ii%2 else 8.96,a)
 for k in list(b.data):
  if k.startswith('R3_StairHouse_') and k not in ('R3_StairHouse_Shaft','R3_StairHouse_Base'):del b.data[k]
  if k in ('R3_ClockCourt_Kerb','R3_ClockCourt_Parapet','R3_ClockCourt_Piers'):
   b.data[k]=[r for r in b.data[k] if r[0][:,0].mean()>63.69]
 c=np.array([65.,16.]);b.select('StairHouse')
 # Replace upper shaft by a lower connecting lodge. Existing lower four wall solids stop at the eave.
 for v,f,m,vol,area,d in b.data['R3_StairHouse_Shaft']:
  assert v[:,2].max()<=79.0001
 b.block('Cornice','trim',c,79.,79.46,10.25,10.27)
 b.block('Roof','slate',c,79.46,80.84,10.0,10.0,0,False,(.66,.66))
 b.block('Walk','lead',c,80.84,81.05,6.77,6.77)
 for i in range(4):
  a=i*pi/2;u,t=plane(a)
  # Carved dressings, shadow reveals and tracery on the upper landing.
  for j in [-1,0,1]:
   pt=c+t*2.592*j
   portal(b,'UpperBlind',pt,a,4.865,5.021,1.293,1.293,70.6,77.86,71.58,75.4,1.42,1.72,glass='glass',deco=1,windows=2)
  b.block('Sill','trim',c+u*4.985,70.44,70.69,.39,10.14,a,True)
  b.block('LowWall','trim',c+u*3.192,81.05,81.64,.374,6.57,a)
 b.select('ClockCourt')
 for lo,hi in [(1.10,site5[1]-2.04),(site5[1]+2.04,11.10)]:
  ctr=[63.7-(6.59*.5-.17),(lo+hi)*.5]
  b.block('Kerb','wall',ctr,64.,64.79,.34,hi-lo)
  b.block('Parapet','trim',ctr,64.79,65.02,.47,hi-lo)
  b.block('Piers','wall',[ctr[0]-.14,ctr[1]],46.,63.4,.73,.60,0,False,(.71,.8))
 return tower5(b)
def forms5(grey=False):
 # Bundle-independent generators for the unchanged massing controls.
 a=pieces4('arcade',grey)
 a[3]=changes5(grey)
 return a
def shifted5(k,v,grey,mode):
 w,mask,name=baseMotion(k,v,grey,'arcade')
 if w is None:return w,mask,name
 n=part(k)
 if k=='STR_ClockBellTower':
  assert len(v)>=120 and np.all((v[96:112,2]>89.)&(v[96:112,2]<101.))
  mask=np.ones(len(v),bool);mask[96:112]=False
 if k=='TER_MainCliffCampus':
  # Keep coarse terrain faces beneath both new walks and clear of the belfry floor.
  x,y,z=w.T
  weight=ease(37.,46.,x)*ease(78.,70.,x)*ease(-19.,-10.,y)*ease(15.,8.12,y)
  w=w.copy();w[:,2]-=weight*np.maximum(0.,z-63.28)
 if n in ('P3_HighCone','P3_HighConeCap','STR_RearHighCone'):
  # Clear the long gallery's roofline in the two night frames. Keep the old arcade tie below.
  w=w.copy();w[:,2]-=19.57*np.clip((w[:,2]-71.)/26.,0,1)
 if n in ('P4_MiddleSpire','P4_MiddleSpireCap','STR_RearMiddleSpire'):
  # The short shadow turret in the ivy shot is tucked into the return, beyond the east range.
  w=w.copy();w[:,:2]+=[4.70,-.74];w[:,2]-=7.12*np.clip((w[:,2]-65.)/24.,0,1)
 if k.startswith('West_S07_'):
  w=w.copy();w[:,:2]+=[-.71,-5.73];w[:,2]-=1.98
  if k=='West_S07_Foot':w[w[:,2]<17.,2]=7.18
 if k.startswith(('West_S09','West_S10','West_S11')):
  w=w.copy();a=np.clip((w[:,0]+94.)/14.,0,1)
  w[:,0]-=1.96*(1-a)
  w[:,1]-=10.67-3.79*a
  w[:,2]-=np.clip((w[:,2]-6.)/10.,0.,1.)*(1.51-1.11*a)
  w[w[:,2]<5.1,2]=2.61
  if k=='West_S11_Return':w[w[:,2]<10.1,2]=2.61
 return w,mask,name
baseMotion=edited4('arcade')
def g5(grey=False):
 return combine(updated(context(grey),'arcade',grey,shifted5),*[q.model()for q in forms5(grey)])
if __name__=='__main__':
 g=g5()
 topmap(g,'lantern5-plan',[33,77,-15,28],18)
 loads4(g,'lantern5')
 for n,box in [('ivy',[0,0,1577,917]),('autumn',[340,200,1080,796]),('wide',[995,318,1699,1201]),('low',[5300,0,7070,1250]),('high',[4690,0,6630,1210]),('winter',[685,0,2550,1425]),('below',[880,0,1600,444])]:
  diag(g,'lantern5',n,TEST[n],w=751,box=box)
