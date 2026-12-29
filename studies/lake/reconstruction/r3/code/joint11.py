"""Revisit bell and watch, including protected lawn silhouette, lake slopes, pier and original upper controls.
One transformation of each tower across all six directions. No image deformation."""
from picks10 import *
import bundle10 as old10
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
study=A/'eleven';study.mkdir(exist_ok=True)
def rep(n,d):
 r=old10.delta(n,np.r_[d[:8],0.,0.,d[9],d[8],d[10:13]])
 k,x,y=raw[n]
 return pixel(n,TEST[n]if n in ['below','winter']else d[13+9*frames.index(n):22+9*frames.index(n)],r)-y
frames=['low','high','autumn','ivy']
def matrixobs(n):
 k,x,y=raw[n]
 G=np.zeros((len(k),3,13))
 for i,key in enumerate(k):
  if key.startswith('Keep '):G[i,2,9]=1
  if key.startswith(('Hall','Lantern')):G[i,2,8]=1
  if key=='Watch':G[i,:,10:13]=np.eye(3)
  if key in ('Drum tip','Round pinnacle'):G[i,2,0]=1
  if key in ('Bell tip','Belfry tip'):G[i,:,1:4]=np.eye(3);G[i,2,4]=1
  if key in ('Dial','North dial','Clock north','Clock south'):G[i,:,1:4]=np.eye(3)
  if key.startswith('East '):G[i,:,5:8]=np.eye(3)
 x=x.copy()
 if 'Watch'in k:x[k.index('Watch')]=0.
 return k,x,y,G
cams=['below','winter',*frames]
obs={n:matrixobs(n)for n in cams}
def state(p):
 return {**{n:TEST[n]for n in cams[:2]},**{n:p[13+i*9:22+i*9]for i,n in enumerate(frames)}}
def queries(d,C):
 q={}
 for n,(k,x,y,G)in obs.items():
  w=x+G@d
  q[n]=pixel(n,C[n],w)-y
 return q
def array(q):
 return np.concatenate([np.array(g).ravel()for g in q])
v0,r0,ed0,cir0=project(eye,shape,8)
orig_v=pixel('ivy',eye,v0);orig_cir=pixel('ivy',eye,cir0[::9])
def optic(p):
 return (pixel('ivy',p,v0)-orig_v)/[5.3,6.3],(pixel('ivy',p,cir0[::9])-orig_cir)/[11.,9.]
# full reserve at 64.1, leading edge to old socket. Weight physical limits separately.
def limit(d,kind):
 dx,dy,dial,roof=d[1:5];x,y,h=d[10:13]
 pos=np.array([65.,16.])+d[1:3]
 dist=np.linalg.norm(np.maximum(abs(pos-[65.,11.1])-2.699,0.))
 top=132.29+dial+roof
 return 14.5*np.maximum(0,[dist-14.84,dy+15.45,-23.2-dy,abs(dx)-8.42,118.31-top,top-126.84,92.74-(103+dial),103+dial-101.8,abs(d[0]+9.)-6.45,abs(d[5])-6.88,d[6]-15.15,abs(d[7])-5.22])
watch0={'shaft':[36.26,-2.38,94.34],'wing':[50.84,8.21,102.36],'far':[74.2,27.88,110.76]}
def solve(kind='shaft',target='fair',east='fit',step=1.,light=1.,fix=None,speed=1.,verbose=False):
 base=np.r_[-9.2,-5.21,-19.3,-9.,-3.66,1.62,6.16,-1.6,0.,0.,watch0[kind]]
 sd=np.r_[4.,2.36,3.8,3.5,4.28,3.51,8.07,2.8,.03,.43,[2.7,3.5,4.7]if kind!='wing'else[5.0,4.6,4.1]]
 if east=='lock':base[5:10]=0;sd[5:10]=1.e-5
 if fix is not None:base=fix.copy();sd=np.full(len(base),.000001)
 start=np.r_[base,cam0['low'],cam0['high'],TEST['autumn'],eye]
 std=np.r_[sd,[19.,26.,.57,4.8,4.6,.77,2.21,440.,330.],[33.,35.,7.,4.8,4.6,.87,2.91,440.,330.],[20.,34.,.37,6.,1.74,.37,4.85,182.,99.],[2.,1.6,1.8,5.1,1.9,.42,1.61,129.,124.]]
 weights={};a0={'fair':1.,'lake':.53,'guard':1.65}[target]
 for n in cams:
  row=[]
  for j in obs[n][0]:
   if n=='below':s=[4.,5.]if not j.startswith('East')else[9,14]
   elif n=='winter':s=[88.,100.]
   elif n=='ivy':s=[27.,26.]if j not in ('Rear arch','Upper bridge parapet')else[12.,14.]
   elif n=='autumn':s=[33.,33.]if j=='Watch'else [12.,11.]
   else:s=[43.,47.]if not j.startswith(('S0','Field'))else [24.,27.]
   row.append(s)
  weights[n]=np.array(row)/(a0 if n in ('below','winter')else 1.)
 def loss(v,summary=False):
  q=start+v*std;d=q[:13];C=state(q);e=queries(d,C)
  terms=[e[n]/weights[n]for n in cams]+[v*step,limit(d,kind)]
  # The top of the small tower must be behind an existing skyline element except in the free 'wing' test.
  mid=np.array([65.,16.])+d[1:3]
  p=TEST['below']
  top=pixel('below',p,np.r_[mid,103.+d[3]])
  wx,wy=pixel('below',p,d[10:13])
  watch_error=wx-({'shaft':1100.3,'wing':wx,'far':top[0]}[kind])
  terms.extend([[watch_error/(8.3 if kind=='shaft'else 10.),max(0,abs(watch_error)-(15 if kind=='shaft'else 8))*.31],[(top[0]-1252.)/6.,(top[1]-102.)/11.]])
  for n in ['low','high']:
   p=C[n];lo=n=='low'
   edge=lampmiss(n,p)[[0,-1]]
   terms.extend([slope(n,p)*1.14,(edge/[59.,19.])*light,waterloss(n,p)*light,
    [max(.32 if lo else 7.,p[2])-p[2],max(0,p[2]-(3.8 if lo else 42.)),max(0.,abs(p[7])-1041.)/86.,max(0.,abs(p[8])-624.)/85.]])
  terms.extend(optic(C['ivy']))
  terms.extend([[max(0,.417-C['autumn'][2])*15.,max(0,abs(C['autumn'][5])-.514)*14.]])
  if summary:
   r={n:dict(zip(obs[n][0],e[n])) for n in cams}
   out=dict(variables=d,cameras=C,cost=np.linalg.norm(array(terms)),residual=r)
   out['rms']={n:np.sqrt(np.mean(np.sum(e[n]**2,axis=1)))for n in cams}
   out['ring']=np.sqrt(np.mean((optic(C['ivy'])[0]*[5.3,6.3])**2)*2)
   out['lamps']={n:np.linalg.norm(lampmiss(n,C[n]),axis=1).mean() for n in cam0}
   out['shore']={n:np.mean(abs(waterloss(n,C[n])))*(22 if n=='low'else 56)for n in cam0}
   out['limit']=limit(d,kind)
   if verbose:
    print(kind,target,east,'cost',round(out['cost'],2),'rms',np.rint(list(out['rms'].values())).astype(int).tolist(),'ring',round(out['ring'],2),'wet',np.rint(list(out['shore'].values())).astype(int).tolist(),'vars',d.round(2).tolist(),flush=True)
   return out
  return array(terms)
 opt=least_squares(loss,np.zeros(len(std)),loss='soft_l1',f_scale=2.,max_nfev=int(56*speed),ftol=1.5e-7,xtol=3.e-8)
 return loss(opt.x,True)
if __name__=='__main__':
 data={}
 for k in ['shaft','wing','far']:
  for a,b in [('fair','fit'),('fair','lock'),('lake','fit'),('guard','fit')]:
   key=k+'_'+a+'_'+b
   data[key]=solve(k,a,b,verbose=True)
   dump(study/'joint11.json',data)
