"""A rigid oval + witness portal in a common co-ordinate system. Re-use E only as a local stadium survey."""
from probe3 import *
from scipy.optimize import least_squares
from PIL import Image
F=R/'field'
for n in ['34','36','37','48']:
 size[n]=np.array(read(F/'sizes.json')[n])
 files[n]=F/(n+'.webp')
prior={n:read(F/f'fit{n}.json')for n in ['34','36','37']}
def station(n):
 q=prior[n]
 r=np.array(q['matrix'])[3,:3]
 u=np.r_[q['eye'],np.rad2deg(np.arctan2(*r[:2])),np.rad2deg(np.arcsin(r[2])),np.rad2deg(q['roll']),q['lens']]
 if np.linalg.norm(matrix(n,u)[0]-np.array(q['matrix'])[0])>.003:u[5]*=-1
 assert abs(matrix(n,u)[[0,1,3]]-np.array(q['matrix'])[[0,1,3]]).max()<.001,(u,matrix(n,u),q['matrix'])
 return u
# Ground plan vectors, longitudinal distance positive facing downfield.
J0=np.array([-163,104,18,16.1,1.])
def axis(t):
 a=np.deg2rad(t);s,c=np.sin(a),np.cos(a)
 return np.array([[s,-c],[c,s]])
def remapxy(x,a,b):
 return ((np.array(x)-a[:2])@axis(a[2]).T@axis(b[2]))*(b[4]/a[4])+b[:2]
def conv(v,b=J0,a=J0):
 xyz=np.array(v,dtype=float)
 xyz[...,:2]=remapxy(xyz[...,:2],a,b);xyz[...,2]=(xyz[...,2]-a[3])*(b[4]/a[4])+b[3]
 return xyz
def fieldposes(b):
 cams={}
 for n in prior:
  u=station(n);u[:3]=conv(u[:3],b);u[3]+=18.-b[2];cams[n]=u
 return cams
def cap(b,t=1):
 return np.r_[b[:2]+b[4]*(np.array([49*np.sin(t*.52),-29*np.cos(.52)])@axis(b[2])),b[3]+b[4]*(11.45 if t>0 else 9.75)]
def eave(k):
 m=p[k];return np.r_[m[:2],m[2]-m[3]]
def widths(n,u,q,w):
 return w*focal(n,u)/((q-u[:3])@axes(u)[2])
caps={'low':[[1972.,2238.]],'high':[[2257.,1471.],[2023.,1505.]]}
sills={'36':[880.,80.],'37':[980.,134.]}
def fit(k='S01',limits=(.999999,1.000001),wc=1,ws=1,order=1,priority=False):
 def err(b,show=False):
  losses=[];diagnostics={}
  for n,picks in caps.items():
   u=cam[n]
   q=np.array([cap(b,t)for t in [order,-order]])
   pts=pixel(n,u,q)
   for m,pick in enumerate(picks):
    losses.extend(wc*(pts[m]-pick)/([15,16] if m==0 else [36,22]))
   diagnostics[n]=dict(caps=pts,width=widths(n,u,q[0],5.78*b[4]))
  for n,u in fieldposes(b).items():
   if n=='34':continue
   xyz=eave(k);pt=pixel(n,u,xyz);d=widths(n,u,xyz,p[k][4])
   losses.extend(ws*(pt-sills[n])/(12 if n=='36' else 24))
   losses.append(ws*(d-(52 if n=='36'else 91))/(10 if n=='36'else 19))
   diagnostics[n]=dict(sill=pt,width=d)
  local=(p[k][:2]-b[:2])@axis(b[2]).T/b[4]
  losses.append((b[4]-1)/(.15 if priority else .27))
  losses.append((b[2]-18.)/46)
  if show:return dict(solution=b,checks=diagnostics,sillLocal=local,k=k,err=round(float(np.linalg.norm(losses)),2))
  return losses
 res=least_squares(err,[-76.,216.,18.,25.,1.],bounds=([-230,74,-62,12,limits[0]],[-21,370,98,47,limits[1]]))
 return err(res.x,True)
def fmt(d):
 return [np.round(np.r_[d['solution'],d['err'],d['sillLocal']],1),*[np.round(np.r_[np.ravel(list(k.values())[0]),k['width']],0) for k in d['checks'].values()]]
if __name__=='__main__':
 for n in prior:print(n,station(n))
 for k in ['S01','S02']:
  for order in [1,-1]:
   for limits in [(1.-1.e-7,1+1.e-7),(.64,1.49)]:
    q=fit(k,limits,order=order);print(k,order,*fmt(q))
 for w in [0,.1,.33,1.,3.]:print('w',w,*fmt(fit(ws=w,priority=True)))
