"""Test identifiable poses for the compact north group. A single metric similarity, never a view-specific transform.
A rigid similarity preserves the stereo pair and its independent low-angle controls except for the original oriel,
the two small cones, the tall shaft and the central drum, which are surveyed from other views. Measure these separately."""
from relief12 import *
from datum3 import p as Q
from solve3 import tips as tips0
from scipy.optimize import least_squares
from math import radians
from consensus3 import shaft
x0=np.array([-22.03,162.01,131.76])
G={k:v[:3]for k,v in Q.items()}
G['eastDome']=np.r_[domeXY+[.741,.23],96.95]
grand=np.array([40.93,35.60,148.])
drum=np.array([7.,26.,131.11])
G.update(grand=grand,drum=drum,bridge=np.array([24.,33.,114.]))
targets={'S01':[[2634,1414],[2700,1478]],'S02':tips0['S02'][2:],'grand':[[1131,343],[1161,319]],'drum':[[1423,455],[1458,445]],'bridge':[[1282,697],[1296,679]],'range':tips0['range'][2:]}
def rot(a):
 t=radians(a);return np.array([[cos(t),sin(t),0],[-sin(t),cos(t),0],[0,0,1.]])
def change(x):
 xyz=x[:3];r=rot(x[3]);s=x[4]
 def xyz1(p):return ((p-x0)@r)*s+xyz
 cams={n:np.r_[xyz1(TEST[n][:3]),TEST[n][3]-x[3],TEST[n][4:]]for n in ['wide','close','up']}
 M0={k:xyz1(v) if k not in targets else v for k,v in G.items()}
 return cams,M0
def summarize(cams,M0):
 errors={};data={}
 for j,n in enumerate(['low','high']):
  for k in ['S04','S05','S06']:errors[n+'-'+k]=pixel(n,cam0[n],M0[k])-tips0[k][j]
 errors['winter-S04']=pixel('winter',TEST['winter'],M0['S04'])-[4989,94]
 for k,o in targets.items():
  for j,n in enumerate(['wide','close','up'][:len(o)]):errors[n+'-'+k]=pixel(n,cams[n],M0[k])-o[j]
 return errors
P0=np.r_[x0,0.,1.]
def lens(x):
 ck,m=change(x)
 pts=np.array([m[k]for k in ['left','eastDome','dome','mid','small','S04']])
 winter=pixel('winter',TEST['winter'],pts)
 centroid=pts[:3].mean(0)
 return dict(vars=x,cameras=ck,models=m,errors=summarize(ck,m),winter=winter,centroid=centroid,foreground=pts)
def trial(mode,wt,sigma=1.,allow=True,verbose=True):
 std=np.array([8.,15.,5.,11.,.16]);base=P0
 def fn(a,summary=False):
  x=base+a*std
  d=lens(x);q=d['foreground'];e=d['errors'];xy=d['winter'];c=d['cameras']
  s={'S01':54.,'S02':37.,'S04':39.,'S05':55.,'S06':55.,'grand':39.,'bridge':59.,'drum':58.,'range':63.}
  if not allow:s['range']=17.
  fits={k:v/(s[k.split('-')[1]] if k!='winter-S04'else 98.)for k,v in e.items()}
  terms=list(fits.values())+[a*.67]
  # A material gap to the stair beside the north entrance. The hill is lower than the bottom two windows.
  terms+=[np.maximum(0.,q[:4,1]-np.array([191.,191.,189.,177.]))/5.2]
  terms+=[np.maximum(0.,[40.1-c['up'][2],.68-x[-1],x[-1]-1.26])*[.62,50.,50.]]
  if mode=='escape':loss=np.maximum(0.,np.array([6530.,6760.,6630.])-xy[:3,0])/154.
  if mode=='land':loss=np.maximum(0.,q[:3,1]-147.)/5.
  if mode=='prime':loss=np.zeros(2)
  if mode=='behind':loss=np.maximum(0.,q[:3,:2]@[.714,.70]-95.)/5.
  if mode=='north':loss=np.maximum(0.,xy[:3,0]-4076.)/137.
  if mode=='rise':loss=np.minimum(0.,xy[:3,1]-np.array([1100.,1390.,1600.]))/114.
  if mode=='cluster':loss=np.linalg.norm(q[:3,:2]-q[-1,:2],axis=1)/3.
  terms+=[wt*loss]
  if summary:
   d['rmse']=np.mean(np.array(list(fits.values()))**2)**.5
   d['score']=np.linalg.norm(np.concatenate([np.array(t).ravel()for t in terms]))
   if verbose:print(mode,wt,'score',round(d['score'],2),'norm',round(d['rmse'],2),'xy',x.round(2),'L/D',q[:2].round(1).tolist(),'winter',xy[:3].round().astype(int).tolist(),'up',c['up'][:3].round(1),flush=True)
   return d
  return np.concatenate([np.array(t).ravel()for t in terms])
 result=least_squares(fn,np.zeros(5),loss='soft_l1',f_scale=2.,max_nfev=240)
 return fn(result.x,True)
if __name__=='__main__':
 all={}
 for mode in ['prime','land','behind','escape','north','rise','cluster']:
  for j in ([1.] if mode=='prime'else [1.,3.,8.]):
   all[mode+'_'+str(j)]=trial(mode,j)
 dump(study12/'sweep-north.json',all)
