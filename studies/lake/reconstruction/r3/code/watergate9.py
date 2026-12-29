"""Store two test lenses independently, for the shore. Keep existing locks available side-by-side."""
from water9 import *
import solid7 as ss,covers7 as cc
from view9 import e,f
gate={a+'water':np.array(read(coast/'sweep9.json')[a]['fixed']['camera'])for a in ['low','high']}
def camera(key,w):
 if key in gate:return frustum(namebase[key],gate[key],None,w)
 return cam5(key,w)
def install():
 namebase.update(lowwater='low',highwater='high')
 names5.update(lowwater='Low lake · shore fit',highwater='Upper lake · shore fit')
 ss.cam5=cc.cam5=camera
def methods(folder):
 install();keys=list(gate)
 for kind in ['solid','grey']:drawset(folder,kind,keys)
 # Don't replace a previous full set of visibility records with a two-lens test.
 target=R/folder/'after/canopy-masks.json'
 old_dump=cc.dump
 cc.dump=lambda p,q:old_dump(p.with_name('canopy-9.json'),q)
 cc.fore(folder,keys)
 cc.dump=old_dump
def record9(folders):
 data={};rows=[];err=[];marks=read(V/'fit/anchors.json')
 for folder in folders:
  g=shoregeom(detail(folder));r={}
  for key in ['lake26','higher30','low','high','lowwater','highwater']:
   n=namebase.get(key,key)
   p=gate[key]if key in gate else poses[n]if key in locked else TEST[n]
   w,m,t=shorecast(g,n,p,div=1.76)
   a=marks[n][folder];e=stats9(a,n,p)
   lm=lampmiss(n,p) if (R/folder/'jetty.json').is_file() else None
   position=float(np.mean(np.linalg.norm(lm,axis=1)))if lm is not None else None
   e0=np.sqrt(np.mean((e*e).sum(1)))
   r[key]=dict(terrain_water=w,terrain_crest=m,marks=e0,count=len(e),lights=lm,lightMean=position,camera=p,original=n)
   rows.append([folder,key,w['mean'],w['median'],w['maximum'],m['mean'],m['maximum'],len(e),e0,position])
   for label,o in [('water',w),('ridge',m)]:
    for (x,y),j,v,h,z in zip(o['obs'],o['group'],o['model'],o['delta'],o['depth']):
     err.append([folder,n,key,label,j,x,y,v,h,z])
  data[folder]=r
  print(folder,[(k,*np.round([v['marks'],v['terrain_water']['mean'],v['terrain_crest']['mean']]).astype(int).tolist())for k,v in r.items()],flush=True)
 dump(V/'fit/coast9.json',data)
 table(V/'fit/coast9.csv','scene,gate,waterMAE,waterMedian,waterMax,ridgeMAE,ridgeMax,common,pointRMS,lightsMean',rows)
 table(V/'fit/coast9-raw.csv','scene,frame,gate,kind,sector,u,original,projected,error,depth',err)
if __name__=='__main__':
 install()
 seq=ss.sets
 if sys.argv[1]=='fit':record9(seq)
 else:
  for folder in seq:methods(folder)
