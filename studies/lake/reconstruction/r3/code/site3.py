from inlet3 import *
def atb(b,t,r,side=-1):
 t=np.asarray(t);return b[:2]+np.stack([(37*b[4]+r)*np.sin(t),side*(17*b[4]+r)*np.cos(t)],axis=-1)@axis(b[2])
def hip(q,i):return np.r_[atb(q,q[5+i],q[4]*12),q[7+i]]
def extras(q):
 caps_=[hip(q,i)for i in range(2)]
 ca=fieldposes(q[:5])
 w={}
 for n in caps:
  ts=np.linspace(-.64,.64,17)
  a=atb(q,ts,q[4]*15)
  w[n]=dict(caps=pixel(n,cam[n],caps_),foot=pixel(n,cam[n],np.c_[a,np.full(len(a),-.18)]),rail=pixel(n,cam[n],np.c_[a,np.full(len(a),q[3]+5.62*q[4])]),deck=pixel(n,cam[n],np.c_[a,np.full(len(a),q[3])]),heads=pixel(n,cam[n],np.c_[a,np.full(len(a),q[3]-4.3*q[4])]),s01=pixel(n,cam[n],p['S01'][:3]))
 for n in ['36','37']:
  v=ca[n];pt=pixel(n,v,eave('S01'));d=widths(n,v,eave('S01'),p['S01'][4])
  w[n]=dict(sill=pt,width=d,cone=pixel(n,v,p['S01'][:3]))
 return w
def solve(high=1.5,ds=True,ft=1,order='fit'):
 def residual(q,show=False):
  ex=extras(q);k=q[4]
  loss=[]
  for n,w in ex.items():
   if n in ['36','37']:
    loss.extend(ft*(w['sill']-sills[n])/(12 if n=='36'else 24))
    loss.append(ft*(w['width']-(52 if n=='36'else 91))/(10 if n=='36'else 19))
    continue
   for i,t in enumerate(caps[n]):
    loss.extend(((w['caps'][i]-t)/(np.array([15.,16.])if i==0 else [36.,22.])))
   if ds:
    for role,mark,sd in [('rail','parapet',32),('deck','gallery',39),('heads','base heads',44),('foot','water soft',90)]:
     poly=w[role][:];x,y=poly.T
     pts=np.array(data[old[n]][mark]);s=np.argsort(x);at=np.interp(pts[:,0],x[s],y[s])
     loss.extend((at-pts[:,1])/sd/len(pts)**.5)
    loss.extend((np.array([x.min(),np.percentile(x,85)])-([1788.,2017.] if n=='low'else[2001.,2356.]))/np.array([79,100]))
  loss.append((k-1.)/.29);loss.append((q[2]-18.)/44.)
  loss.extend((q[5:7]-[.52,-.52])/[.21,.21])
  loss.extend((q[7:9]-q[3]-np.array([11.45,9.75])*k)/2.8)
  loss.append((q[3]-16.1*k)/4.7)
  if show:return dict(guess=q,loss=np.linalg.norm(loss),checks=ex)
  return loss
 q0=[-79,230.,11.,22.,min(1.31,high),.52,-.52,37.,35.]
 a=least_squares(residual,q0,bounds=([-185,142,-28,12,.9,.08,-.54,24,24],[-26,344,60,37,high,.54,-.04,53,52]))
 return residual(a.x,True)
data=read(F/'traces.json')
def disp(res):
 print(np.round(res['guess'],3),round(res['loss'],1))
 for n,t in res['checks'].items():
  if n in caps:
   print(n,np.round(t['caps'].ravel(),0),*[np.round(t[k][[0,8,16]].ravel()).astype(int)for k in ['rail','foot']])
  else:print(n,t['sill'].round(),t['width'].round())
if __name__=='__main__':
 tests={}
 for h in [1,1.18,1.28,1.38,1.5,1.65]:
  z=solve(h);disp(z);tests[h]=z
 dump(A/'site3.json',tests)
