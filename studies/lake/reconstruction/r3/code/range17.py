"""Recovered seven of eight visible openings as constraint on the depth of the eastern stair drum."""
from proof16 import *
from scipy.optimize import least_squares
from battlement15 import z0,z1,z2,co,da
A17=A/'seventeen';A17.mkdir(exist_ok=True)
def rays17():
 with open(E13/'architecture7/arcade_readings.csv')as f:data=list(csv.DictReader(f))
 return {e['mark']:np.array([float(e['x']),float(e['y'])])for e in data}
def angles17(X,dx=0.,dy=0.,left=0.):
 phi,c,u,t,a,b=model15.stations(X)
 return phi,c,u,t,a+t*left,b+dx*u+dy*t
def centres17(X):
 ang,c,u,t,a,b=angles17(X)
 return np.c_[X[:2]+X[4]*np.arange(-3.5,4.)[:,None]*u,np.full(8,X[3]-.0415)]
def clear17(X,camera,dx=0.,dy=0.,right=.0,left=.0):
 # Signed clearance positive when a sightline can reach the opening.
 phi,c,u,t,a,b=angles17(X,dx,dy,left)
 def test(n,k,d,r):
  origin=camera[n][:2];s=centres17(X)[:,:2]-origin;y=d-origin
  w=np.clip((s@y)/np.sum(s*s,axis=1),0.,1.)
  return np.linalg.norm(s*w[:,None]-y,axis=1)-r
 return {k:np.array([test(orig13[k],k,d,r)for d,r in [(b,X[9]+right),(a,X[8])]])for k in 'LHAB'}
def study17(g,X,p=None):
 # Compare centre hits on reopen. A lead, pane or lantern counts as the opening.
 out={}
 cam=pairs15()['core']if p is None else p
 for k in 'LHAB':
  name=orig13[k]
  obs=centres17(X)
  uv=pixel(name,cam[name],obs);lo=uv.min(0)-14;hi=uv.max(0)+14
  w=min(2910,int((hi-lo)[0]*7.))
  box=[*lo,*hi]
  ids,dist=crop3(name,cam[name],box,w,g)
  pix=((uv-lo)*w/(hi-lo)[0]).astype(int)
  names=g['names'][ids[pix[:,1],pix[:,0]]]
  out[k]=dict(uv=uv,surface=names.tolist())
  print(k,' '.join(q.replace('R3_Screen','')for q in names))
 return out
def refit17(cams,at):
 # Independent least-squares transfer. Use only the indicated rows to predict the remaining views.
 m=ward15.site14()
 def calc(q,keys):
  X=m.copy();X[:5]=q;d=centres17(X)
  return {k:pixel(orig13[k],cams[orig13[k]],d[:len(data15[k])])-data15[k]for k in keys}
 def loss(q):
  return np.concatenate([delta.ravel()/{'L':9.,'H':8.,'A':3.,'B':2.}[k]for k,delta in calc(q,at).items()])
 op=least_squares(loss,m[:5],bounds=([-70.,-70.,-60.,60.,1.35],[-4.,0.,-12.,74.,2.8]))
 return dict(x=op.x,rms={k:np.sqrt(np.mean(np.sum(u**2,axis=1)))for k,u in calc(op.x,'LHAB').items()})
def start17():
 X=ward15.site14();d={}
 for mode in ['core','recommended','P','H']:
  d[mode]={};c=pairs15()[mode]
  for keys in ['HA','LA','LHA','LHAB']:
   y=refit17(c,keys)
   print(mode,keys,y['x'].round(2),np.round(list(y['rms'].values()),2))
   d[mode][keys]=y
 c=pairs15()['core']
 g=detail('Cloister15')
 d['current']=study17(g,X)
 for off in [0.,-.45,-.84,-1.16,-1.42,-1.65,-1.83,-2.04]:
  t=clear17(X,c,dy=off)
  print('offset',off,[np.r_[t[k][0,-2:],t[k][1,0]].round(2).tolist()for k in t])
 dump(A17/'masked.json',d)
 for n,box in [('below',[589,120,815,338]),('low',[5180,542,6190,1350]),('high',[4895,541,5595,1010])]:
  diag(g,'m17',n,c[n],780,box)
if __name__=='__main__':start17()
