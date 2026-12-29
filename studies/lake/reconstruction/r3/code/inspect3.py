from pathlib import Path
import sys,os,bpy,bmesh,hashlib
sys.path.insert(0,str(Path(__file__).parent))
from trace import *
from study import build

def gpu():
 assert os.environ['WORKERS']=='1'
 s=bpy.context.scene
 build.configure_render_engine(s,'CYCLES',12,require_gpu=True)
 pref=bpy.context.preferences.addons['cycles'].preferences
 print(s.render.engine,pref.compute_device_type,s.cycles.device,[(d.name,d.type,d.use) for d in pref.devices],flush=True)
 assert pref.compute_device_type=='METAL' and s.cycles.device=='GPU' and [d.type for d in pref.devices if d.use]==['METAL']
def coords(o):
 a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a)
 return a.reshape(-1,3)
def world(o):
 m=np.asarray(o.matrix_world)
 return coords(o)@m[:3,:3].T+m[:3,3]
def locks(s):
 return {o.name:[list(o.location),o.data.lens,o.data.clip_start,o.data.clip_end,o.data.sensor_width,o.data.shift_x,o.data.shift_y,np.asarray(o.matrix_world).tolist()] for o in s.objects if o.type=='CAMERA'}

def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
def open3(f):
 bpy.ops.wm.open_mainfile(filepath=str(f));gpu();return bpy.context.scene
def plants(o):
 return o.name.startswith(('FOL_','STUDY_Foliage_','STUDY_Ground_ValleyCanopy','STUDY_Ascent_FOL_')) or (o.name!='Rear mountain ranges' and any(c.name=='Study • Rear planting' for c in o.users_collection))
def survey(s):
 from mathutils import Vector
 rows=[];a={}
 for i,n in enumerate(eyes):
  a[n]={k:[v[i]] for k,v in pairs.items()}
  for group,lines in load(M/('low-trace.json' if i==0 else 'high-trace.json')).items():
   for k,line in lines.items():a[n][group+' '+k]=np.array(line).reshape(-1,2).tolist()
 a[hi].update(N02=[[3017,1540]],N03=[[3650,755]],N04=[[4000,738]],N05=[[3833,905]])
 a[lo].update(S08=[[3587,1950]])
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
 tab(key+'-rays.csv','eye,mode,feature,u,v,object,material,range m,X,Y,Z',rows)

if __name__=='__main__':
 gpu()
 for key in sys.argv[sys.argv.index('--')+1:]:
  f=P/key/'candidate.blend';assert sha(f)==load(P/key/'candidate-edits.json')['sha256']
  s=open3(f);survey(s);print(key,'survey complete',flush=True)
