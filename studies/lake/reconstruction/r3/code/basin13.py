"""Use the same cross-sections and joined ranges in detail and in the independent structural layout."""
from wood13 import *
import live12
from live12 import packet12
from views10 import enriched
def plan13():
 return winner13(),np.array(read(A13/'south.json')['5']['ridge'])
def setup13(d=d12,leaves=False,blueprint=None):
 p,a=plan13() if blueprint is None else blueprint
 move,add=setup12(d,leaves)
 def terrain(k,v,grey,m):
  w,sel,n=move(k,v,grey,m)
  if k in northern:
   assert w is not None
   w=uplift(w,k,p)
  return w,sel,n
 def wing(grey):
  return [*add(grey),land13(a,density=1.,grey=grey)]
 return terrain,wing
def prepare13(d,tag='k13'):
 p,s=plan13()
 live12.forest4=forest13;live12.clean5=clean13;live12.clip5=canopy13
 packet12(d,tag,d12,setup13,use12)
 dump(R/d/'watershed.json',dict(terrain=p,south=s,views=rigs13()['P'],source='Court12B'))
def radial13(t,n,p,w=1490):
 f,d=raster_faces(t,*frustum(n,p,None,w))
 nv=np.r_[t['names'],np.array(['sky'])];ids=np.r_[t['ids'],-1][f]
 mask=np.array([n in northern or n.startswith(('TER_R3_SouthRange','Rear mountain'))for n in nv])
 return np.r_[t['ids'],-1][f],nv[ids]if w<990 else nv,mask[ids]
def banktest13(g,t):
 # Ensure old building surfaces have no new nearer mountain or altered water across the entire plate.
 out={}
 for n in list(TEST)+['lake26','higher30','bendL','bendH','ivyring']:
  if n in ['lake26','higher30']:name='low'if n=='lake26'else 'high';p=poses[name]
  elif n.startswith('bend'):name='low' if n=='bendL'else'high';p=rigs13()['P'][name]
  elif n=='ivyring':name='ivy';p=eye
  else:name=n;p=TEST[n]
  w=min(1484,size[name][0])
  m=frustum(name,p,None,w)
  def names(v):
   f,d=raster_faces(v,*m)
   nv=np.r_[v['names'],np.array(['sky'])];ids=np.r_[v['ids'],-1][f]
   isbuilding=np.array([k!='sky'and not bed(k)and not k.startswith(('L2_','STUDY_Ground_','STUDY_Foliage_'))for k in nv])
   return ids,nv,isbuilding[ids]
  a,x,b=names(g);c,y,e=names(t)
  changed=np.array([s in northern or s.startswith('TER_R3_SouthRange')for s in y])[c]
  v=b&changed
  lost=Counter(x[a[v]].tolist());surf=Counter(y[c[v]].tolist())
  rec=dict(width=w,height=b.shape[0],new_sky=int(np.sum((c<0)&(a>=0))),new_land=int(np.sum((c>=0)&(a<0))),lost=int(v.sum()),coverers=surf,hidden=lost)
  print(n,rec['new_land'],rec['new_sky'],int(v.sum()),lost.most_common(4),flush=True)
  out[n]=rec
 return out
def pilot13():
 g0=detail('Court12B')
 p,s=plan13();t0=combine(adapt13(g0,p),land13(s).model())
 m=mountains();g=combine(g0,m);t=combine(t0,m)
 x=check13(g0,adapt13(g0,p));u=grade13(shoregeom(t),show=True)
 d={}
 for name in ['low','high']:
  d[name]={}
  for k in ['D1','P','H']:
   p=rigs13()[k][name];w,r,_=shorecast(shoregeom(t),name,p,div=2.75)
   d[name][k]=dict(shore=w,crest=r);print(k,name,w['mean'],r['mean'],flush=True)
 dump(A13/'pilot.json',dict(identity=x,night=u,water=d))
 for n in ['wide','high','low','winter','ivy','autumn','close']:
  diag(t,'K13',n,p=rigs13()['P'][n],w=1275)
 dump(A13/'trial-coverage.json',banktest13(g,t))
if __name__=='__main__':
 if len(sys.argv)>1:prepare13(*sys.argv[1:])
 else:pilot13()
