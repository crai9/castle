"""Guard-wall site relative to the existing playable stair, crossing and actual mesh."""
from basin13 import *
from scipy.optimize import least_squares
study14=A/'fourteen';study14.mkdir(exist_ok=True)
origin14=np.array([-18.66,-20.101,-30.36,69.008,2.02,73.32,73.86,1.865,3.14,3.35])
def course14(X):
 x,y,rot,z,pitch,l,r,d,ra,rb=X
 a=np.radians(rot);u=np.array([np.cos(a),np.sin(a)]);out=u[::-1]*np.array([1.,-1.])
 c=np.array([x,y]);q=c-out*d
 M=4*pitch;a=q-(M+ra*np.cos(np.pi/12))*u;b=q+(M+rb*np.cos(np.pi/12))*u
 return c,q,u,out,a,b
def posts14(X):
 x,y,rot,z,pitch,l,r,d,ra,rb=X;c,q,u,out,a,b=course14(X)
 return {'Q01/window1':np.r_[c-3.5*pitch*u,z],'Q01/window8':np.r_[c+3.5*pitch*u,z],
  'Q01/left':np.r_[c-4*pitch*u,z+3.04],'Q01/right':np.r_[c+4*pitch*u,z+3.04],
  'Q02/tipL':np.r_[a,l],'Q02/tipR':np.r_[b,r],'Q02/beltL':np.r_[a+out*ra,z-2.45],'Q02/beltR':np.r_[b+out*rb,z-2.45],
  'Q02/baseR':np.r_[b+out*rb,z-10.20]}
def clearance14(X):
 c,q,u,out,a,b=course14(X)
 p=read(repo/'specs/masterplan.json')['playable_walkthrough_path']
 ww=np.array([s['xyz'][:2]for s in p])
 pt=np.concatenate([np.linspace(x,y,140) for x,y in zip(ww[:-1],ww[1:])]);d=pt-q
 near=(pt[:,0]<20)&(pt[:,1]<30.)
 return np.array([np.linalg.norm(pt-a,axis=1).min()-X[8],np.linalg.norm(pt-b,axis=1).min()-X[9],np.min(np.maximum(abs(d@u)-4.*X[4],abs(d@out)-X[7])),a[0]+35.2-X[8],a[1]-X[8]+18.88,-14.-a[1]+X[8]])
def score14(X,cam):
 p=posts14(X);e={}
 for n in 'LHAB':
  v=orig13[n];q={k:pixel(v,cam[v],a)-catalog13[k][n][0]for k,a in p.items()if n in catalog13[k]}
  if q:e[n]=q
 return e
def fit14(cam,aut=1.,struct=1.25,course=origin14):
 spread=np.array([3.,3.,12.,1.35,.18,1.04,1.23,.35,.4,.42])
 def cost(v):
  x=course+v*spread
  e=score14(x,cam);res=[v*struct]
  for n,w in zip('LHA',[25.,20.,10.]):
   for k,z in e[n].items():
    t=1. if 'window'in k else .74 if 'tip'in k else .36 if 'base'in k else .5
    res.append(t*z*(aut if n=='A'else 1.)/w)
  a=clearance14(x)
  res.append(np.minimum(a-np.array([1.8,2.1,2.1,2.,.82,1.03]),0.)*4.)
  res.append(np.array([min(0.,x[7]-1.72)/.055,max(0.,x[7]-2.41)/.054,(x[6]-x[5]-.37)*1.24]))
  return np.concatenate(res)
 opt=least_squares(cost,np.zeros(10),max_nfev=58,ftol=5.e-7)
 a=course+spread*opt.x
 return a
def summarise14(n,x):
 print(n,'X',str(x.round(2).tolist()),'left and right',*[z.round(2).tolist()for z in course14(x)[-2:]],'clear',clearance14(x).round(1))
 for k in ['P','H','D1']:
  d=score14(x,rigs13()[k])
  print(k,*(n+':'+str([int(np.linalg.norm(v))for v in q.values()][:6])for n,q in d.items()))
if __name__=='__main__':
 data={}
 for tag in ['H','P','D1','Y','T']:
  for v in [0.,.78,1.55]:
   k=tag+str(v);cam=rigs13()[tag];x=fit14(cam,v)
   data[k]=dict(x=x,clear=clearance14(x),scores=score14(x,cam))
   if tag=='P'or v==.78:summarise14(k,x)
 dump(study14/'screen.json',data)
