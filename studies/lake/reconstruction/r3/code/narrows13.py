"""Measure the actual connected water (terrain under rim). Scale the long bend while keeping the near landing."""
from tandem13 import *
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
def slice13(beds):
 z=Field(beds,bed);q=Field(beds,lambda k:k=='L2_Water')
 rows=[]
 xx=np.arange(-1300.,259.,1.)
 for chunk in np.array_split(np.arange(56.,2481.,4.),12):
  pts=np.stack(np.meshgrid(xx,chunk),axis=-1).reshape(-1,2)
  floor=z(pts).reshape(len(chunk),len(xx));wet=q(pts).reshape(len(chunk),len(xx))
  for y,w,h in zip(chunk,wet,floor):
   water=(w>-.2)&(h<w-.01)
   if not water.any():print('dry',y);continue
   dry=np.flatnonzero(np.diff(np.r_[False,water,False]))
   spans=xx[np.minimum(len(xx)-1,dry)].reshape(-1,2)
   widest=max(spans,key=lambda x:x[1]-x[0])
   def ends(m):return xx[m].min(),xx[m].max()
   rows.append([y,*widest,*ends(w>-.2),*ends(h<-.18),len(spans),w[water].max(),np.min(h[water])])
 return np.array(rows)
def edge13():
 file=A13/'cross.csv'
 if not file.exists():
  q=slice13(shoregeom(detail('Court12B')))
  np.savetxt(file,q,fmt='%.3f',delimiter=',')
 return np.loadtxt(file,delimiter=',')
def shape13(code='F1'):
 # adjust generated bearings using measured island stations, in world coordinates
 profiles={
 'F1':[[337,-222,-150],[365,-224,-142],[396,-228,-143],[445,-239,-148],[493,-222,-148],[520,-215,-143],[561,-212,-137],[606,-210,-134],[656,-224,-126],[737,-228,-113],[818,-211,-110],[892,-204,-103],[978,-197,-98],[1033,-186,-92],[1079,-172,-85],[1148,-163,-77],[1264,-151,-64],[1386,-153,-58],[1490,-137,-67],[1574,-185,-83],[1690,-216,-91],[1752,-202,-101],[1853,-222,-142]],
 'F2':[[307,-240,-119],[348,-224,-137],[372,-222,-142],[423,-242,-128],[500,-227,-134],[532,-217,-125],[579,-217,-123],[620,-222,-119],[681,-250,-116],[734,-241,-122],[840,-210,-111],[892,-204,-111],[960,-191,-101],[1010,-183,-91],[1088,-172,-77],[1166,-168,-72],[1220,-152,-71],[1281,-141,-76],[1350,-138,-68],[1460,-138,-79],[1555,-163,-96],[1660,-187,-112],[1747,-224,-121],[1853,-252,-145]],
 'F3':[[308,-241,-124],[345,-221,-130],[372,-222,-135],[416,-249,-134],[478,-255,-132],[542,-213,-129],[603,-212,-128],[652,-219,-127],[710,-242,-120],[796,-231,-115],[881,-207,-109],[945,-197,-103],[990,-183,-95],[1090,-184,-84],[1166,-176,-79],[1278,-164,-72],[1350,-161,-65],[1460,-153,-67],[1555,-176,-89],[1660,-205,-109],[1747,-224,-121],[1853,-252,-145]]
 }
 return np.array(profiles[code],float)
def bend13(ctrl,alpha=1.,lambda_y=11.,end=2010.,sub=tp):
 old=edge13();Y=old[:,0];left,right=[gaussian_filter1d(a,lambda_y/4)for a in old[:,1:3].T]
 low,high=ctrl[0,0],ctrl[-1,0]
 w=geo.ramp(low-18,low+12,Y)*geo.ramp(end,high-108.,Y)*alpha
 intercept=PchipInterpolator(ctrl[:,0],ctrl[:,1:])(np.clip(Y,low,high))
 dx1=(intercept[:,0]-left)*w;dx2=(intercept[:,1]-right)*w
 use=(Y>=low-20)&(Y<=end+4)
 t=deepcopy(sub);t['bend']=dict(enabled=True,controls=ctrl,samples=np.stack([Y,left,right,dx1,dx2],axis=1)[use].tolist())
 return t
def check13(before,next1):
 d=next1['v']-before['v'];results={}
 for k in northern:
  f=before['f'][before['ids']==np.where(before['names']==k)[0][0]];ix=indices(before,k)
  g=np.abs(d[ix]).max(0)
  # signed XY Jacobian of all faces excluding the vertical underside.
  def det(v):
   a,b,c=(a[:,:2]for a in v.transpose(1,0,2));u=b-a;w=c-a
   return u[:,0]*w[:,1]-w[:,0]*u[:,1]
  use=(abs(d[:,0])>.001)[f].any(1)
  f=f[use];e=det(before['v'][f]);y=det(next1['v'][f])
  m=abs(e)>.004
  J=y[m]/e[m]
  v=np.percentile(J,[0,.1,.5,1,50,99.,99.9,100.]) if J.size else np.zeros(8)
  bad=(J<.05)
  results[k]=dict(move=g,J=v,folded=sum(J<0),poor=sum(bad),cases=before['v'][f[m][bad][:6]].round(3))
  print(k,'move',g.round(1),'folds',sum(J<0),'squeeze',v.round(2))
 return results
def run13():
 c=pivot13();s=read(A13/'tandem.json')
 ca={k:v for k,v in c['high'].items()if k in ['H','D1','D4']}
 ca.update({k:np.array(s[k]['study']['high'])for k in ['linked','main']})
 t=shoregeom(detail('Court12B'));samples={}
 for k in ['F1','F2','F3']:
  par=bend13(shape13(k))
  t1=revised(t,par);r=check13(t,t1);wet={}
  for cid,p in ca.items():
   out,hi,_=shorecast(t1,'high',p,div=3.27)
   wet[cid]=dict(shore=out,crest=hi)
   print(k,cid,round(out['mean'],2),round(hi['mean'],2),string(out['delta'][:18]),flush=True)
  samples[k]=dict(controls=par['bend'],squeeze=r,water=wet)
  dump(A13/'far.json',samples)
if __name__=='__main__':run13()
