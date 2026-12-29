"""Water-to-land contacts from the visibility buffer in the source gate. Coordinates in native pixels."""
from solid7 import *
from harbour8 import lamps8
from quay8 import lamp
from src.refinement.run import digest
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
from solve3 import opaxis
from core4 import sloperec
coast=A/'coast'
def selections(n):
 file=coast/('W-'+old[n]+'-picks.csv')
 with file.open() as f:r=list(csv.DictReader(f))
 def part(w):return [np.array([[float(row['u']),float(row['ref v'])]for row in r if (row['group']in ['shore','left spur','middle spur','far water','right spur'])==w]),[row['group']for row in r if (row['group']in ['shore','left spur','middle spur','far water','right spur'])==w]]
 return part(True),part(False)
def shorecast(t,n,p,div=3.,surf_only=False,verbose=False):
 # Capture terrain and water, leaving out vegetation and foreground massing.
 m,w,h=frustum(n,p,None,round(size[n][0]/div))
 f,d=raster_faces(t,m,w,h)
 ids=np.r_[t['ids'],-1][f]
 wmask=np.r_[t['names']=='L2_Water',False][ids]
 x=(np.arange(w)+.5)*size[n][0]/w
 line=np.argmax(wmask,axis=0)
 line[~wmask.any(0)]=h-1
 pl=(line+.5)*size[n][1]/h
 sky=np.argmax((ids>=0),axis=0)
 first=(sky+.5)*size[n][1]/h
 dep=1./np.maximum(d[line,np.arange(w)],1.e-8)
 z=1./np.maximum(d[sky,np.arange(w)],1.e-8)
 y=np.column_stack([x,pl,first,dep,z])
 def test(o,edge,depth,g):
  v=np.interp(o[:,0],x,median_filter(edge,size=max(1,int(13./div)|1)))
  dist=np.interp(o[:,0],x,median_filter(depth,size=max(1,int(13./div)|1)))
  delta=v-o[:,1]
  src=np.c_[o[:,0],v]
  xyz=p[:3]+rays(n,p,src,False)*dist[:,None]
  if verbose:print(n,' '.join('%i/%+i@%i'%(u,d,min(z,9999))for u,d,z in zip(o[:,0],delta,dist)))
  return dict(obs=o,model=v,delta=delta,depth=dist,xyz=xyz,group=g,mean=np.mean(abs(delta)),rms=np.mean(delta**2)**.5,median=np.median(abs(delta)),maximum=np.max(abs(delta)))
 obs,mt=selections(n)
 return test(obs[0],pl,dep,obs[1]),test(mt[0],first,z,mt[1]),y
def shoregeom(g):
 return select(g,lambda k:bed(k) or k=='L2_Water')
def stats9(record,n,p,allpoints=False):
 return np.array([pixel(n,p,a['xyz'])-a['target']for k,a in record.items()if a['kind']!='weak' and (allpoints or a['shared'])])
def lampmiss(n,p):return pixel(n,p,lamps8())-lamp[n]
def slope(n,p):
 return np.array([(opaxis(n,p,[x,y])-s)/max(.018,dev*.79) for x,y,s,dev,c in sloperec[n]])
def fit(n,p0,nears,rec,stiff=1.,light=1.,coastweight=1.,ski=.0,verbose=False):
 uv=np.array([a['target']for a in rec.values()]);X=np.array([a['xyz']for a in rec.values()]);k=list(rec)
 sd=np.array([[28,34]if a.startswith('S0')else[67,60] if a not in ('Watch','Bell tip','Dial','Drum tip')else [77.,84.]for a in rec])
 scales=np.array([20.,38.,.39 if n=='low'else 5.75,4.,3.36,.64,2.6,367.,267.]);islo=n=='low'
 sources=nears[0];tgt=sources['obs'][:,1];world=sources['xyz'].copy();world[:,2]=-.18
 valid=sources['depth']<1.e5
 s=np.array([17. if islo else 38. if k in ('left spur','middle spur')else 58. for k in sources['group']])
 def fn(a,user=False):
  p=p0+a
  e=pixel(n,p,X)-uv
  dq=(pixel(n,p,world)[:,1]-tgt)
  sky=pixel(n,p,nears[1]['xyz'])[:,1]-nears[1]['obs'][:,1]
  pri=(p-TEST[n])/scales*stiff
  edge=lampmiss(n,p)[[0,-1]]
  if user:print(n,p.round(2),'fit',np.linalg.norm(e)/len(e)**.5,'lamps',edge.round(1),'shore',np.round(dq))
  return np.r_[(e/sd).ravel(),(edge/[49.,20.]).ravel()*light,pri,slope(n,p),dq[valid]*coastweight/s[valid],sky*ski/64.,max(0,(.47 if islo else 7.)-p[2])*45.]
 opt=least_squares(fn,np.zeros(9),loss='soft_l1',f_scale=1.3,max_nfev=210)
 if verbose:fn(opt.x,True)
 return p0+opt.x
def trial9(tag,folder='Quay9',record=True):
 g=shoregeom(detail(folder));a=read(V/'fit/anchors.json');out={}
 for n in ['low','high']:
  out[n]={}
  def run(p,model,verbose=False):
   w,m,path=shorecast(g,n,p,div=2.6,verbose=verbose)
   marks=stats9(a[n][folder],n,p);ll=lampmiss(n,p)
   print(n,model,'wt/mt',round(w['mean']),round(m['mean']),'centres/lights',round(np.linalg.norm(marks)/len(marks)**.5),round(np.linalg.norm(ll)/len(ll)**.5),'pose',p.round(2),flush=True)
   out[n][model]=dict(camera=p,shore=w,ridge=m,errors=marks,lamps=ll)
   return w,m
  run(poses[n],'locks')
  seeds=run(TEST[n],'rebuild',True)
  for key,params in {'lights':[1.,1.,0.,0.],'shore':[1.,.92,1.,0.],'crests':[1.,.92,1.,.67],'sky':[.81,1.5,.62,.33],'lightest':[.59,1.5,.1,.09]}.items():
   p=fit(n,TEST[n],seeds,a[n][folder],*params)
   run(p,key)
 if record:dump(coast/(tag+'.json'),out)
 return out
if __name__=='__main__':trial9('first')
