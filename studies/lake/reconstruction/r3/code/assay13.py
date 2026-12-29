"""Assess saved meshes and projections in the same frame, prior to considering architectural edits."""
from recheck12 import *
from basin13 import *
import view13 as views
from water9 import stats9
from scipy.ndimage import label
from src.refinement.run import digest
def water13(g):
 # A metre grid through the connected lake, at least 2 m deep.
 xx=np.arange(-705.,-33.,2.)
 yy=np.arange(0.,2150.,2.)
 b=Field(g,bed);l=Field(g,lambda n:n=='L2_Water')
 deep=[]
 for rows in np.array_split(yy,14):
  q=np.stack(np.meshgrid(xx,rows),axis=-1).reshape(-1,2)
  wl=l(q);soil=b(q)
  deep.append(((wl>-.20)&(wl-soil>=2.)).reshape(len(rows),len(xx)))
 m=np.vstack(deep);blob,k=label(m);code=np.bincount(blob.ravel())[1:].argmax()+1
 widths=(blob==code).sum(1)*2
 r=dict(draft=2.,plan_area_sample_m2=4.,y0=yy[0],y1=yy[-1],imbedded_min_width=widths.min(),median_width=np.median(widths),cells=int(sum(widths)//2),components=int(k),profile=np.c_[yy,widths])
 print('lake component',r['imbedded_min_width'],r['median_width'],r['components'],flush=True)
 assert min(widths)>3
 return r
def plants13(g,folder,tag):
 xp=Field(g,bed);l=Field(g,lambda k:k=='L2_Water')
 rec=read(M/(tag+'-reaches.json'));roots=np.load(M/(tag+'-whole.npz'))
 v=np.load(M/(tag+'-forest.npz'));a=fetch13()
 for k,x,it,il in far13(a):
  d=roots[k][:,3:]
  e=max(np.max(np.abs((v[t+k]if t+k in v else a[t+k])-a[t+k]-d[j]))for t,j in [(TW,it),(TL,il)])
  ground=xp(x+d);cover=ground-x[:,2]-d[:,2]
  r=rec[k];r.update(reopened_min_cover=np.min(cover),max_pair_error=e,flood_count=int(np.sum(ground<l(x+d)+.15)))
  assert r['reopened_min_cover']>.51 and e<.0005 and not r['flood_count'],(k,r)
 print('far rooted',sum(len(roots[k])for k in roots),sum(rec[k]['moved']for k in roots),flush=True)
 return rec
def validate13(folder,seq,terrain=True,full=True):
 if full:validate12(folder,seq,False)
 g=detail(folder);q=detail(folder,True);d=R/folder;tag=read(d/'design.json')['stand']
 m=mountains();bg=shoregeom(combine(g,m));before=detail('Court12B')
 x=check13(select(before,lambda k:k in northern),select(g,lambda k:k in northern))
 assert all(not v['poor']for v in x.values())
 dif={}
 for name in [*northern,'TER_R3_SouthRange']:
  a=g['v'][indices(g,name)];b=q['v'][indices(q,name)]
  dif[name]=abs(a-b).max()
  assert dif[name]<.0002,(name,dif[name])
 detailGroup=select(g,lambda k:k in northern)
 r=dict(mesh=x,vs_layout=dif,snow=grade13(bg,show=True),plants=plants13(g,folder,tag))
 if terrain:
  r.update(draft=water13(bg))
  coverage=banktest13(combine(before,m),combine(g,m))
  assert not any(v['lost']for v in coverage.values())
  r['architecture']=coverage
 # Contact at the old surface and throughout the turn, protected postern, 106 steps and both crossings.
 xy=np.vstack([u for k,u in hb.path8().items()]+[garden])[:,:2]
 a=Field(g,bed)(xy);b=Field(before,bed)(xy)
 r['bank_under_path']=dict(points=len(xy),max_shift=abs(a-b).max())
 assert abs(a-b).max()<.0005
 dump(d/'after/terrain-survey.json',r)
 print('terrain complete',folder,flush=True)
def shoredata13(seq):
 # Measured from physical triangles. Cache by byte identity and pose. Includes secondary mountains.
 views.install10()
 cams=['lake26','higher30','low','high','lowwater','highwater',*views.extra13]
 data=read(V/'fit/coast9.json');marks=read(V/'fit/anchors.json')
 sig=digest(M/'J-mountains.npz')
 rows=[];dots=[]
 for folder in seq:
  g=None
  doc=data.get(folder,{})
  stamp=digest(R/folder/'after/geometry.npz')
  for key in cams:
   n=views.namebase.get(key,key)
   p=views.gate[key] if key in views.gate else poses[n] if key in locked else TEST[n]
   a=doc.get(key)
   if not a or a.get('geometry')!=stamp or not np.allclose(p,a['camera'],atol=.000001) or a.get('ranges')!=sig:
    if g is None:g=combine(shoregeom(detail(folder)),mountains())
    w,m,_=shorecast(g,n,p,div=2.21)
   else:w,m=a['terrain_water'],a['terrain_crest']
   dx=stats9(marks[n][folder],n,p)
   measure=np.mean(np.sum(dx**2,axis=1))**.5
   lm=lampmiss(n,p) if (R/folder/'jetty.json').exists()else None
   d=float(np.mean(np.linalg.norm(lm,axis=1))) if lm is not None else None
   doc[key]=dict(terrain_water=w,terrain_crest=m,marks=measure,count=len(dx),lights=lm,lightMean=d,camera=p,original=n,geometry=stamp,ranges=sig)
   rows.append([folder,key,w['mean'],w['median'],w['maximum'],m['mean'],m['maximum'],len(dx),measure,d])
   for label,o in [('water',w),('ridge',m)]:
    for (x,y),j,h,delta,v in zip(o['obs'],o['group'],o['model'],o['delta'],o['depth']):
     dots.append([folder,n,key,label,j,x,y,h,delta,v])
  data[folder]=doc
  print(folder,[(k,*np.round([u['marks'],u['terrain_water']['mean'],u['terrain_crest']['mean']]).astype(int).tolist())for k,u in doc.items()if k in ['low','high',*views.extra13]],flush=True)
  dump(V/'fit/coast9.json',data)
 table(V/'fit/coast9.csv','scene,gate,waterMAE,waterMedian,waterMax,ridgeMAE,ridgeMax,common,pointRMS,lightsMean',rows)
 table(V/'fit/coast9-raw.csv','scene,frame,gate,kind,sector,u,original,projected,error,depth',dots)
if __name__=='__main__':
 seq=list(read(V/'fit/anchors.json')['low'])
 args=sys.argv[1:]
 if args[0]=='coast':shoredata13(seq)
 else:
  seq+=list(q for q in args if q not in seq)
  validate13(args[-1],seq)
