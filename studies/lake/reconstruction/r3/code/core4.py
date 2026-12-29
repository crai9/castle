"""Fit the old and new skyline evidence as architectural groups with explicit thresholds at every joint."""
from survey4 import *
from solve3 import span
from scipy.optimize import least_squares
sloperec=read(M/'slopes4.json')
xlabels=['drum peak','clock dx','clock dy','clock dz','clock crown','east dx','east dy','east dz','hall pinnacles','keep pinnacles']
Xzero=np.zeros(len(xlabels))
# Lower and higher camera, then apex motions. Z changes are limited to unoccupied roof tiers in the conservative variant.
def take(n):
 agg=[]
 for k,xyz,target in measures(n):
  if k in ['Shaft axis','Rear needle proxy','Bell turret','Clock lip','Keep corner','Needle','Rear peak','Rear lantern','Middle tip','Rear cone']:continue
  if n in ('low','high'):sd=[56,71]if k.startswith(('Hall','Keep','Lantern'))else [73,89]
  elif n=='ivy':sd=[71,79] if k in ('Belfry tip','Clock north')else [34,55]
  elif n=='autumn':sd=[13,16]
  elif n in ('wide','close'):sd=[51,49]
  elif n=='winter':sd=[52,67]
  elif n=='above':sd=[68,61]
  elif n=='below':sd=[11,15]
  else:continue
  role='control'
  if k in ('Round pinnacle','Drum tip'):role='round'
  elif k in ('Bell tip','Belfry tip'):role='clock'
  elif k in ('North dial','Clock north','Clock south','Dial'):role='dial'
  elif k in ('East spire','East cone','East gable'):role='east'
  elif k.startswith(('Hall','Lantern')):role='hall'
  elif k.startswith('Keep '):role='keep'
  agg.append((k,role,xyz,target,np.array(sd)))
 if n in ('low','high'):
  ni=int(n=='high')
  for k in ['S01','S02','S04','S05','S06']:agg.append((k,'west',p[k][:3],tips[k][ni],np.array([17,23.] if k in ('S01','S02','S04') else [34.,46.])))
  for i,k in enumerate(caps[n]):agg.append(('Field %d'%i,'west',hip(B,i),k,np.array([51.,38.] if i==0 else [72.,57.])))
 return agg
cases=['low','high','autumn','ivy','below','above','winter','wide','close']
groups=['round','clock','dial','east','hall','keep','control','west']
obs={n:take(n)for n in cases}
def effect(d):return np.array([[0,0,d[0]],[*d[1:3],d[3]+d[4]],d[1:4],d[5:8],[0,0,d[8]],[0,0,d[9]],[0,0,0],[0,0,0]])
def format_obs(a):
 return np.vstack([t[2]for t in a]),np.vstack([t[3]for t in a]),np.vstack([t[4]for t in a]),np.array([groups.index(t[1])for t in a])
fact={n:format_obs(a)for n,a in obs.items()}
ring=np.array(L['drum_trim_ring'])
def coreloss(n,u,d,wide=False,verbose=False,omit=None):
 xyz,xy,sd,idx=fact[n];actual=xyz+effect(d)[idx]
 proj=pixel(n,u,actual)
 e=proj-xy
 flags=np.array([t[0] not in (omit or [])for t in obs[n]])
 res=(e[flags]/sd[flags]).ravel().tolist()
 if verbose:return dict(zip([t[0]for t in obs[n]],e))
 if n in ['low','high']:
  orig=L['source_uv'][old[n]]
  q=ring.copy();q[:,2]+=d[0]*.21
  px=pixel(n,u,q)
  for j,k in enumerate(['Drum L','Drum R']):
   dx=px[px[:,0].argmin()if j==0 else px[:,0].argmax()]-orig[k]
   res.extend(dx/[49.,103.])
  xyz=np.array([40.93,35.60,115.]);sub=pixel(n,u,np.array([xyz,xyz+[0,0,22]]))
  xmm=sub[0,0]+np.diff(sub,axis=0)[0,0]*(450-sub[0,1])/np.diff(sub,axis=0)[0,1]
  res.append((xmm-orig['Shaft axis'][0])/40.)
  res.append((span(n,u,xyz,16.8)-[346,228][int(n=='high')])/24)
  for x,y,s,dev,count in sloperec[n]:
   res.append((opaxis(n,u,[x,y])-s)/max(.018,dev*.79))
  # The observed waterline must stay level at the foot of the campus.
  if n=='low':
   ray=rays(n,cam[n],[[1900.,2895.],[5400.,2898.]],False)
   far=cam[n][:3]+ray*((-.18-cam[n][2])/ray[:,2])[:,None]
   yy=pixel(n,u,far)[:,1];res.extend((yy-[2895.,2898.])/[41.,48.])
  else:
   anchor=pixel(n,u,[[-122,245,-.18],[-115,65,-.18],[-76,-90,-.18]])
   delta=anchor-pixel(n,cam[n],[[-122,245,-.18],[-115,65,-.18],[-76,-90,-.18]])
   res.extend(delta[:,1]/94.)
  prior=np.r_[cam[n],0,0]
  std=np.array([34,41,.9 if n=='low' else 13,5,4,1.25,5.3,419.,300.])
  if wide:std*=np.array([1.9,2.,1,2,2.1,2.6,1.5,2.4,2.5])
  res.extend((u-prior)/std)
 return res
limits={
 'fixed':(Xzero,Xzero),
 'crown':([-10,0,0,0,-4.05,-3.75,0,-5,0,-2],[0,0,0,0,.15,3.75,9.,2,2.35,1]),
 'build':([-11,0,0,-8.,-5,-5.3,0,-8.,0,-3.5],[0,0,0,0,0,4.,13.,0,2.7,0]),
 'free':([-15,-20,-26,-22,-6,-16,-8,-22,-5,-7],[2,20,11,9,6,18,29,15,14,6])
}
def fit4(mode='crown',loose=False,weight=1,omit=None,report=False,fix=None,lock=False):
 a,b=map(np.array,limits[mode]);take=np.flatnonzero(b>a)
 if fix is not None:take=[]
 seed=np.zeros(18);bounds=np.array([[-75,-87,-.9,-14,-15,-6,-12,-1140,-795],[75,87,3,14,15,6,15,1140,795]]*2).reshape(2,2,9).transpose(1,0,2).reshape(2,-1)
 bounds[0,11]=-16.;bounds[1,11]=22.
 if lock:bounds=np.stack([-np.full(18,.000001),np.full(18,.000001)])
 c0={n:np.r_[cam[n],0.,0.]for n in ['low','high']}
 def fun(x,inspect=False):
  d=Xzero.copy() if fix is None else np.array(fix,dtype=float)
  d[take]=x[18:]
  cs=dict(cam,low=c0['low']+x[:9],high=c0['high']+x[9:18])
  out=[]
  for n in cases:
   z=coreloss(n,cs[n],d,loose,omit=omit if n in ['low','high'] else [])
   out.extend(np.asarray(z)*(1. if n in ['low','high']else weight*(.55 if n in ['winter','above']else 1.)))
  out.extend(d/np.array([6.,9.,13.,10.,4.,5.,9.,5.,2.,2.6]))
  if inspect:return dict(mode=mode,delta=d,cameras=cs,score=np.linalg.norm(out),residuals={n:coreloss(n,cs[n],d,verbose=True)for n in cases})
  return np.array(out)
 x0=np.r_[seed,np.clip(Xzero,a+.003,b-.003)[take]]
 res=least_squares(fun,x0,bounds=(np.r_[bounds[0],a[take]],np.r_[bounds[1],b[take]]),max_nfev=55,ftol=1e-7,loss='soft_l1',f_scale=2.18)
 return fun(res.x,True)
def show4(q,degree=0):
 print(q['mode'],q['delta'].round(1),round(q['score'],1))
 for n in ['low','high','ivy','autumn','below','winter','wide']:
  data=q['residuals'][n]
  rr=np.linalg.norm(np.array(list(data.values())),axis=1)
  if n in ['low','high']:
   print(n,q['cameras'][n].round(1),np.rint(rr).astype(int))
  elif degree:print(n,np.rint(rr).astype(int))
if __name__=='__main__':
 out={}
 for mode in ['fixed','crown','build','free']:
  for loose in [False,True]:
   q=fit4(mode,loose);show4(q,degree=0);out[mode+('_loose' if loose else '')]=q
 dump(A/'core4.json',out)
