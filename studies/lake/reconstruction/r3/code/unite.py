"""Test the apex hypothesis against dense stereo, registered central landmarks and the two lake plates."""
from pair3 import *
import slopes
from trace import pairs
n1,n2='wide','close'
scratch=read(I/'calibration/measure/picks.json')
key_names=['Tall shaft','Round pinnacle','Upper bridge parapet']
station=np.array([scratch['model'][k]['xyz']for k in key_names])
marks={n:np.array([scratch['model'][k]['pixels'][views[n]]for k in key_names]) for n in [n1,n2]}
extra_ids=['rear rim','apex','flank','left','dome','mid','range','small','distant battlement','outer spire','cupola','lamp','mid rear']
extra=[([1773,378],[1772,389]),([1768,5],[1771,-11])]
extra+=[tuple(scratch['inferred'][k]['pixels'][views[n]] for n in [n1,n2]) for k in extra_ids[2:8]]
extra+=[([2305,1022],[2363,1026]),([2457,1165],[2508,1232]),([2087,869],[2113,911]),([1165,375],[1197,343]),([767,777],[783,764])]
extra=np.asarray(extra)
anchors=np.array([[1131,343],[1423,455],[1282,697],[1768,5],[1773,384],[1986,495],[521,459],[890,675],[876,1134],[1141,504]])
def local():
 a,b,test=data()
 tt=np.load(A/'tracks.npz')
 for k,mu in enumerate(anchors):
  i=np.linalg.norm(a-mu,axis=1)<85
  if sum(i)<5:continue
  offs=b[i]-a[i]
  print(mu,len(offs),np.percentile(offs,[15,50,85],axis=0).round(2).tolist())
def posesfor(kind):
 p={}
 if kind=='L0':return {n:poses[n] for n in ['low','high']}
 for k,q in read(I/'r1/cameras'/(kind+'-params.json')).items():
  z=q['params'];p[dict(lake26='low',higher30='high')[k]]=np.r_[z[:5],0,z[5]]
 return p
def init(o,rel):
 a=np.r_[o[:6],rel[5],rel[7:9]]
 b=pair(a,rel,o[6]);return a,b
def solve_abs(kind='rightCrop',lake='L0',hyp='both',verbose=False):
 rel=np.array(read(A/'relative-fixed.json')[kind]['rel'])
 lk=posesfor(lake)
 # Choose the scale and world orientation of the moving camera by the summit.
 def fun(x,report=False):
  a,b=init(x,rel);T=x[7:10];u,v=extra[1];Z,Td=x[10:12];out={}
  for n,p,xy in zip([n1,n2],[a,b],[u,v]):
   out[n]=(pixel(n,p,station)-marks[n])/[[9,14],[10,16],[19,18]]
   out[n+' axis']=(pixel(n,p,T)-xy)/[5,10]
   out[n+' drum']=(pixel(n,p,[*T[:2],Z])-extra[0,int(n==n2)])/[12,14]
   depth=(station[0]-p[:3])@axes(p)[2]
   out[n+' tower width']=np.array([(focal(n,p)*16.85/depth-(167 if n==n1 else 171))/13.])
   out[n+' drum width']=np.array([(focal(n,p)*Td/((T-p[:3])@axes(p)[2])-(373 if n==n1 else 399))/13.])
  if hyp in ['both','lake','rim']:
   for j,(n,p) in enumerate(lk.items()):
    out[n]=(pixel(n,p,T)-pairs['S04'][j])/[45,45]
    out[n+' rim']=(pixel(n,p,[*T[:2],Z])-[[3546,1010],[3544,547]][j])/[40,44]
    out[n+' width']=np.array([(focal(n,p)*Td/((T-p[:3])@axes(p)[2])-[284,218][j])/16.])
  if hyp in ['both','needle']:out['n']=(T-[-21.83,160.65,130.55])/[4,5,4]
  # Camera-wide roll and pitch from physical edges, parallax scale constrained by upper and lower depth.
  out['vertical']=(np.r_[a[4:6],b[4:6]]-[1.4,0,.27,0])/[1.15,.23,1.15,.26]
  out['heights']=np.array([(a[2]-96)/18,(a[1]-242)/50])
  if report:
   for k,q in out.items(): print(k, np.round(q,2).ravel())
  return np.hstack([q.ravel() for q in out.values()])
 r=least_squares(fun,[-19,244,95.6,174,2,0,6.34,-21.83,160.65,130.55,115,16])
 if verbose:fun(r.x,True)
 a,b=init(r.x,rel)
 p,g,d1,d2=tri(n1,a,n2,b,extra[:,0],extra[:,1])
 if verbose:
  for k,x,h in zip(extra_ids,p,g):
   print(k,x.round(1),round(h,2),'winter',uv('winter',x).round(), 'high',uv('high',x).round())
 print(f'{kind:<10s} {lake:<8s} {hyp:<8s}',np.sqrt(2*r.cost).round(2),r.x.round(2).tolist())
 return dict(left=a,right=b,top=r.x[7:10],rim=r.x[10],diameter=r.x[11],gap=r.x[6],triangulated=dict(zip(extra_ids,p)),res=r.fun)
if __name__=='__main__':
 local();out={}
 for lk in ['L0','shore','shore_no_lines']:
  for kind in ['height','rightCrop','offset','leftCrop']:
   for h in (['free','needle','lake','both'] if lk=='L0' else ['lake']):
    out[lk+'-'+kind+'-'+h]=solve_abs(kind,lk,h,kind=='rightCrop' and lk=='shore')
 dump(A/'night-models.json',out)
