"""Fit the missing wall lantern against the two night frames, then test the blue gap.
Keep the vertex scale and the independently measured near and far buildings fixed.
The camera experiment is deliberately allowed to fail."""
from night12 import *
from pair3 import F,rel,err
from solve3 import span
from scipy.optimize import least_squares
night=['wide','close']
orig=np.stack([TEST[n]for n in night])
core=read(V/'fit/anchors.json')
lamp3=lane.lights10()[2:7]
paired={
 'merlon':[[2303,1026],[2364,1035]],'spire':[[2084,736],[2143,723]],
 'windows':[[2220,1086],[2280,1090]],'beacon':[[2321,1225],[2378,1242]]}
def obs(n):
 tag=core[n]['Gate11']
 keys=[k for k in tag if k not in ('Round pinnacle','S01 check')]
 xyz=np.array([tag[k]['xyz'] for k in keys])
 pix=np.array([tag[k]['target'] for k in keys])
 scale=np.array([[20.,32.] if k in ('Tall shaft','Upper bridge parapet')else [16.,18.] if k in ('range','S05')else [12.,10.]if k not in ('S04',)else [5.,6.]for k in keys])
 return keys,xyz,pix,scale
known={n:obs(n)for n in night}
def probe12(wt=1.,drift=1.,scale=1.,mode=1,report=True,lk=cam0):
 aa,bb,groups,held=features()
 weights=np.array([np.sqrt(35./max(35,np.sum(groups==g)))for g in groups])
 valid=(~held)&(np.abs(err(F(rel(*orig)),aa,bb))<3.)
 # Physically adjacent camera centres, similar aspect, shared lenses, no arbitrary shifts of individual layers.
 s0=np.array([6.1,12.,5.,4.,2.,.44,2.34,175.,178.])
 stem=np.r_[orig.flatten(),[-70.97,89.07,78.1]]
 sd=np.r_[s0,s0,[8.,12.,4.]]
 def evaluate(v,detail=False):
  x=stem+sd*v;cams=x[:18].reshape((2,9));tower=x[18:]
  q={};terms=[v[:18]*drift*.63,v[-3:]*.18]
  # The relative motion is determined from balanced tracks without the suspect wall.
  ee=err(F(rel(*cams)),aa,bb)
  terms.append(weights[valid]*ee[valid]/1.98)
  g=cams[1]-cams[0]
  terms.append((g[5:]-[.05,-.036,-3.,0.])/[.18,.036,9.,7.])
  for n,j,c in zip(night,range(2),cams):
   keys,X,Y,S=known[n]
   u=pixel(n,c,X)-Y
   lens=pixel(n,c,lamp3)-pixel(n,orig[j],lamp3)
   sizes=np.array([span(n,c,G['S04']-[0.,0.,18.156],17.764),span(n,c,grand,16.8)])
   terms.extend([(u/S*scale).ravel(),(lens*[.133,.128]*scale).ravel(),(sizes-[[373,167],[399,171]][j])/[11.,13.]])
   v0=pixel(n,c,tower)-paired['merlon'][j];terms.append(v0/[4.,4.])
   q[n]=dict(errors=dict(zip(keys,u)),sizes=sizes,lamp=lens,tower_offset=v0)
  pk={}
  for n,xmin,xmax,ymin in [('low',3461.,3970.,1050.),('high',3439.,3910.,655.)]:
   X,Y=pixel(n,lk[n],tower)
   cost=np.array([min(0.,X-xmin+np.clip(Y-ymin,0.,310.)*.218),min(0.,Y-ymin),max(0.,X-xmax)])
   if mode==2:cost[1]=min(Y-(1585. if n=='low'else 862.),0.);cost[0]=0.
   if mode==3:cost[1]=min(Y-(1497. if n=='low'else 690.),0.)
   terms.append(cost*wt/20.)
   pk[n]=np.array([X,Y])
  if not detail:return np.concatenate([a.ravel() for a in terms])
  a,b=cams
  rr={'position':tower,'gate':pk,'poses':cams,'fit':q,'hold':np.median(abs(ee[held])),'train':np.median(abs(ee[valid])),'cost':np.linalg.norm(np.concatenate([a.ravel() for a in terms][:-2]))}
  for k,(u,z)in paired.items():rr[k]=tri('wide',a,'close',b,u,z)[0]
  return rr
 res=least_squares(evaluate,np.zeros(len(stem)),max_nfev=94,loss='soft_l1',f_scale=2.)
 r=evaluate(res.x,True)
 if report:
  print(mode,wt,drift,scale,round(r['cost'],2),round(r['hold'],2),r['position'].round(2).tolist(),r['gate']['low'].round().astype(int).tolist(),r['gate']['high'].round().astype(int).tolist(),r['poses'][0].round(2).tolist(),round(np.linalg.norm(r['fit']['wide']['lamp'])/5**.5,2),flush=True)
 return r
if __name__=='__main__':
 d={}
 for mode in [1,2,3]:
  for w,prior,c in [(0.,1.,1.),(1.,1.,1.),(3.,1.,1.),(6.,.49,.65),(16.,.28,.44)]:
   d[f'{mode}.{w}']=probe12(w,prior,c,mode)
   dump(study12/'orbit.json',d)
