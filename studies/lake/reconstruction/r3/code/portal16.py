"""Independent geometric test of the lower southwest double gateway. q0 is at arch centre on exposed face."""
from camera15 import *
import model15
from scipy.optimize import least_squares
A16=A/'sixteen';A16.mkdir(exist_ok=True)
def repeated16():
 d={}
 with open(E13/'architecture4/secondary_picks.csv')as f:
  for r in csv.DictReader(f):
   if r['id']!='Q08':continue
   d.setdefault(r['code'],{})[r['view']]=np.array([float(r['x']),float(r['y'])])
 return d
obs16=repeated16()
seed16=np.array([-55.,-32.,-40.,41.,5.12,3.51,3.36,1.62,2.94,7.7])
def group16(X):
 x,y,alpha,z,d,h,l,s,m,w=X
 u,t=plane(alpha*np.pi/180.)
 p=np.array([x,y]);q=p-d*u
 return u,t,p,q
def marks16(X):
 x,y,alpha,z,d,h,l,s,m,w=X;u,t,p,q=group16(X)
 return dict(archHead=np.r_[p,z+h],archFoot=np.r_[p,z],slitHead=np.r_[q,z+s+l],slitFoot=np.r_[q,z+s],archSide=np.r_[p+u*1.476,z+h*.5],crest=np.r_[q-u*.75,z+w],crestR=np.r_[p+u*.986,z+w-.32])
def residual16(X,cams):
 w=marks16(X)
 return {key:{k:pixel(orig13[key],cams[orig13[key]],w[k])-v[key]for k,v in obs16.items()if key in v}for key in 'LHA'}
def stats16(X,cams):
 return np.round([np.sqrt(np.mean(np.sum(np.array(list(q.values()))**2,axis=1)))for q in residual16(X,cams).values()],2)
def fit16(cams,alt=1.,yaw=.8):
 gain=np.array([4.,5.,22.,2.4,1.,.76,.57,.56,.71,1.27])
 def loss(v):
  X=seed16+gain*v;cost=[v*np.r_[.72,.78,yaw,.78,.58,1.,1.,1.,1.,.74]]
  for n,r in residual16(X,cams).items():
   dev={'L':12.,'H':11.,'A':6.}[n]
   for k,m in r.items():
    cost.append(m*(alt if n=='A'else 1.)*(.486 if k.startswith('crest')or k=='archSide'else 1.)/dev)
  return np.concatenate(cost)
 op=least_squares(loss,np.zeros(len(seed16)),loss='soft_l1',f_scale=1.68,max_nfev=70)
 return seed16+gain*op.x
def access16(g,X):
 u,t,p,q=group16(X)
 grid=np.stack(np.meshgrid(np.arange(-9.,6.1,1.),np.arange(-4.,7.1,1.)),axis=-1)
 plane=p+grid@np.array([u,t])
 for sel in [lambda k:k=='TER_MainCliffCampus',bed,None]:
  y,m,s=Field(g,sel)(plane,True)
  print('height',np.percentile(y,[0,50,100]),Counter(m.tolist()).most_common(8))
 return plane
def survey16():
 c=pairs15();d={}
 for k in ['recommended','core','P','H']:
  for w in [0.,1.,2.]:
   x=fit16(c[k],w)
   d[k+str(w)]=dict(x=x,delta=residual16(x,c[k]),marks=marks16(x))
   print(k,w,x[:8].round(2),'err',stats16(x,c[k]),'based on core',stats16(x,c['core']))
 dump(A16/'portal.json',d)
 x=d['core1.0']['x'];g=detail('Ward14');access16(g,x)
 u,t,p,q=group16(x)
 mm=marks16(x)
 pts={k:a for k,a in mm.items()if k not in ['archFoot','slitFoot']};pts['end']=np.r_[p+u*3.+t*4.,x[3]]
 topmap(g,'arch16A',[-72,-37,-47,-12],24,pts)
 for n,box in [('low',[4180,955,5660,1761]),('high',[4140,885,5500,1586]),('autumn',[105,613,495,927]),('below',[338,225,711,532])]:
  diag(g,'arch16A',n,c['core'][n],799,box)
if __name__=='__main__':survey16()
