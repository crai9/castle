from pathlib import Path
import sys,os,bpy,bmesh,runpy,json,hashlib,fcntl
import numpy as np
P=Path(__file__).resolve().parents[1]; root=P.parents[2]
sys.path[:0]=[str(P/'code'),str(root),str(root/'src')]
from inspect_scene import coords,world
from greybox.terrain_and_ascent import _build_closed_heightfield_slab
from greybox.plate_visibility import evaluated_triangles
from land import shape,LEVEL
from collections import Counter
def put(o,v):
 o.data.vertices.foreach_set('co',np.ascontiguousarray(v,dtype=np.float32).ravel())
 o.data.update()
def integrity(o):
 m=bmesh.new();m.from_mesh(o.data)
 data=dict(nonmanifold=sum(not e.is_manifold for e in m.edges),winding=sum(not e.is_contiguous for e in m.edges),
 degenerate=sum(f.calc_area()<1.e-8 for f in m.faces),volume=m.calc_volume(signed=True))
 m.free();return data
def digest(o):
 h=hashlib.sha256(np.asarray(o.matrix_world).tobytes())
 if o.type=='MESH':h.update(coords(o).tobytes())
 if o.type=='CAMERA':h.update(str((o.data.lens,o.data.shift_x,o.data.shift_y,o.data.sensor_width)).encode())
 return h.hexdigest()
def run(k,isgrey):
 work=P/k; tag='layout' if isgrey else 'candidate'
 src=P/'inputs'/('castle_greybox.blend' if isgrey else 'baseline.blend')
 dest=work/f'{tag}.blend'
 assert not dest.exists(),dest
 with src.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==json.loads((P/'inputs/hashes.json').read_text())[str(src.relative_to(root))]
 bpy.ops.wm.open_mainfile(filepath=str(src))
 s=bpy.context.scene; items=s.objects; rec={}
 sig={o.name:digest(o) for o in items}
 col=bpy.data.collections.new('Lake L1 · '+k);s.collection.children.link(col)
 trial=k if k in LEVEL else 'D'
 for name in ('TER_MainCliffCampus','TER_DistantValley'):
  o=items[name];v=coords(o).astype(float);u=shape(name,v,trial)
  put(o,u)
  changed=np.abs(u[:,2]-v[:,2])>.00001
  rec[name]={'changed':int(changed.sum()),'dz':[float(f(u[:,2]-v[:,2])) for f in (np.min,np.max)],'bounds':[f(u[changed],axis=0).tolist() for f in (np.min,np.max)]}
 if trial=='D':
  from roots import legacy
  legacy(s,rec)
 if trial in 'CD' and not isgrey:
  from roots import replant
  replant(s,rec)
 mat=bpy.data.materials.new('L1 • lake datum');mat.diffuse_color=(.046,.136,.19,1)
 if not isgrey:
  # Link nodes explicitly for Blender 5.
  if mat.node_tree is None:mat.use_nodes=True
  bs=mat.node_tree.nodes.get('Principled BSDF')
  bs.inputs['Base Color'].default_value=(.016,.063,.098,1)
  bs.inputs['Roughness'].default_value=.23
  bs.inputs['IOR'].default_value=1.333
 xs=np.linspace(-423,-59,53);ys=np.linspace(-349,155,73)
 _build_closed_heightfield_slab('L1_Water',xs,ys,np.full((len(ys),len(xs)),LEVEL[trial]),-11.8,col,mat)
 if k not in LEVEL:
  from architecture import modify
  modify(k,s,col,isgrey,rec)
 bpy.context.view_layer.update()
 changed=[o.name for o in items if sig.get(o.name)!=digest(o)]
 rec['changed']=changed
 rec['integrity']={n:integrity(items[n]) for n in changed if items[n].type=='MESH'}
 rec['transform']=[n for n in changed if any(abs(i-1)>1e-5 for i in items[n].scale)]
 assert all(n in items for n in sig)
 assert not any(n.startswith(('CAM','INT_','SOCK','STUDY_Foliage','FOL_')) for n in changed if 'RearValley' not in n)
 rec['before']=len(sig);rec['untouched']=len(items)-len(changed)
 rec['duplicates']=[n for n,v in Counter(digest(items[n]) for n in changed).items() if v>1]
 print(k,tag,changed,rec['integrity'],flush=True)
 (work/f'{tag}-edits.json').write_text(json.dumps(rec,indent=2))
 s['L1_candidate']=k+' • study only, unapproved'
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest))
 s=bpy.context.scene
 if isgrey:
  np.savez(work/'layout.npz',**evaluated_triangles(s,bpy.context.evaluated_depsgraph_get()))
 else:
  sys.argv=['blender','--','solid-after',str(work)]
  runpy.run_path(str(root/'src/refinement/scene.py'),run_name='__main__')
if __name__=='__main__':
 lock=(root/'build/refinements/.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert os.environ['WORKERS']=='1'
 for k in sys.argv[sys.argv.index('--')+1:]:
  for grey in [True,False]:run(k,grey)
