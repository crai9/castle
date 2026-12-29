"""Triangulate independent held features against actual surfaces. Neither training nor counting hundreds
of drum texture corners as independent placements. Report parallax transfer separately from epipolar miss."""
from terrace12 import *
npath=I/'investigations'
def features():
 with (npath/'night-matches.csv').open()as f:r=list(csv.DictReader(f))
 uv=np.array([[float(x[k])for k in ('x','y','u','v')] for x in r])
 return uv[:,:2],uv[:,2:],np.array([x['group']for x in r]),np.array([x['role']=='withheld'for x in r])
def depthat(g,n,p,pts):
 m,w,h=frustum(n,p)
 ids,z=raster_faces(g,m,w,h)
 x,y=pts.astype(int).T
 zz=z[y,x]
 names=np.r_[g['names'],np.array(['Sky'])]
 lab=np.r_[g['ids'],-1][ids[y,x]]
 q=p[:3]+rays(n,p,pts,False)/np.maximum(1e-9,zz[:,None])
 return np.where((zz>0.)[:,None],q,np.nan),names[lab]
def survey(g,cams,key,show=True):
 a,b,grp,test=features()
 p,q=np.array(cams['wide']),np.array(cams['close'])
 pts,gap,t0,t1=tri('wide',p,'close',q,a,b)
 a1=pixel('wide',p,pts)-a;b1=pixel('close',q,pts)-b
 miss=np.sqrt((a1*a1+b1*b1).sum(1))
 surf0,k0=depthat(g,'wide',p,a);surf1,k1=depthat(g,'close',q,b)
 other0=pixel('wide',p,surf1)-a;other1=pixel('close',q,surf0)-b
 err=np.sqrt(((other0**2+other1**2)*.5).sum(1))
 off=np.linalg.norm(pts-p[:3],axis=1)-np.linalg.norm(surf0-p[:3],axis=1)
 rows=[];out={}
 for label in ['all','test']+sorted(set(grp)):
  chosen=np.ones(len(a),bool)if label=='all'else test if label=='test'else grp==label
  use=chosen&(miss<3.)&(t0>0)&(t1>0)&np.isfinite(err)
  if not use.any():continue
  out[label]=dict(observed=int(chosen.sum()),epiMedian=np.median(miss[chosen]),epi2=int((chosen&(miss<=2.)).sum()),frontHits=int(use.sum()),transfer=np.median(err[use]),depth=np.median(off[use]),spread=np.nanmedian(abs(off[use])),parts=dict(Counter(k0[use].tolist()).most_common(10)))
  if show:
   e=out[label]
   print(key,label,e['observed'],round(e['epiMedian'],2),e['epi2'],e['frontHits'],round(e['transfer'],2),round(e['depth'],2),round(e['spread'],2),next(iter(e['parts'])),flush=True)
 for i in range(len(a)):
  rows.append([grp[i],int(test[i]),*a[i],*b[i],*pts[i],miss[i],gap[i],k0[i],k1[i],off[i],err[i]])
 table(study12/('night-'+key+'.csv'),'group,held,x1,y1,x2,y2,X,Y,Z,epipolar_px,ray_gap_m,wide,close,depth_error_m,transfer_px',rows)
 return out
def marks(cams,tag='Gate11'):
 r={}
 for n in ['wide','close']:
  a=read(V/'fit/anchors.json')[n][tag]
  r[n]={k:np.linalg.norm(pixel(n,np.array(cams[n]),v['xyz'])-v['target'])for k,v in a.items()}
  r[n]['lights']=np.linalg.norm(pixel(n,np.array(cams[n]),lane.lights10()[2:7])-pixel(n,TEST[n],lane.lights10()[2:7]),axis=1)
 return r
if __name__=='__main__':
 g=detail('Gate11')
 d={}
 for k,r in read(npath/'night-cameras.json').items():
  d[k]=dict(surfaces=survey(g,r,k,k!='raw'),marks=marks(r))
  for n in ('wide','close'):print(k,n,'lamp drift',d[k]['marks'][n]['lights'].round(1).tolist(),'landmarks',np.median(list(d[k]['marks'][n].values())[:-1]).round(1))
 dump(study12/'night-depth.json',d)
