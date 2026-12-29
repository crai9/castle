"""Blind contour picks and their metric consistency. Silhouette tangent and base samples are weak evidence."""
from valley13 import *
import csv
def marks13():
 a={}
 with open(E13/'architecture2/landmarks.csv')as f:
  for u in csv.DictReader(f):
   v=u['view'];k=u['id']+'/'+u['landmark']
   if k not in a:a[k]={}
   if v in a[k]:continue
   a[k][v]=([int(u['x']),int(u['y'])],float(u['reading_px']),u['identity'])
 return a
catalog13=marks13()
orig13=dict(L='low',H='high',N='wide',C='close',U='up',W='winter',A='autumn',I='ivy',T='above',B='below')
def paired(views='LH',kind='observed'):
 def allow(g):
  return all(s in g and (not kind or g[s][2]==kind)for s in views)
 keys=[k for k,g in catalog13.items()if allow(g)]
 u=np.array([[catalog13[t][v][0]for t in keys]for v in views],float)
 sigma=np.array([[catalog13[t][v][1]for t in keys]for v in views],float)
 return keys,u,sigma
def sam(a,pa,b,pb,u,v):
 s=rays(a,pa,u,False);t=rays(b,pb,v,False);d=pa[:3]-pb[:3]
 j=np.cross(s,d);k=np.cross(t,d)
 return (j*t).sum(-1)/np.hypot(np.linalg.norm(j@axes(pb)[:2].T,axis=-1)/focal(b,pb),np.linalg.norm(k@axes(pa)[:2].T,axis=-1)/focal(a,pa))
def fitkey(k):
 return k.split('/')[-1] not in ['left','right','foot','base','baseVisible','footVisible','sill','step','low','edge','upper','lower','panel','corbels','eL','eR','light','baseR','belt','belt2','belt3','deck','rimL','rimR','end','eave','water']
def lab13(cameras,views='LH',kind='observed'):
 a,b=map(orig13.get,views)
 k,u,sig=paired(views,kind)
 x,y=cameras[a],cameras[b]
 q,g,d,e=tri(a,x,b,y,*u);h=sam(a,x,b,y,*u)
 alike=np.array([fitkey(v)for v in k])
 return k,q,g,h,d,e,u,sig,alike
def rig13(code):
 pv=pivot13()
 return {**TEST,'ivy':eye,**{n:v[code]for n,v in pv.items()}}
def print13(code,cams):
 k,q,g,h,d,e,u,sig,fit=lab13(cams)
 rs=[]
 for tt in ['ALL','D','K','M','E','Q','F','Q0','Q1','D02','K04','Q01','Q08','Q11']:
  ok=np.array([t.startswith(tt)or tt=='ALL' for t in k])
  if not ok.any():continue
  yf=h[ok]
  rs.append('%s:%d/%d'%(tt,np.median(abs(yf)),np.percentile(abs(yf),80)))
 print(code,len(k),int(fit.sum()),np.round(np.median(abs(h[fit])),2),' '.join(rs),flush=True)
 ia=np.array([i for i,t in enumerate(k)if t in ['Q01/window1','Q01/window8','D02/tip','D04/tip','M02/tipL','M02/tipR','K04/tip','K01/belt','E01/dial','E03/tip','Q08/arch','Q11/lamp1','Q11/lamp6']])
 for j in ia:
  t=k[j];v=pixel('autumn',cams['autumn'],q[j]);alt=catalog13[t].get('A')
  print(t,'%.1f'%h[j],*q[j].round(2),'aut',*v.round().astype(int),string(v-alt[0])if alt else '')
 return dict(k=k,q=q,g=g,h=h,d=d,e=e,u=u,sig=sig,mask=fit)
def string(q):return str(np.rint(q).astype(int).tolist())
if __name__=='__main__':
 data={}
 for code in pivot13()['low']:
  data[code]=print13(code,rig13(code))
 dump(A13/'blind.json',data)
