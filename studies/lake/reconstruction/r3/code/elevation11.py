"""Projective scale set from the protected baseline. Keep door and reserve unchanged in metres."""
from belfry11 import *
from read8 import surf
import belfry11,east11
seat=TEST['below'][:3]
def radial(y):
 s=(y-seat[1])/(16.-seat[1])
 return seat+(np.array([65.,16.,103.])-seat)*s,s
def defaults(y=-1.16,kind='shaft',apex=118.72):
 p,s=radial(y)
 w=np.array({'shaft':[35.67,-3.617,94.043],'wing':[49.,6.546,100.25],'far':[71.7,29.86,110.79]}[kind])
 return np.r_[-10.89,p[:2]-original,p[2]-103.,apex-p[2]-29.29,np.zeros(5),w],4.9*s-.081
savebell=belfry11.belltower
cast=belfry11.bellcase
def bellpair(case):
 if case==4:return [.368,3.902,.586,105.156]
 if case==5:return [1.157,-3.928,.619,103.72]
 if case==7:return [.25,-3.91,.618,104.1]
 if case==8:return [.94,-3.91,.618,104.04]
 if case==6:return [.615,-3.911,.614,104.108]
 return cast(case)
belfry11.bellcase=bellpair
def carry(k,v,sel,d,width,grey,case):
 result=savebell(k,v,sel,d,width,grey,case)
 if not result:return
 w,sel,k=result
 n=part(k);c=station(d);z=v[:,2].astype(float)
 if n=='Rear_Bell':return result
 # Keep a constant storey ratio against the tall shaft through to the upper cornice.
 p,s=radial(c[1]);ratio=width/4.9
 center=v[:,:2]-original
 if k=='STR_ClockBellTower':
  limits=553 if grey else 272
  mask=np.arange(len(v))<limits
  j=np.abs(center)*ratio
  yx=np.sign(center)*np.maximum(j,np.minimum(abs(center),2.798))
  yx[:8]=center[:8]
  yx[8:40]*=-1
  w[mask,:2]=yx[mask]+c
  w[120:264,:2]=center[120:264]*ratio+c
 else:
  w[:,:2]=center*ratio+c
  mask=np.ones(len(v),bool)
 # Same projection over the exposed lawn face. Stone and glazing keep their shared datum.
 post=seat[2]+s*(118.6-seat[2]);eave=seat[2]+s*(119.72-seat[2])
 stages=np.array([64.,68.25,90.,99.5,103.,106.6,107.3,117.,118.6,119.72,132.29,150.])
 levels=seat[2]+s*(stages-seat[2])
 levels[:2]=stages[:2];levels[0]=64.;levels[-2]=132.29+d[3]+d[4]
 span=(z>=64.)&mask
 if n=='Rear_BelfryDressings':
  span&=~((z>=113.05)&(z<116.0))
  i=(z>=113.05)&(z<116.)
  w[i,2]=bellpair(case)[3]-.031+(z[i]-115.66)*.86
 if grey and k=='STR_ClockBellTower':levels[-3]=eave
 w[span,2]=np.interp(z[span],stages,levels)
 if grey and k=='STR_ClockBellTower':
  assert np.allclose(z[552],131.15)
  w[552,2]=levels[-2]
 if n=='STUDY_Skyline_ClockAndLanterns':
  # First drip moves with the two side dressings, even when the foot keeps a full-width room.
  pass
 return w,sel,k
def integrate_link(b,c,d,width):
 # Use the same alignment as in the independent earlier study. Keep only three ring bands.
 a,e=deck(d,width);b.select('ClockCourt')
 belfry4.coverbridge(b,65.,(11.10+e[1])/2,6.83,11.10-e[1],64.)
 for k in b.data:
  if k.startswith('R3_ClockCourt_'):
   for v,*_ in b.data[k]:v[:,0]+=(11.10-v[:,1])/(11.10-e[1])*(c[0]-65.)
 _,s=radial(c[1])
 for z0 in (90.,99.5,106.6):
  zz=seat[2]+(z0-seat[2])*s
  collar11(b,c,zz,zz+.7*s,width*(5.2/4.9),2.855 if z0>106. else width-.492)
belfry11.belltower=carry
east11.link=integrate_link
def sky11(t,log=True):
 x,b=counts(detail('J'),'below',1683)
 a,j=counts(t,'below',1683)
 oc=(b==-1)&(j!=-1)
 # Aerial and lawn regressions are checked independently from changes in removed sky.
 shade=(b!=-1)&(j==-1)
 sr=Counter(a[j[:190][oc[:190]]].tolist())
 if log:print('lawn',oc[:190].sum(),shade[:190].sum(),list(sr.most_common(6)))
 return dict(lost=oc[:190].sum(),gained=shade[:190].sum(),change=sr)
def pilot(k,y,case,kind='shaft',mode='normal',nom=None):
 d,width=defaults(y,kind) if nom is None else nom
 t=replace11(dict(np.load(M/'H3-raw.npz')),*plan11(d,case=case,kind=kind,width=width))
 print(k,'d',d.round(3),'width',width,flush=True)
 verify(t,d,width)
 a=sky11(t)
 if mode=='normal':
  save=R/'pilots';screen11(t,k,el)
  np.savez(M/(k+'-raw.npz'),**t)
 dump(study/(k+'-parameters.json'),dict(east=d,width=width,case=case,sky=a))
 return t
if __name__=='__main__':
 for args in [('H4',-1.16,4),('H5',-2.66,5),('H6',-.21,6),('H7',-.61,4,'far')]:
  pilot(*args)
