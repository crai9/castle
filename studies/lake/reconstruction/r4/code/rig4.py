"""Separate linked scene cameras with image hashes and native Blender reopen checks."""
from pathlib import Path
import sys
N4=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(N4.parent/'recon3/code'))
from rig19 import open3,load,sha,gpu,bpy,check_device,np,locks,assess7,save,world
import rig19
O=N4/'review/cameras';IN=N4/'inputs'
O.mkdir(exist_ok=True,parents=True)
rig19.P=N4
def inv(base,name):
 dest=N4/'measure'/(name+'-objects.json')
 if dest.exists():return
 info={}
 for ob in base.objects:
  if ob.type!='MESH':continue
  v=world(ob)
  if not len(v):continue
  info[ob.name]=dict(n=len(v),min=v.min(0),max=v.max(0),materials=[m.name if m else ''for m in ob.data.materials],users=ob.data.users,hidden=ob.hide_render,view=ob.hide_viewport,mods=[m.type for m in ob.modifiers],parents=[c.name for c in ob.users_collection])
 save(dest,info)
 print('inventory',len(info),flush=True)
def work(m,stem,first='ivynear',inspect=False):
 src=(IN if m in ('Q','J')else N4)/m/(stem+'.blend')
 dg=sha(src)
 if m in ('Q','J'):
  assert any(k['sha']==dg for k in load(IN/'sources.json').values())
 else:
  assert dg==load(src.with_name(stem+'-edits.json'))['sha256']
 base=open3(src);check_device(base,'METAL')
 inv(base,m+'-'+stem)
 if inspect:return
 dest=O/(m+'-'+stem+'.blend')
 assert not dest.exists(),str(dest)
 orig=base.name;items=set(base.objects.keys());pins=locks(base)
 deck=load(IN/'poses.json')
 for filename in ('closer.json','study-cameras.json'):
  path=N4/'measure'/filename
  if path.exists() and (filename=='closer.json' or m not in ('J','Q')):deck.update(load(path))
 if (N4/'measure'/'auxiliary-poses.json').exists():
  deck.update(load(N4/'measure'/'auxiliary-poses.json'))
 for key,v in deck.items():
  v.update(file='inputs/ref/'+Path(v['file']).name)
  assert not v['with_background'] or sha(N4/v['file'])==v['sha256']
  scene=base.copy();scene.use_fake_user=True;scene.name=v['name'];assert scene.name==v['name']
  cam=rig19.mount(scene,v,True);assert cam.name==v['id']
  scene['R4_proposal']=m;scene['R4_view']=key
  scene.render.filepath='//private-renders/'+m+'-'+key
  scene.render.engine='CYCLES';scene.cycles.device='GPU'
 first=deck[first]['name']
 bpy.context.window.scene=bpy.data.scenes[first]
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   a=area.spaces.active
   a.use_local_camera=False;a.clip_end=32000;a.shading.type='SOLID'
   a.overlay.show_overlays=True;a.overlay.show_floor=a.overlay.show_axis_x=a.overlay.show_axis_y=a.overlay.show_axis_z=False
   a.overlay.show_cursor=a.overlay.show_relationship_lines=a.overlay.show_outline_selected=a.overlay.show_extras=False
   a.show_object_viewport_light=False
   a.region_3d.view_perspective='CAMERA';a.region_3d.view_camera_zoom=0;a.region_3d.view_camera_offset=(0,0)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),copy=True,compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=True)
 gpu();assert bpy.context.scene.name==first
 base=bpy.data.scenes[orig]
 assert set(base.objects.keys())==items and locks(base)==pins
 report={}
 for key,v in deck.items():
  scene=bpy.data.scenes[v['name']]
  assert set(scene.objects.keys())==items|{v['id']}
  assert all(base.objects[name]==scene.objects[name]for name in items)
  report[key]=assess7(scene,v,True)
 assert sha(src)==dg
 save(dest.with_suffix('.json'),dict(source=str(src),source_sha256=dg,file=dest.name,sha256=sha(dest),source_cameras=len(pins),linked_objects=len(items),views=report))
 print('Verified',dest.name,len(deck),max(x['max_error_px']for x in report.values()),flush=True)
if __name__=='__main__':
 gpu()
 for arg in sys.argv[sys.argv.index('--')+1:]:
  args=arg.strip('+').split('/');work(*args,inspect=arg.startswith('+'))
