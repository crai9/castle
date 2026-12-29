"""Independent reopened-solid audit, centre-to-centre. No point samples substitute for a volume test."""
from site4 import *
from keys4 import code
from path4 import IV,NT,sw
from curve4 import Z,D,piers
from section4 import Region
import sys,math
def xyzt(p,z):return np.c_[p,np.full(len(p),z)]
def route(g):
 d=Region(g,[-33,110,77],[25,168,110])
 mid=sw.C
 path=np.concatenate((np.linspace(IV,mid[0],220,endpoint=False),mid,np.linspace(mid[-1],NT,400)[1:]))
 line=xyzt(path,Z)
 length=np.linalg.norm(np.diff(path,axis=0),axis=1)
 normal=np.gradient(path,axis=0)[:,::-1]*[-1,1]
 normal/=np.linalg.norm(normal,axis=1)[:,None]
 record=dict(distance_m=float(length.sum()),curved_m=float(sw.L),max_spacing_m=float(length.max()))
 for k,w,q in [('portal',.78,line),('body',1.50,xyzt(mid[20:-20],Z))]:
  j,n=d.sweep(q,w,.005,2.60)
  record[k]=dict(full_width_m=2*w,clearance_m=2.6,swept_prisms=len(q)-1,blocked={str(a):c for a,c in Counter(n).items()})
  assert not len(j),record[k]
 maxjump=0.;minhead=1.e5;locations=Counter()
 for width in [0,.39,-.39,.78,-.78]:
  a=xyzt(path+normal*width,0.)
  heights,actors=d.vertical(a,Z+.277,Z-1.5,walkable=True)
  maxjump=max(maxjump,float(abs(heights-Z).max()))
  head,actors2=d.vertical(a,Z+.012,Z+10.0)
  mask=np.isfinite(head)
  minhead=min(minhead,float((head[mask]-Z).min()))
  locations+=Counter(actors)
 record.update(samples=len(path)*5,max_step_m=maxjump,headroom_m=minhead,parts={str(k):v for k,v in locations.items()})
 print('Passage',len(line),record['distance_m'],maxjump,minhead,flush=True)
 assert maxjump<.004 and minhead>=2.60,record
 return record
def contact(g):
 r=Region(g,[-45,37,0],[64,172,78],lambda k:code(k,'Q')=='TR')
 pts=[]
 for c in piers:
  xy=sw.pos(*[j.ravel()for j in np.meshgrid(np.linspace(c-.84,c+.84,13),np.linspace(-D,D,38))])
  sub=xyzt(xy,0.)
  h,n=r.vertical(sub,75.,20.)
  pts.append(dict(xy=sw.pos(c),s=c,foot_z=54.8,min_embed_m=float(np.min(h)-54.8),max_embed_m=float(np.max(h)-54.8),points=len(sub),surfaces=dict(Counter(n))))
 print('Pier beds',[round(a['min_embed_m'],3)for a in pts],flush=True)
 assert all(p['min_embed_m']>0 for p in pts),pts
 return pts
def inspect(g,m):
 r={}
 pins={'wide':[(1206,878),(1352,1044)],'ivyring':[(837,923),(2723,635)],'ivynear':[(579,639),(2371,363)],'autumn':[(828,483)],'winter':[(3991,17)],'below':[]}
 for n,v in pins.items():
  z,d=cast(g,n,width=dims(n)[0])
  names=np.r_[g['names'],np.array(['sky'])]
  keys=np.asarray([code(t,m) or '··'for t in names])
  owners=keys[z];leg=[]
  for k in ['IV','IG','HG','NT','HL','CR','CB','WT','RK']:
   y,x=np.nonzero(owners==k)
   if len(y):leg.append(dict(part=k,visible=len(y),bounds=[int(x.min()),int(y.min()),int(x.max()),int(y.max())],tip=[float(np.mean(x[y==y.min()])),int(y.min())]))
  r[n]=dict(parts=leg,observations=[dict(x=x,y=y,mesh=str(names[z[y,x]]),part=str(owners[y,x]),depth_m=float(d[y,x]))for x,y in v])
  if n=='below':
   for base in ['J','Q']:
    ids,_=cast(geometry(base),n,width=dims(n)[0]);mask=(ids[:190]<0)&(z[:190]>=0)
    r[n][base]=dict(lost_sky=dict(Counter(names[z[:190][mask]])),restored_sky=int(np.sum((ids[:190]>=0)&(z[:190]<0))))
   r[n]['bridge_clear']=int(np.sum(z[140:190,1005:1042]<0))
  print(n,'High lantern',[(a['visible'],a['tip'])for a in leg if a['part']=='HL'],flush=True)
 return r
def check(m):
 d=N/m
 for grey in [True,False]:
  g=geometry(m,grey);out=dict(path=route(g),contacts=contact(g))
  assert not any('R3_Watch_' in s or 'R3_WestLantern' in s for s in g['names'])
  if not grey:out['projections']=inspect(g,m)
  save(d/('layout-joins.json'if grey else 'after/assay.json'),out)
if __name__=='__main__':
 for m in sys.argv[1:]:check(m)
