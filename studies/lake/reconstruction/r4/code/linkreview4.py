"""Compact local review-only rigs. Link the frozen model and read the original files in place."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig4 import *
out=N4/'review/linked';out.mkdir(exist_ok=True,parents=True)
def rel(p):return '//'+os.path.relpath(p,out)
def validate_photo(scene,v):
 c=scene.camera
 bpy.context.window.scene=scene
 assert c.name==v['id'] and c['R3_source']==v['source']
 if v['with_background']:
  bg=c.data.background_images[0];pic=bg.image
  assert bg.display_depth=='FRONT' and bg.show_background_image and c.data.show_background_images
  assert not pic.packed_file and pic.filepath.startswith('//') and not pic.library
  assert list(pic.size)==list(v['size']) and sha(Path(bpy.path.abspath(pic.filepath)))==v['sha256']
 for a in bpy.context.screen.areas:
  if a.type=='VIEW_3D':
   assert a.spaces.active.camera==c and a.spaces.active.overlay.show_overlays
 return dict(assess7(scene,v,False),has_plate=v['with_background'])
def build(m,stem,first='ivynear',suffix=''):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 gpu()
 f=out/(m+'-'+stem+suffix+'.blend')
 assert not f.exists()
 proof=load(O/(m+'-'+stem+'.json'))
 src=(IN if m in ('J','Q') else N4)/m/(stem+'.blend')
 assert sha(src)==proof['source_sha256']
 original=open3(src);bpy.context.view_layer.update()
 source_pins=locks(original);expected=set(original.objects.keys())
 bpy.ops.wm.read_factory_settings(use_empty=True)
 gpu()
 with bpy.data.libraries.load(str(src),link=True) as (a,b):
  assert len(a.scenes)==1,a.scenes
  b.scenes=a.scenes[:]
 base=b.scenes[0]
 items=set(base.objects.keys());pins=source_pins;assert items==expected
 assert len(items)==proof['linked_objects']
 print('linked',base.name,len(items),len(pins),flush=True)
 deck=load(IN/'poses.json')
 for filename in ('closer.json','study-cameras.json','auxiliary-poses.json'):
  path=N4/'measure'/filename
  if path.exists():deck.update(load(path))
 deck={k:deck[k]for k in proof['views']}
 imgs={}
 for k,v in deck.items():
  p=IN/'ref'/Path(v['file']).name
  s=base.copy();s.use_fake_user=True;s.name=v['name'];assert s.name==v['name'] and not s.library
  c=rig19.mount(s,v,False);assert c.name==v['id']
  if v['with_background']:
   if p not in imgs:
    assert sha(p)==v['sha256']
    pic=bpy.data.images.load(str(p),check_existing=False)
    imgs[p]=pic
   bg=c.data.background_images.new();bg.image=imgs[p]
   bg.display_depth='FRONT';bg.frame_method='FIT';bg.alpha=.42
   c.data.show_background_images=True
  s['R4_proposal']=m;s['R4_view']=k
  s.render.filepath='//private-renders/'+m+'-'+k
  s.render.engine='CYCLES';s.cycles.device='GPU'
  assert all(o.library for o in s.objects if o.type=='MESH')
 for p,img in imgs.items():img.filepath=rel(p)
 lib=base.library;lib.filepath=rel(src)
 bpy.context.window.scene=bpy.data.scenes[deck[first]['name']]
 for s in list(bpy.data.scenes):
  if not s.library and not s.get('R4_view'):bpy.data.scenes.remove(s)
 for a in bpy.context.screen.areas:
  if a.type=='VIEW_3D':
   v=a.spaces.active;v.use_local_camera=False;v.clip_end=32000;v.shading.type='SOLID'
   v.overlay.show_overlays=True;v.overlay.show_floor=v.overlay.show_axis_x=v.overlay.show_axis_y=v.overlay.show_axis_z=False
   v.overlay.show_cursor=v.overlay.show_relationship_lines=v.overlay.show_outline_selected=v.overlay.show_extras=False
   v.show_object_viewport_light=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=0;v.region_3d.view_camera_offset=(0,0)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(f),copy=True,compress=True,relative_remap=False)
 print('saved',f.name,f.stat().st_size,flush=True)
 bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=True)
 gpu();check_device(bpy.context.scene,'METAL')
 assert bpy.context.scene.name==deck[first]['name']
 library=next(i for i in bpy.data.libraries if Path(bpy.path.abspath(i.filepath)).resolve()==src.resolve())
 assert library.filepath.startswith('//')
 assert not [o for o in bpy.data.objects if o.is_missing or o.type=='MESH' and o.library!=library]
 report={}
 master=bpy.context.scene
 for k,v in deck.items():
  scene=bpy.data.scenes[v['name']]
  assert set(scene.objects.keys())==items|{v['id']},k
  assert all(master.objects[name]==scene.objects[name] for name in items)
  report[k]=validate_photo(scene,v)
  post={a:b for a,b in locks(scene).items() if a in pins}
  if post!=pins:
   for name,z in pins.items():
    if z!=post.get(name):print('pin changed',name,z,post.get(name),flush=True)
   raise RuntimeError('lock mismatch')

  assert np.allclose(report[k]['matrix'],proof['views'][k]['matrix'],rtol=0,atol=1.e-6)
 assert sha(src)==proof['source_sha256']
 save(f.with_suffix('.json'),dict(file=f.name,sha256=sha(f),source=rel(src),source_sha256=sha(src),bytes=f.stat().st_size,objects=len(items),views=report,old_bytes=(O/proof['file']).stat().st_size if (O/proof['file']).is_file() else proof.get('bytes')))
 print('VERIFIED',f.name,len(report),len(items),f.stat().st_size,flush=True)
if __name__=='__main__':
 for arg in sys.argv[sys.argv.index('--')+1:]:build(*arg.split('/'))
