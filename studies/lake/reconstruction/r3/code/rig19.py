"""Native-resolution inspection scenes share a single copy of the actual model. All pack the untouched source file."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from base import *
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
from src.refinement.render_worker import check_device
deck=R/'cameras'
def mount(scene,v,photo,camid=None):
 name=camid or v['id'];data=bpy.data.cameras.new(name)
 cam=bpy.data.objects.new(name,data)
 scene.collection.objects.link(cam)
 cam.location=v['location']
 cam.rotation_mode='QUATERNION'
 cam.rotation_quaternion=Matrix(v['rotation']).to_quaternion()
 data.type='PERSP';data.sensor_fit='HORIZONTAL';data.sensor_width=36;data.lens=v['lens']
 data.shift_x,data.shift_y=v['shift'];data.clip_start=.1;data.clip_end=32000
 data.passepartout_alpha=1.;data.display_size=1.8
 cam['R3_role']=v['view'];cam['R3_source']=v['source'];cam['R3_file_hash']=v['sha256']
 r=scene.render;r.resolution_x,r.resolution_y=v['size'];r.resolution_percentage=100
 r.pixel_aspect_x=r.pixel_aspect_y=1;r.use_border=r.use_crop_to_border=False
 scene.camera=cam;scene.view_layers[0].objects.active=cam
 if photo and v['with_background']:
  img=bpy.data.images.load(str(P/v['file']),check_existing=True)
  if not img.packed_file:img.pack()
  img.filepath='//../../'+v['file']
  bg=data.background_images.new();bg.image=img
  bg.display_depth='FRONT';bg.frame_method='FIT';bg.alpha=.42
  data.show_background_images=True
 return cam
def assess7(scene,v,photo=True):
 cam=scene.camera;w,h=v['size']
 if photo:
  bpy.context.window.scene=scene
  assert cam.name==v['id'] and cam['R3_source']==v['source']
  if v['with_background']:
   bg=cam.data.background_images[0];img=bg.image
   assert cam.data.show_background_images and bg.show_background_image and bg.display_depth=='FRONT'
   assert img.packed_file and hashlib.sha256(img.packed_file.data).hexdigest()==v['sha256']
   assert list(img.size)==v['size']
  for a in bpy.context.screen.areas:
   if a.type=='VIEW_3D':
    assert a.spaces.active.camera==cam and a.spaces.active.overlay.show_overlays
 bpy.context.view_layer.update()
 maximum=0.
 for uv,point in v['checks']:
  x,y,depth=world_to_camera_view(scene,cam,Vector(point));assert depth>0.
  maximum=max(maximum,np.linalg.norm(np.array([x*w,(1.-y)*h])-uv))
 assert maximum<.01,(v['name'],maximum)
 assert (scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage)==(w,h,100)
 m=np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=w,y=h)@cam.matrix_world.inverted())
 print('native projection',v['name'],w,h,round(maximum,5),'px',flush=True)
 return dict(scene=scene.name,camera=cam.name,matrix=m,size=[w,h],max_error_px=maximum,samples=len(v['checks']),has_plate=bool(photo and v['with_background']))
def service_check19(scene,d,stem,edit):
 from assemble8 import world,put
 from routes19 import actual19
 import numpy as np
 obj='R3_EastGable_Stooping'
 step=scene.objects[obj]
 v=world(step).copy()
 edge=153.387-.157
 if edit:
  assert abs(v[:,1].min()-(edge-8*.321))<.0002
  v[:,1]=edge+(v[:,1]-edge)*(.266/.321)
  put(step,v)
  bpy.context.view_layer.update()
 assert abs(world(step)[:,1].min()-(edge-8*.266))<.0002
 key='layout' if stem=='layout'else 'after/geometry'
 g=dict(np.load(d/(key+'.npz')))
 i=np.flatnonzero(g['names']==obj)[0]
 ix=np.unique(g['f'][g['ids']==i])
 assert len(ix)==len(v)==64
 pts=g['v'][ix].copy()
 pts[:,1]=edge+(pts[:,1]-edge)*(.266/.321)
 assert np.max(abs(pts-world(step)))<.0002
 g['v'][ix]=world(step)
 paths=load(d/'stairs19.json')
 for pt in paths['courtSteps']['points'][:-1]:pt[1]=edge+(pt[1]-edge)*(.266/.321)
 audit=actual19(g,paths)
 assert not any(a['issues'] or a['blocked']for a in audit.values()),audit
 if not edit:
  save(d/'clearance'/(stem+'-checks.json'),dict(reopened=True,probes=audit,changed_object=obj,vertices=len(v),going=.266,prior=.321,paths=paths['courtSteps']))
  print('STAIRS VERIFIED',stem,flush=True)

def rig(k,stem,selected):
 src=P/k/(stem+'.blend');assert sha(src)==load(src.with_name(stem+'-edits.json'))['sha256']
 out=deck/(k+'-'+stem+'.blend')
 no=1
 while out.exists():
  no+=1;out=deck/(k+'-'+stem+'-'+str(no)+'.blend')
 baseScene=open3(src)
 check_device(baseScene,'METAL')
 d=P/k
 (d/'clearance').mkdir(exist_ok=True)
 service_check19(baseScene,d,stem,True)
 src=d/'clearance'/(stem+'.blend')
 assert not src.exists()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(src),copy=True,compress=True)
 original=baseScene.name;items=set(baseScene.objects.keys());pins=locks(baseScene)
 spec=load(deck/'poses15.json')
 views={key:v for key,v in spec.items()if not selected or key in selected}
 for key,v in views.items():
  scene=baseScene.copy();scene.use_fake_user=True;scene.name=v['name'];assert scene.name==v['name']
  cam=mount(scene,v,True);assert cam.name==v['id']
  scene['R3_proposal']=k;scene['R3_view']=v['name']
  scene.render.filepath='//private-renders/'+k+'-'+key
  scene.render.engine='CYCLES';scene.cycles.device='GPU'
 first=views.get('highcore',next(iter(views.values())))['name']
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
 bpy.ops.wm.save_as_mainfile(filepath=str(out),copy=True,compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=True)
 gpu();assert bpy.context.scene.name==first
 baseScene=bpy.data.scenes[original]
 service_check19(baseScene,d,stem,False)
 assert items==set(baseScene.objects.keys()) and locks(baseScene)==pins
 report={}
 for key,v in views.items():
  scene=bpy.data.scenes[v['name']]
  assert set(scene.objects.keys())==items|{v['id']}
  assert all(baseScene.objects[name]==scene.objects[name]for name in items)
  report[key]=assess7(scene,v)
 save(out.with_suffix('.json'),dict(source=str(src.relative_to(P)),source_sha256=sha(src),file=out.name,sha256=sha(out),source_cameras=len(pins),linked_objects=len(items),views=report))
 print('all scenes verified',out.name,len(views),flush=True)
if __name__=='__main__':
 gpu()
 for arg in sys.argv[sys.argv.index('--')+1:]:
  args=arg.split('/');rig(args[0],args[1],args[2:])
