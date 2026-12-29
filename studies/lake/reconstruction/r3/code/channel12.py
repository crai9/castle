"""Camera comparisons constrained by positive sightlines, both banks of the inlet and six jetty lamps.
Exploratory priors are deliberately broad, with dimensionless residuals kept apart from measured errors."""
from lens12 import *
from water9 import shorecast
from functools import lru_cache
from scipy.ndimage import median_filter
def horizon(n,p,x):
 # local projection of the plane at infinity z=0. A water observation has to be BELOW it.
 v=axes(p)[:,2]
 return centre(n,p)[1]-(v[2]*focal(n,p)+(np.asarray(x)-centre(n,p)[0])*v[0])/v[1]
def place(n,p,xy,z=-.18):
 r=rays(n,p,xy,False);t=(z-p[2])/r[...,2]
 return p[:3]+r*t[...,None],t
@lru_cache(None)
def sites(n):
 lo=n=='low';t=beds12();u,m=selections(n)
 p=cam0[n];wet,mt,d=shorecast(t,n,p,div=3.42)
 mr=shorecast(t,n,poses[n],div=3.52)[1]
 wt=wet['xyz'];wt[:,2]=-.18
 return u[0],wt,mr['xyz'],m[0]
def station12(n,X,weight=1.,restriction=1.,east=1.,light=1.,fixed=None,base=None,omit=[],show=False,alt=None):
 k,q,y=put(n,X) if alt is None else alt
 lo=n=='low'
 init=cam0[n]if base is None else base
 step=np.array([21.,26.,.55,4.37,4.14,.74,2.35,406.,289.]if lo else[31.,38.,6.69,4.23,4.2,.83,3.13,440.,357.])
 dev=np.array([[28.,30.]if t.startswith('S0')else[49.,37.]if t.startswith('Field')else[56.,54.]if t.startswith(('East ','Bell','Dial','Watch'))else[52.,49.]for t in k])
 use=np.array([t not in omit for t in k])
 uv,wet,rock,target=sites(n)
 # Soft constraints on the relative layers. The ridge heights are allowed a new fit.
 if lo:
  depths=np.array([960.,965.,955.,931.,760.,544.,464.,201.,117.,94.,75.,61.,55.])
  a,b=np.array([1.9]*7+[.9]*6),np.array([11.]*7+[29.]*6)
 else:
  depths=np.array([380.,407.,420.,473.,487.,663.,697.,745.,930.,935.,932.,940.,730.,624.,510.,457.,456.,463.,278.,221.,175.,161.,153.])
  a,b=np.array([.65]*5+[.97]*3+[1.7]*4+[.87]*4+[.94,.94]+[.72]*5),np.array([57.]*5+[64.]*3+[60.]*4+[55.]*4+[57.,63.]+[65.]*5)
 scr=uv[:,0];z0=uv[:,1]
 subset=(np.array([0,2,5,7,9,11,12])if lo else np.array([0,3,5,8,11,15,18,20,22]))
 # Bound any excursion past the horizon even when an observed edge is ambiguous.
 def f(v,raw=False):
  p=init+v*step;r=pixel(n,p,q)-y;t=lampmiss(n,p)
  scrland=pixel(n,p,wet)
  error=scrland[:,1]-z0
  dn=z0-horizon(n,p,scr)
  expected=(p[2]+.18)*focal(n,p)/(-axes(p)[1,2]*depths)
  # at low y=2880 a 1-px change has a large effect. Do not force the far water to a unique distance.
  invalid=np.minimum(dn-expected*(.27 if lo else .39),0.)
  physical=((dn-expected)/b)*a
  lam=(t[[0,5]]/[42,13]if lo else t[[0,5]]/[45.,24.])
  l0=np.array([(p[2]-fixed)/(.03 if lo else .18)])if fixed is not None else np.array([min(0.,p[2]-(.33 if lo else 7.))*11.,max(0.,p[2]-(1.94 if lo else 42.))*9.])
  mag=np.array([max(0.,abs(p[7])-927.)/66.,max(0.,abs(p[8])-513.)/53.,max(0.,abs(p[5])-1.22)*3.])
  loss=[(r[use]/dev[use]).ravel(),getP(n,p),derived(n,p)/[37.,39.],v*weight,l0,mag,
    physical[subset]*restriction,invalid/(.50 if lo else 3.7),error*restriction*a**-.43/(22. if lo else 63.),
    lam.ravel()*light,(pixel(n,p,rock)[:,1]-target[:,1])*(east/(392. if lo else 276.))]
  if raw:return p,dn,loss
  return np.concatenate(loss)
 opt=least_squares(f,np.zeros(9),loss='soft_l1',f_scale=1.7,ftol=1.e-6,max_nfev=69)
 p,dn,errors=f(opt.x,True)
 xx,z=place(n,p,uv)
 r=report12(n,p,X,show,alt);r.update(X=X,minwater=dn.min(),dist=z,landing=xx,loss=float(np.linalg.norm(np.concatenate(errors))))
 return r
def summarize(n,tag,r):
 e=r['grade']
 print(n,tag,'C',round(r['loss'],2),*np.rint(e).astype(int).tolist(),'shore',round(r['shore']['mean']),'crest',round(r['ridge']['mean']),'depth',int(r['dist'][8 if n=='high'else 0]),'Z',round(r['c'][2],2),flush=True)
def delta12(u=0):
 # Do not shift the garden or serving hall. The upper keep is short in three sources.
 d=np.r_[-1.22,0.,0.,0.,-1.52,2.785,5.947,2.177,0.,2.236]
 if u==1:d[5:8]=0.
 if u==2:d[5:8]=[3.41,8.31,.74]
 if u==3:d*=0.
 return d
if __name__=='__main__':
 d={}
 for n in ['low','high']:
  d[n]={}
  for k in [0,1,2,3]:
   for j,pars in enumerate([{},dict(weight=.68,light=1.8,east=.46),dict(weight=1.1,light=.5,east=1.71),dict(weight=.79,light=.32,east=.0,restriction=.6),dict(weight=1.7,light=1.37,east=.8)]):
    if k and j in (2,3,4):continue
    r=station12(n,delta12(k),**pars,show=True)
    tag=str(k)+'_'+str(j);d[n][tag]=r;summarize(n,tag,r);dump(study12/'channel.json',d)
  for z in ([.57,.84,1.21,1.6] if n=='low'else[13.,16.,19.,22.,25.,28.,31.,34.]):
   r=station12(n,delta12(),fixed=z,show=True)
   tag='Z'+str(z);d[n][tag]=r;summarize(n,tag,r);dump(study12/'channel.json',d)
