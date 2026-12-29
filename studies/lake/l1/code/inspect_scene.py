from pathlib import Path
import sys,os,json,bpy,numpy as np
P=Path(__file__).resolve().parents[1];root=P.parents[2]
sys.path[:0]=[str(root),str(root/'src')]
from study import build
s=bpy.context.scene
def gpu():
 assert os.environ['WORKERS']=='1'
 build.configure_render_engine(s,'CYCLES',12,require_gpu=True)
 pref=bpy.context.preferences.addons['cycles'].preferences
 print(s.render.engine,pref.compute_device_type,s.cycles.device,[(d.name,d.type,d.use) for d in pref.devices],flush=True)
 assert pref.compute_device_type=='METAL' and s.cycles.device=='GPU' and [d.type for d in pref.devices if d.use]==['METAL']
def coords(o):
 a=np.empty(3*len(o.data.vertices),np.float32);o.data.vertices.foreach_get('co',a)
 return a.reshape(-1,3)
def world(o):
 m=np.array(o.matrix_world)
 return coords(o)@m[:3,:3].T+m[:3,3]
if __name__=='__main__':
 gpu()
 for name in ['castle_greybox','baseline']:
  bpy.ops.wm.open_mainfile(filepath=str(P/'inputs'/f'{name}.blend'))
  s=bpy.context.scene;d={}; count=0
  for o in s.objects:
   if o.type!='MESH':continue
   count+=1
   v=world(o);a=v.min(0);b=v.max(0)
   d[o.name]=[len(v),a.round(3).tolist(),b.round(3).tolist(),list(o.location),o.hide_render]
   if o.name in ['TER_MainCliffCampus','TER_DistantValley','STR_HillsideDrumBastion','STR_HillsideGatehouse_Roof','STR_HillsideDrumBastionEast']:
    print(name,o.name,d[o.name],len(o.modifiers),[m.name for m in o.data.materials],len(o.data.uv_layers))
    if 'Roof' in o.name:print(v[v[:,2]>b[2]-.2])
   if a[0]<-57 and not o.hide_render and ('FOL_' in o.name or 'Foliage' in o.name or 'Ground' in o.name or 'Plant' in o.name):
    q=v[(v[:,0]<-57)&(v[:,1]<40)]
    if len(q):print(o.name,len(q),q.min(0).round(1),q.max(0).round(1))
  print(count)
  (P/'measure'/f'{name}.json').write_text(json.dumps(d,indent=1))
