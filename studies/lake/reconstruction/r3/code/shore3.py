"""Fit the west spur to actual visible sectors in both elevations. Never change geometry by camera."""
from wardset3 import *
from trace import pairs
from spur import turret
from geom3 import diag
from functools import lru_cache
def turrets(p):
 return dict(version='R3',far_fixed=True,towers={n:(*q[:2],q[4]*.5-.55,q[2]-q[3]-(9.5 if n=='S01' else 10.75),q[2]-q[3],q[2]) for n,q in p.items()if n in ['S01','S02']})
def relocation(k,v,grey,mode):
 if k.startswith(('West_S01_','West_S02_')):return turret(v,k,ts),None,k
 return transform(k,v,grey,mode)
cam,p=stations();ts=turrets(p)
@lru_cache(None)
def structural(mode='west',grey=False):
 b=Store(grey);ward(p,b,mode)
 return combine(updated(detail('J',grey),mode,grey,relocation),merged(b,grey).model())
def selectbox(g,x0,x1,y0,y1,z0=-300,z1=300):
 x,y,z=g['v'].T
 valid=(x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)&(z>=z0)&(z<=z1)
 idx=valid[g['f']].any(1);f=g['f'][idx];use=np.zeros(len(x),bool);use[f]=True
 return dict(v=g['v'][use],f=(np.cumsum(use,dtype=np.int32)-1)[f],ids=g['ids'][idx],names=g['names'])
def filtered_trees(key='J',box=(-151,-12,-95,277)):
 src=M/(key+'-trees.npz');fname=M/('planted-'+key+'-'+'_'.join(map(str,box))+'.npz')
 if not fname.exists()or src.stat().st_mtime>fname.stat().st_mtime:
  g=selectbox(dict(np.load(src)),*box)
  np.savez(fname,**g)
 return dict(np.load(fname))
def mountains():return dict(np.load(M/'J-mountains.npz'))
def tower(g):
 return select(g,lambda k:k.startswith(('West_S01_','West_S02_','West_S07_','R3_S04','R3_S05','R3_S06')))
def contour(image):
 ans=np.argmax(image,axis=0);ans[~image.any(0)]=len(image);return ans
boxes={'low':[2340,588,3870,2250],'high':[2630,220,4200,1620],'wide':[2030,789,2796,1545]}
# Foreground skyline excluding mountains. Real edges of trees and flared roofs evaluated separately.
sectors={'low':([2270,2380,2520,2640,2770,2840,2960,3025,3096,3150,3211,3291,3319,3380,3450],[2166,2142,2171,2156,2158,2129,2110,2050,1931,1910,1770,1580,1450,1331,1099]),
'high':([2570,2740,2890,2980,3038,3146,3212,3270,3306,3341,3394,3460],[1512,1470,1466,1449,1452,1465,1435,1325,1205,1120,859,735])}
def report(g,n,c=None,label='',show=False,verbose=False):
 box=boxes[n];x,y,u,v=box;c=cam[n] if c is None else c
 ids,d=crop3(n,c,box,None,g)
 tb=tower(g);i,j=crop3(n,c,box,None,tb)
 gc=np.r_[g['names'],np.array(['sky'])];tc=np.r_[tb['names'],np.array(['sky'])]
 s=np.zeros((len(gc),3),np.uint8)
 out={};obs={}
 for k in ['S01','S02','S04','S05','S06','S07']:
  span=(('R3_' if k in ['S04','S05','S06'] else 'West_')+k+'_')
  m=np.array([q.startswith(span) for q in tc])[i];area=int(m.sum())
  if not area:continue
  hidden=m&(d>j+.00000016)
  hit=gc[ids[hidden]]
  attr,count=np.unique(hit,return_counts=True);sel=np.argsort(-count)
  rates=100.*count/area
  out[k]=round((1-hidden.sum()/area)*100,2)
  obs[k]={str(attr[t]):round(float(rates[t]),2)for t in sel[:5]}
  if verbose:print(k,'visible',out[k],obs[k])
  s[np.array([q.startswith(span)for q in gc])]=[233,186,93] if k=='S01' else [221,124,89] if k=='S02' else [74,153,186]
 if n in sectors:
  a,b=sectors[n];xx=np.arange(x,u);e=np.interp(xx,a,b)
  ignore=np.array([q.startswith(('West_S01_','West_S02_','R3_S04_','R3_S05_','R3_S06_','Rear mountain'))or q=='sky' for q in gc])
  mask=(np.arange(y,v)[:,None]<(e-10)[None,:])&(~ignore[ids])&(xx<a[-1])
  if verbose:
   print('upcut',np.count_nonzero(mask))
   for k in np.argsort(-np.bincount(ids[mask]))[:9]:
    yy,xx0=np.nonzero((ids==k)&mask)
    if not len(yy):continue
    z=1/d[yy,xx0];pts=c[:3]+rays(n,c,np.c_[xx0+x,yy+y],False)*z[:,None]
    print(gc[k],len(yy),min(xx0)+x,max(xx0)+x,np.percentile(pts,[5,50,95],axis=0).round().astype(int).tolist())
  out['too_high']=int(mask.sum())
 if show:
  from PIL import Image,ImageDraw
  outim=np.zeros((v-y,u-x,3),np.uint8)
  for k,q in enumerate(gc):
   if not s[k,0]:s[k]=[75,106,73]if q.startswith(('STUDY_Foliage_','FOL_'))else [179,180,160]if q=='P3_RockHill'else[149,126,99]if q=='TER_MainCliffCampus'else[153,181,208]if q.startswith(('Rear mountain','TER_Distant'))else[160,159,175]
  s[-1]=[227,237,243];outim=s[ids]
  for ax in (0,1):
   m=(ids!=np.roll(ids,1,ax))|(abs(d-np.roll(d,1,ax))>.00002)
   outim[m]=(outim[m]*.75).astype(np.uint8)
  pic=Image.fromarray(outim);pen=ImageDraw.Draw(pic,'RGBA')
  if n in sectors:
   pen.line([(a-x,b-y)for a,b in zip(*sectors[n])],(235,56,80,209),5)
   for k,q in read(I/'r1/measure'/(n+'-trace.json'))['edge'].items():pen.line([(a-x,b-y)for a,b in np.array(q).reshape(-1,2)],(8,73,142,240),4)
   for k,v0 in pairs.items():
    a,b=v0[int(n=='high')];pen.ellipse((a-x-7,b-y-7,a-x+7,b-y+7),outline=(255,252,241,240),width=3)
  pic.thumbnail((870,840));pic.save(R/'pilots'/(label+'-'+n+'.png'))
 return dict(visibility=out,obstruction=obs)
def first():
 t=structural();print('new',len(t['v']))
 for label,scene in [('wobs',t),('wplan',combine(t,filtered_trees(),mountains()))]:
  for n in ['low','high','wide']:
   print(label,n);d=report(scene,n,label=label,show=True,verbose=n!='wide')
if __name__=='__main__':first()
