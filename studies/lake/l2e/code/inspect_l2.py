from pathlib import Path
import bpy,numpy as np,os,sys,json
P=Path(__file__).resolve().parents[1];root=P.parents[2];I=P/'inputs';M=P/'measure'
sys.path[:0]=[str(P/'code'),str(root),str(root/'src')]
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
if __name__=='__main__':
 gpu()
 for f in ['castle_greybox','D-layout','accepted','D']:
  bpy.ops.wm.open_mainfile(filepath=str(I/(f+'.blend')))
  s=bpy.context.scene;cam=locks(s)
  (M/(f+'-locks.json')).write_text(json.dumps(cam,indent=1))
  print(f,len(s.objects),[(n,np.round(v[0],2).tolist(),v[2:4]) for n,v in cam.items() if 'REF' in n or 'REAR' in n])
  if f.startswith('D'):
   data={}
   for o in s.objects:
    if o.name in ['TER_MainCliffCampus','TER_DistantValley','L1_Water','Rear mountain ranges','STUDY_Ground_ValleyCanopy'] or 'RearValley' in o.name or 'Mountain' in o.name:
     v=world(o);print(o.name,v.shape,v.min(0).round(1),v.max(0).round(1),list(o.location),[a.name for a in o.data.materials][:3])
     if o.name in ['TER_MainCliffCampus','TER_DistantValley','Rear mountain ranges']:data[o.name]=v
   np.savez(M/(f+'-grids.npz'),**data)
 assert json.loads((M/'D-locks.json').read_text())==json.loads((M/'accepted-locks.json').read_text())
 print('Camera locks matched.',flush=True)
