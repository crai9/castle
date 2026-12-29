"""Fit candidate shore cross sections against the first visible water pixel in two calibrated poses.
Hold secondary views and actual 3D mesh checks back for the full-assembly evaluation."""
from uplands13 import *
import time
class Band:
 def __init__(self):
  t=select(detail('Court12B'),lambda k:k in northern)
  self.c=rigs13()
  v=t['v'];x,y,z=v.T
  inside=(x<36.)&(x>-828.)&(y<2050.)&(y>127.)&(z>-48.)
  use=inside[t['f']].any(1)
  g={**t,'ids':t['ids'][use],'f':t['f'][use]}
  self.t=t=select(g,lambda k:True)
  self.ix={k:indices(t,k)for k in northern}
  assert len(self.ix['TER_L2e_Bedding'])%57==0
  self.ob=selections('high')[0][0][:14]
  self.iswet=np.r_[t['names']=='L2_Water',False]
  print('crop',len(t['f']),len(v),len(t['v']),flush=True)
 def update(self,p):
  t=self.t
  q={**t,'v':t['v'].copy()}
  for k,ix in self.ix.items():
   q['v'][ix]=uplift(t['v'][ix],k,p)
  return q
 def measure(self,q,k,w=670):
  p=self.c[k]['high']
  box=np.array([0,1630,1340,2180])
  f,d=crop3('high',p,box,w,q)
  wet=self.iswet[f];h=wet.shape[0];v=np.argmax(wet,axis=0);v[~wet.any(0)]=h-1
  first=box[1]+(v+.5)*(box[3]-box[1])/h
  obs=self.ob;sel=np.clip((obs[:,0]*w/1340).astype(int),3,w-4)
  return median_filter(first,size=7)[sel]-obs[:,1]
 def evaluate(self,src,params):
  p=plot13(src,params,preview=True)
  q=self.update(p)
  diff=np.array([self.measure(q,k)for k in ['P','D1','T']])
  # Keep a shallow dose of robust regularisation for the foreshortened points.
  cost=np.mean(np.hypot(diff,3.)*np.array([[1.16],[1.05],[.69]]))
  cost+=.072*np.mean(abs(params))+.013*np.max(abs(params))
  return cost,diff
K13=np.array([243.,296.,351.,413.,526.,581.,633.,747.,891.,963.,1031.,1107.])
V13=np.array([409.,534.,618.,728.,873.,1067.,1249.,1428.,1556.,1688.])
def plot13(src,params,preview=False):
 p=deepcopy(src)
 ss=np.array(p['bend']['samples']);y=ss[:,0]
 f=lambda u,a:np.interp(y,np.r_[u[0]-38.,u,u[-1]+92.],np.r_[0.,a,0.])
 ss[:,3]+=gaussian_filter1d(f(K13,params[:len(K13)]),3.6)
 ss[:,4]+=gaussian_filter1d(f(V13,params[len(K13):]),4.1)
 p['bend']['samples']=ss.tolist()
 if preview:p['ranges']=[];p['ledges']=[]
 return p
def iterate13():
 b=Band();s=time.monotonic()
 best=None
 for j in [0,1,2,4,5,6,7]:
  a=refine13(j);xs=np.zeros(len(K13)+len(V13));v,delta=b.evaluate(a,xs)
  print(j,round(v,2),string(delta[0]),round(time.monotonic()-s,1),flush=True)
  if best is None or v<best[0]:best=(v,j,delta)
 score,j,d=best
 rng=np.random.default_rng(201314)
 a=refine13(j)
 N=len(xs);rec=[];r=np.r_[np.array([7,9,9,12,10,7,13,12,18,19,24,28]),np.array([10,12,18,22,18,17,16,22,14,14])]
 for n in range(360):
  dx=np.zeros(N)
  if n%12<8:
   i=(n//12*4+n%12//2)%N
   dx[i]=(1 if n%2 else -1)
  else:
   ix=(np.arange(N)>=len(K13))if rng.random()<.46 else(np.arange(N)<len(K13))
   ix&=rng.random(N)<rng.uniform(.25,.98)
   dx[ix]=rng.normal(0,.93,ix.sum())
  v0=np.clip(xs+dx*r*(1.-n/462.)*rng.uniform(.56,1.26),-2.15*r,2.15*r)
  value,dt=b.evaluate(a,v0)
  if value<score:
   xs=v0;score=value;d=dt
   print(n,j,round(value,3),string(d[0]),string(d[1]),round(time.monotonic()-s,1),flush=True)
   rec.append(dict(iteration=n,delta=d,cost=value,params=xs))
   dump(A13/'firth.json',dict(base=j,trials=rec))
def winner13(k=-1):
 d=read(A13/'firth.json')
 return plot13(refine13(d['base']),d['trials'][k]['params'])
if __name__=='__main__':iterate13()
