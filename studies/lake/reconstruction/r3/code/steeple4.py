"""Physical interventions at the shaft, clock landing and east wing."""
from court4 import *
H3=np.array([-10.62,-2.60,-19.80,-12.42,-2.66,1.76,11.01,-2.51,0.,0.])
def cupp(b):
 # North cheek visible on ivy reference. 7.68 m overall diameter; select the radius from the rim.
 b.select('NorthSpiral')
 loc=np.array([41.55,43.99])
 phi=pi/2;a=phi-pi/16
 # Underlying rock and shoulder have variable elevations in the two models.
 foot(b,loc,3.19,53.4,75.7,16,a,.32)
 rows=[]
 for j,z in enumerate([75.7,83.2,90.7,98.2]):
  rows.append((z,z+7.5,.63,z+1.88,z+4.30,.61,.64,1,dict(ns=6,deco=1,glass='mixed',use=lambda k:k%2==0)))
 towerwall(b,loc,3.17,2.17,16,phi,75.7,106.14,rows,back=lambda a,z:sin(a)<-.27)
 for z in [83.2,90.7,98.2,105.7]:
  b.band('Course','trim',loc,z-.13,z+.16,3.115,3.257,16,a,True)
 brackets(b,loc,3.13,106.69,.56,28,pi/16,.84,.36)
 b.axial('Hood','trim',loc,[(106.14,3.19),(106.58,3.67),(106.76,3.67),(106.84,3.77),(107.16,3.77),(107.24,3.65)],32)
 b.cyl('Belt','wall',loc,107.24,109.23,3.63,N=32)
 b.cyl('Belt','trim',loc,109.23,109.5,3.75,N=32)
 parapet(b,loc,3.55,109.5,109.94,0.,18,.42)
 dome(b,loc,109.42,115.02,2.955,24,0,spike=.63)
def spires(b):
 # A crown of narrow stone spires aligned with the eight buttresses of the tall shaft.
 b.select('HighCrown')
 for i,u in enumerate(ringpoints(8,7.96,math.atan2(5.02986,6.34905))):
  c=np.array([40.93,35.6])+u
  tip=151.47 if i%2 else 152.31
  b.axial('Plinth','trim',c,[(144.60,.98),(145.0,1.01),(145.44,.714),(148.11,.714),(148.23,.83),(148.44,.83)],8,pi/8)
  b.axial('Tip','slate',c,[(148.44,.875),(149.,.636),(tip-.46,.115)],8,pi/8)
  b.rod('Metal','lead',xyz(c,tip-.59),xyz(c,tip+.05),.114,.031,n=6,decor=False)
  for j in range(4):
   ax,t=plane(j*pi/2+.24)
   b.block('Lancet','recess',c+ax*.721,146.38,147.79,.09,.16,j*pi/2+.24,True)
   b.block('Cross','trim',c+ax*.728,147.8,148.,.11,.25,j*pi/2+.24,True)
def relocate4(d):
 change=final4(d)
 def f(k,v,grey,mode):
  w,mask,name=change(k,v,grey,mode)
  n=part(k)
  if mode=='arcade':
   if n in ('STR_BellTowerTurret','STUDY_Skyline_EastLanterns'):
    w=w.copy()
    use=v[:,0]<65
    w[use,:2]+=d[1:3]
    # Move every dressing and slate with the actual turret, retaining the conical pitch.
    w[use,2]-=13.20*np.clip((v[use,2]-64.)/24.,0,1)
    if k=='STR_BellTowerTurret':w[v[:,2]<=58.1,2]=36.3
   if n.startswith('STR_East') and n in ['STR_EastSpireTower','STR_EastConicalTower']:
    pass
  return w,mask,name
 return f
def eastern(d,grey):
 b=extra4(d,grey)
 cupp(b);spires(b)
 return b
def make4(mode,grey=False):
 d=H3 if mode=='arcade' else H2
 return combine(updated(context(grey),mode,grey,relocate4(d)),*[b.model()for b in [add_model(mode,grey),field(grey),hothouse(grey),eastern(d,grey)]])
def pilot4():
 for mode,d in [('arcade',H3),('west',H2)]:
  g=make4(mode)
  q=fit4(fix=d);dump(A/('steeple-'+mode+'.json'),q)
  soil=Field(g,bed)
  print(mode,'soil',soil([[41.,45.],[65.,16.],bellpos(d),[101.,-13.]]))
  if mode=='arcade':
   for n,box in [('ivy',None),('low',[4140,0,7420,1520]),('high',[4290,0,6480,1080]),('winter',[0,0,2900,1470]),('autumn',[94,206,1077,788]),('below',None)]:
    diag(g,'steeple',n,q['cameras'][n],w=1000,box=box)
if __name__=='__main__':pilot4()
