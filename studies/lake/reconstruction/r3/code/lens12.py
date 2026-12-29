"""Re-section both photographs against measurements from the actual mesh.
Elevations and focal lengths are estimated. The comparison locks stay independent.
Investigate genuine perspective, including the measured six quayside lights, foreground and ridge.
Keep the rest of the lake and distant background out of control set for cross-checking."""
from orbit12 import core
from terrace12 import *
from solve3 import opaxis,span
from water9 import lamp,lampmiss,sloperec
from bundle10 import controls
from score8 import probes as survey
from scipy.optimize import least_squares
lake=['low','high']
def put(n,X):
 b=core[n]['Gate11'];key=list(b)
 q=np.array([b[t]['xyz']for t in key])
 for k,j in enumerate(key):
  if j.startswith(('Hall','Lantern')):q[k,2]+=X[8]
  elif j.startswith('East '):q[k]+=X[5:8]
  elif j in ('Bell tip','Belfry tip'):q[k]+=np.r_[X[1:3],X[3]+X[4]]
  elif j in ('Dial','Clock south','Clock north','North dial'):q[k]+=X[1:4]
  elif j in ('Drum tip','Round pinnacle'):q[k,2]+=X[0]
  elif j.startswith('Keep '):q[k,2]+=X[9]
 return key,q,np.array([b[t]['target']for t in key])
def grade(n,p,k,r):
 dist=np.linalg.norm(r,axis=1)
 a=np.array([core[n]['Gate11'][t]['shared']for t in k]);b=np.array([t.startswith(('S0','Field'))for t in k])
 return [np.mean(dist[m]**2)**.5 for m in [a,~b,b,np.ones(len(k),bool)]]+[np.mean(np.linalg.norm(lampmiss(n,p),axis=1))]
def getP(n,p,x=0):
 s0=sloperec[n]
 return np.array([(opaxis(n,p,[x,y])-s)/max(.018,w*.73) for x,y,s,w,c in s0])
def derived(n,p):
 face=np.array([40.93,35.6,112.5])
 # Cylinder axis, left and right silhouette in a measured scan line, independent of angle of view.
 a,b,d=axes(p);known=L['shaft_edges'][old[n]]
 y=known[2];t=np.dot(face-p[:3],d)
 # Solve the two tangent points to the physical cylinder.
 xy=p[:2]-face[:2];r=8.4
 foot=xy*r*r/(xy@xy);w=xy[::-1]*[1,-1]*r*np.sqrt(xy@xy-r*r)/(xy@xy)
 X=np.vstack([face[:2]+foot+w,face[:2]+foot-w])
 v=b-(y-centre(n,p)[1])*d/focal(n,p)
 z=p[2]-(X-p[:2])@v[:2]/v[2]
 u=pixel(n,p,np.c_[X,z])[:,0]
 return np.sort(u)-known[:2]
def skys(n,p):
 xyz,marks=controls[n];w=pixel(n,p,xyz)
 return w,marks
def bend(n,p):
 a,m=skys(n,p)
 if n=='low':return (a[:,1]-m)/np.array([36.]*7+[25.,26.,25.,22.,33.,27.,27.,25.,24.][:len(m)-7])
 # only constrain the two ends of the middle bank, not the distant spur
 wt=np.array([.4,.4,.4,.4,.4,.4,.4,.38,.28,.28,.28,.22,.28,.32,.36,.38,.48,.51,.7,.74,.76,.84,.84])
 return (a[:,1]-m)*wt/41.
def report12(n,p,X,snapshot=False,kxyz=None):
 k,q,y=put(n,X)if kxyz is None else kxyz
 z=pixel(n,p,q);r=z-y
 out=dict(c=p,errors=dict(zip(k,r)),grade=grade(n,p,k,r),keystone=getP(n,p),shaft=derived(n,p),pier=lampmiss(n,p))
 if snapshot:
  a=snapshot if isinstance(snapshot,dict)else beds12()
  b,m,d=shorecast(a,n,p,div=2.87)
  out.update(shore=b,ridge=m)
 return out
@lru_cache(None)
def beds12():return combine(shoregeom(dict(np.load(M/'h11-raw.npz'))),mountains())
def info12(s,n,r,pose=False):
 g=r['grade'];t=(' %.1f/%.1f'%(r['shore']['mean'],r['ridge']['mean']))if 'shore'in r else ''
 print(s,n,*np.round(g,1).tolist(),'shaft',np.rint(r['shaft']).astype(int).tolist(),t,' '.join('%g'%v for v in np.round(r['c'],2)) if pose else '',flush=True)
def section(n,X,hold=(),tier='blend',wt=1.,head=1.,pier=1.,ridge=.0,orig=None,kxyz=None):
 k,q,y=put(n,X) if kxyz is None else kxyz
 lo=n=='low'
 init=cam0[n] if orig is None else orig
 step=np.array([21.,26.,.52,3.68,3.45,.65,2.06,354.,254.]if lo else[26.,32.,5.46,3.64,3.66,.68,2.63,392.,304.])
 dev=np.array([[35.,31.]if t.startswith('S0')else[64.,58.]if t.startswith('Field')else[51.,49.]if t.startswith(('East ','Bell','Dial','Watch'))else[51.,47.]for t in k])
 if tier=='flat':dev[:]=38.
 if tier=='trim':dev[np.array([t.startswith(('S0','Field'))for t in k])]*=.74
 if tier=='full':dev=np.array([[22.,23.]if t.startswith(('S0','Field'))else[47.,48.]for t in k])
 use=np.array([not any(t.startswith(w)for w in hold)for t in k])
 edges,targets=selections(n)[1]
 if ridge:
  src=shorecast(beds12(),n,poses[n],div=2.8)[1]
  xx=src['xyz']
 def loss(v):
  a=init+v*step
  r=pixel(n,a,q)-y;sd=dev
  l=lampmiss(n,a)
  pen=[min(0,a[2]-(.42 if lo else 8.))*9.,max(0,a[2]-(1.86 if lo else 38.))*3.,max(0.,abs(a[7])-1000.)/55.,max(0.,abs(a[8])-551.)/50.,max(0.,abs(a[5])-1.4)*3.]
  cost=[((r/sd)[use]).ravel(),np.asarray(pen),v*wt,derived(n,a)*head/[36.,36.],getP(n,a)*.92]
  cost.extend([(l[[0,-1]]*pier/[59.,20.]).ravel(),bend(n,a)*pier])
  if ridge:cost.append((pixel(n,a,xx)[:,1]-edges[:,1])*(ridge/111.))
  return np.concatenate(cost)
 fit=least_squares(loss,np.zeros(9),loss='soft_l1',f_scale=2.78,ftol=4.e-7,max_nfev=46)
 return init+fit.x*step
def scenarios():
 change=lambda a:np.r_[a[0],0.,0.,0.,a[1],a[2:5],a[5:7]]
 return {k:change(z)for k,z in {
 'H':[0.]*7,'roof':[-1.6,-2.6,0,0,0,0,0],'wing':[-1.6,-2.6,1.2,4.2,-1.15,0,0],
 'shift':[-1.6,-2.6,2.5,8.,-2.76,0,0],'front':[-1.6,-2.6,3.76,9.76,.5,0,0],
 'sunken':[-1.6,-3.2,2.16,5.68,-4.96,0,0],
 'plinth':[-1.6,-2.8,1.9,5.13,-1.78,2.9,1.18],
 'needle':[-1.6,-2.8,0,0,0,3.8,1.19]}.items()}
if __name__=='__main__':
 ans={}
 for n in lake:
  for name,X in scenarios().items():
   for v,kw in [('opt',{}),('lens',dict(wt=1.66,ridge=.275)),('shore',dict(tier='flat',pier=1.07,head=1.72,wt=.78))]:
    if v!='opt' and name not in ('H','wing','shift','plinth','needle'):continue
    p=section(n,X,**kw)
    r=report12(n,p,X,True)
    ans.setdefault(n,{})[name+'-'+v]=dict(X=X,**r)
    info12(name+'-'+v,n,r,name in ['H','wing'])
  dump(study12/'sections.json',ans)
