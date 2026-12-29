from pathlib import Path
import sys,os,bpy,bmesh,hashlib
sys.path.insert(0,str(Path(__file__).parent))
from trace import *
sys.path.append(str(I/'l2e/code'))
from inspect_l2 import gpu,world,coords,locks
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
def open3(f):
 bpy.ops.wm.open_mainfile(filepath=str(f));gpu();return bpy.context.scene
def plants(o):
 return o.name.startswith(('FOL_','STUDY_Foliage_','STUDY_Ground_ValleyCanopy','STUDY_Ascent_FOL_')) or (o.name!='Rear mountain ranges' and any(c.name=='Study • Rear planting' for c in o.users_collection))
def survey(s):
 from mathutils import Vector
 rows=[];a=load(M/'traces.json')
 for n in eyes:
  a[n]['L0']=([[1553,2852],[1732,2652],[1877,2458],[1971,2238],[3533,2856]] if n==lo else [[1860,1956],[2150,1700],[2256,1471],[2022,1505],[3970,2170],[4000,738]])
 for mode in ['planted','bare']:
  objs=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith('STUDY_ValleyAir') and not any(c.hide_render for c in o.users_collection) and (mode=='planted' or not plants(o))]
  deps=bpy.context.evaluated_depsgraph_get()
  # Per-object ray cast, bounding-box rejection. Cards count as opaque for conservative tests.
  for n in eyes:
   picks=[(k,*v) for k,l in a[n].items() for v in l];d=np.array([ray(n,p[1:]) for p in picks]);e=eye[n];dist=np.full(len(d),32000.);hits=[['sky',''] for r in d]
   for o in objs:
    inv=o.matrix_world.inverted();ev=o.evaluated_get(deps);box=np.asarray(ev.bound_box);u=np.array(inv@Vector(e));dr=d@np.asarray(inv)[:3,:3].T
    t0=(box.min(0)-u)/dr;t1=(box.max(0)-u)/dr
    for j in np.flatnonzero(np.minimum(t0,t1).max(1)<=np.minimum(dist,np.maximum(t0,t1).min(1))):
     ok,pt,_,f=ev.ray_cast(u,dr[j])
     if not ok:continue
     r=np.linalg.norm(np.array(o.matrix_world@pt)-e)
     if .1<r<dist[j]:
      dist[j]=r;mi=ev.data.polygons[f].material_index if 0<=f<len(ev.data.polygons) else -1
      hits[j]=[o.name,ev.material_slots[mi].name if 0<=mi<len(ev.material_slots) else '']
   for j,p in enumerate(picks):
    rows.append([n,mode,*p,*hits[j],*([dist[j],*(e+d[j]*dist[j])] if dist[j]<32000 else ['']*4)])
    if p[0]=='L0':print(rows[-1],flush=True)
 tab('W-rays.csv','eye,mode,feature,u,v,object,material,range m,X,Y,Z',rows)
if __name__=='__main__':
 gpu()
 for name in ['layout','candidate']:
  f=P/'W'/(name+'.blend'); assert sha(f)==load(P/'W'/(name+'-edits.json'))['sha256']
  s=open3(f);assert locks(s)==load(P/'W'/(name+'-edits.json'))['locks']
  print(name,len(s.objects),[m.name for m in bpy.data.materials if any(t in m.name.lower() for t in ['slate','roof','stone','ashlar','glass','limestone','wall','granite','trim','brick','pier','court','hall'])][:120],flush=True)
  if name=='candidate':
   for o in s.objects:
    if plants(o) and o.type=='MESH':
     v=world(o);m=(v[:,0]>-200)&(v[:,0]<-80)&(v[:,1]>-70)&(v[:,1]<295)
     if m.any():print(o.name,len(v),m.sum(),flush=True)
   survey(s)
