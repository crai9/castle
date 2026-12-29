from pathlib import Path
import sys,shutil
sys.path.insert(0,str(Path(__file__).parent))
from make4 import *
gpu()
src=P/'E';dest=P/'E2';dest.mkdir(exist_ok=True)
for name in ['candidate','layout']:
 old=src/(name+'.blend');out=dest/old.name
 assert not out.exists()
 data=load(src/(name+'-edits.json'));assert sha(old)==data['sha256']
 scene=open3(old);sig={o.name:fingerprint(o) for o in scene.objects};pins=locks(scene)
 record={}
 for m in bpy.data.materials:
  if not m.name.startswith('Arena_'):continue
  print(m.name, list(m.diffuse_color),flush=True)
  nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
  print('Old base',list(bs.inputs['Base Color'].default_value),flush=True)
  assert not bs.inputs['Base Color'].is_linked
  c=np.array(m.diffuse_color)
  bs.inputs['Base Color'].default_value=c
  bs.inputs['Roughness'].default_value=.84
  if name=='candidate':
   def node(k):return nt.nodes.new('ShaderNode'+k)
   tex=node('TexNoise');tex.inputs['Scale'].default_value=3.4 if m.name!='Arena_sand' else 12;tex.inputs['Detail'].default_value=4
   coord=node('TexCoord');nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
   ramp=node('ValToRGB');nt.links.new(tex.outputs['Fac'],ramp.inputs[0])
   for e,h,t in zip(ramp.color_ramp.elements,[.48,1.6],[.24,.76]):e.color=[*(c[:3]*h),1];e.position=t
   nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
   bump=node('Bump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.012
   nt.links.new(tex.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
  record[m.name]=c
 print('Grass shader',scene.objects['L3_Turf'].active_material.name,flush=True)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
 scene=open3(out);assert sig=={o.name:fingerprint(o)for o in scene.objects} and pins==locks(scene)
 data.update(material_only_from=data['sha256'],sha256=sha(out),colours=record,identical_objects=len(sig))
 save(dest/(name+'-edits.json'),data)
 if name=='candidate':
  diagnose(dest)
  for fn in ['checks.json','solid-cameras.json']:
   assert load(dest/'after'/fn)==load(src/'after'/fn)
  g0,g1=[np.load(f/'after/geometry.npz')for f in [src,dest]]
  for n in g0:assert np.array_equal(g0[n],g1[n]),n
 else:
  a=evaluated_triangles(scene,bpy.context.evaluated_depsgraph_get());b=np.load(src/'layout.npz')
  for n in b:assert np.array_equal(a[n],b[n]),n
  np.savez(dest/'layout.npz',**a)
 print('Identical geometry',name,len(sig),flush=True)
