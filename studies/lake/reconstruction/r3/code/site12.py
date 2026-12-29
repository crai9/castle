from channel12 import *
import bastion12 as post12
from orbit12 import paired
from night12 import survey as nscan
from read8 import counts
from functools import lru_cache
sites12={
 'Stereo':[-70.85,89.4,78.065,4.05,-7.45],
 'North':[-68.01,81.15,77.8,4.11,5.43],
 'Garden':[-66.52,76.43,77.39,4.12,18.62],
 'South':[-65.55,75.32,76.78,3.958,18.62],
 'West':[-67.9,75.64,77.62,4.04,16.],
 'Merge':[-64.76,76.53,76.59,4.154,17.16]}
orbits=read(study12/'orbit.json')
camp=[TEST,{n:np.array(orbits['1.1.0']['poses'][j])for j,n in enumerate(['wide','close'])},{n:np.array(orbits['1.3.0']['poses'][j])for j,n in enumerate(['wide','close'])}]
def cameraSet12():
 a=read(study12/'channel.json')
 return {n:np.array(a[n]['0_1']['c'])for n in lake}
@lru_cache(32)
def framed(n,j):
 p=(camp[j]if n in ['wide','close'] else [TEST,cameraSet12(),poses][j])[n]
 g=detail('Gate11')
 wc=1780 if n in lake else 1333
 m,w,h=frustum(n,p,None,wc)
 l,z=raster_faces(g,m,w,h)
 return p,g,np.r_[g['ids'],-1][l],z,m,w,h
def occl(b,n,j,details=False):
 p,g,l,z,m,w,h=framed(n,j)
 f,d=raster_faces(b,m,w,h);sl=(f>=0)&((l==-1)|(d>z+.00000001))
 names=np.r_[g['names'],np.array(['Sky'])]
 hist=Counter(names[l[sl]].tolist())
 h0=dict(hist.most_common(5))
 ret=dict(visible=sl.sum(),sky=hist.get('Sky',0),replaces=h0)
 if details:
  y,x=np.nonzero(sl)
  if len(y):ret['bounds']=np.rint(np.r_[x.min(),y.min(),x.max(),y.max()]*size[n][0]/w)
 return ret
def bearing(t,site,debug=False):
 soil=Field(t,bed)
 anch=[]
 for k in ['R3_GardenWard_Foot','R3_GardenWard_Batter','R3_GardenLoggia_SpringPier']:
  v=t['v'][indices(t,k)];v=v[np.abs(v[:,2]-v[:,2].min())<.002]
  d=soil(v)-v[:,2];anch.append(d.min())
 p=post12.path(site);q=np.vstack([p+np.array([0.,a,0.])for a in [-.97,0.,.97]])
 i=t['v'][t['f'],2]
 f=(i.max(1)>64.85)&(i.min(1)<68.18)
 h,v,de=Field({**t,'f':t['f'][f],'ids':t['ids'][f]})(q,True);bad=abs(h-q[:,2])>.006
 if debug:print('soil',np.round(anch,2),'walk',int(bad.sum()),'hits',Counter(v[bad]),np.c_[q[bad],h[bad]][:2].round(1))
 return dict(soil=anch,actual=h,keys=v,bad=bad.sum(),points=q)
def perform12(s,label,pics=True):
 b=post12.build(s).model();t=combine(detail('Gate11'),b)
 e=bearing(t,s,True)
 out={}
 for n in ['low','high','wide','close','below','above','winter','autumn']:
  out[n]={}
  for j in (range(3) if n in ['low','high','wide','close']else range(1)):
   u=occl(b,n,j,True)
   if n in ['wide','close']:
    u['beacon']=pixel(n,camp[j][n],s[:3])-paired['merlon'][int(n=='close')]
   out[n][j]=u
 print(label,'sky',[(k,[int(v['sky'])for v in out[k].values()])for k in ['low','high','above','below','winter','autumn']],'offset',np.rint([v['beacon']for v in out['wide'].values()]).astype(int).tolist(),flush=True)
 if pics:
  for n,j,box in [('wide',1,[1931,702,2580,1460]),('low',1,[2900,613,3952,1930]),('high',1,[3116,336,3910,1366])]:
   p=framed(n,j)[0];diag(t,'post'+label,n,p=p,w=600,box=box)
 return dict(site=s,occ=out,checks=e)
if __name__=='__main__':
 d={}
 for k,s in sites12.items():
  d[k]=perform12(s,k)
  dump(study12/'ward12.json',d)
