"""Native landmark errors. Compare the same targets through both sets of cameras.
Use the actual evaluated tips, not the intended control positions. Compare only
shared points across alternatives. Separate inferred additions and extrapolations.
"""
from solid7 import *
import core4 as core, solve3 as sl
from trace import pairs as bankpairs
from space3 import matrix
import sys
out=R/'review'/'fit';out.mkdir(exist_ok=True)
def tip(t,k):
 if k not in t['names']:return None
 v=t['v'][indices(t,k)].astype(float)
 return v[v[:,2]>v[:,2].max()-.002].mean(0)
def probes(t,folder):
 ext=np.zeros(10)if folder=='J'else np.array(read(R/folder/'design.json')['east'])
 objects={'S01':'West_S01_Roof','S02':'West_S02_Roof','S07':'West_S07_Roof',
          'S04':'R3_S04_Finial'if folder!='J'else'P3_HighNeedleCap',
          'S05':'R3_S05_Finial','S06':'R3_S06_Finial','left':'R3_Chimes_Finial',
          'dome':'R3_Rotunda_Finial','mid':'R3_Mid_Finial','range':'R3_Range_Finial',
          'small':'R3_Small_Finial','Observatory':'R3_Observatory_Finial',
          'Watch':'R3_Watch_Finial','Tall shaft':'R3_HighCrown_Tip' if 'R3_HighCrown_Tip'in t['names']else'STR_TallGrandTower',
          'Belfry tip':'Rear_BelfryCrown','Bell tip':'Rear_BelfryCrown','Round pinnacle':'STUDY_Skyline_RoundTower','Drum tip':'STUDY_Skyline_RoundTower'}
 pts={k:tip(t,j) for k,j in objects.items()}
 hips=t['v'][indices(t,'L3_Hips'if folder=='J'else'R3_Field_Hips')].reshape((2,8,3))[:,-4:].mean(1)
 for j,h in enumerate(sorted(hips,key=lambda a:-a[2])):pts['Field %d'%j]=h
 # surveyed world datums from R1 and plate intake. Their thickness/axis is unchanged
 # except for the measured group transform. Include points outside the image.
 rows={}
 def add(n,k,target,world,kind):
  if world is not None and target is not None:rows[n,k]=[np.array(target),np.array(world),kind]
 for n,points in core.obs.items():
  for k,role,w,pix,sigma in points:
   assert role!='west' or k in pts
   add(n,k,pix,pts.get(k,w+core.effect(ext)[core.groups.index(role)]),'tip' if k in pts else 'datum')
 for k,arr in sl.tips.items():
  for n,pix in zip(sl.TW,arr):add(n,k,pix,pts[k],'tip')
 for n,pix in zip(('low','high'),bankpairs['S07']):add(n,'S07',pix,pts['S07'],'tip')
 for n,pix in [('low',[6292,670]),('high',[5602,477]),('autumn',[828,483])]:add(n,'Watch',pix,pts['Watch'],'tip')
 add('up','Observatory',[535,1040],pts['Observatory'],'tip')
 for n,pix in [('wide',[2634,1414]),('close',[2700,1478])]:add(n,'S01 check',pix,pts['S01'],'weak')
 return rows
def calc(n,q,oldcam):
 m=np.array(allmats[old.get(n,n)]) if (old.get(n,n)in locked)and(oldcam or n not in ['low','high']) else matrix(n,poses[n] if oldcam else TEST[n])
 v=m@np.r_[q,1.]
 return size[n]/2*(1+v[:2]/v[3]*[1,-1]),v[3]
def report(names):
 tags=['prior','fit']
 data={k:probes(detail(k),k)for k in names}
 full=set().union(*(set(v)for v in data.values()))
 common=set.intersection(*(set(v)for v in data.values()))
 result={};entries=[];groups={}
 for folder,q in data.items():
  for n,k in sorted(q):
   p,w,role=q[n,k]
   rec=dict(target=p,kind=role,shared=(n,k)in common,xyz=w)
   for tag in tags:
    y,d=calc(n,w,tag=='prior')
    e=float(np.linalg.norm(y-p))
    rec[tag]=dict(xy=y,depth=d,error=e,percent=100*e/size[n][0],in_frame=bool(d>0 and np.all(y>=0)and np.all(y<size[n])))
    entries.append([folder,n,k,role,rec['shared'],tag,*p,*w,*y,*(y-p),d,e,100*e/size[n][0]])
   result.setdefault(n,{}).setdefault(folder,{})[k]=rec
 dump(out/'anchors.json',result)
 table(out/'displacements.csv','scene,frame,name,datum,shared,camera,u,v,X,Y,Z,pixel_x,pixel_y,dx,dy,depth_m,euclidean_px,percent_width',entries)
 rows=[]
 for n,scenes in result.items():
  for mode in ['common','west','other','additions','all']:
   for tag in tags:
    for folder,qs in scenes.items():
     points=[]
     for k,q in qs.items():
      if q['kind']=='weak':continue
      west=k.startswith(('S0','Field'))
      if mode in ('common','west','other') and not q['shared']:continue
      if mode=='west'and not west:continue
      if mode=='other'and west:continue
      if mode=='additions'and q['shared']:continue
      points.append(q[tag])
     if not points:continue
     err=np.array([t['error']for t in points])
     stats=dict(count=len(err),median=np.median(err),p90=np.percentile(err,90),mean=err.mean(),rms=np.sqrt(np.mean(err**2)),within2=sum(t['percent']<2 for t in points),in_frame=sum(t['in_frame']for t in points))
     groups.setdefault(n,{}).setdefault(mode,{}).setdefault(tag,{})[folder]=stats
     rows.append([n,mode,tag,folder,*stats.values()])
 dump(out/'stats.json',groups)
 table(out/'stats.csv','frame,set,camera,scene,count,median_px,p90_px,mean_px,rms_px,within_2pct_width,in_frame',rows)
 for n,g in groups.items():
  for mode in ['common','west','other','additions']:
   if mode not in g or (mode in ['west','other']and n not in ['low','high']):continue
   print(n,mode,'prior J, J, B, C, D… ', '  '.join('%d/%d/%d'%(s['count'],s['median'],s['rms']) if s else '—'for s in [g[mode]['prior'].get('J')]+[g[mode]['fit'].get(k)for k in names]))
if __name__=='__main__':report(sets+sys.argv[1:])
