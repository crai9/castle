"""One private, independently generated detail or layout from the exact J source. Never merge files."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from assess8 import *
from study import surfaces
def put(o,v):
 m=np.asarray(o.matrix_world)
 # Apply only numerical displacement. Unmoved vertices retain their exact stored coordinates.
 old=coords(o);change=np.asarray(v,float)-world(o)
 xx=old+change@np.linalg.inv(m[:3,:3]).T
 assert np.isfinite(xx).all()
 o.data.vertices.foreach_set('co',np.ascontiguousarray(xx,dtype=np.float32).ravel());o.data.update()
 assert np.max(np.abs(world(o)-v))<.00021,o.name
def mesh(name,v,f):
 m=bpy.data.meshes.new(name)
 m.vertices.add(len(v));m.vertices.foreach_set('co',np.ascontiguousarray(v,dtype=np.float32).ravel())
 m.loops.add(f.size);m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype=np.int32).ravel())
 m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype=np.int32))
 m.update(calc_edges=True)
 assert not m.validate(verbose=False),name
 assert len(m.polygons)==len(f)and len(m.vertices)==len(v),name
 return m
def mat(key,grey):
 db=bpy.data.materials
 legend=dict(wall='MAT_Greybox_Stone_Warm',trim='MAT_Greybox_Stone_Trim',dark='MAT_Greybox_Stone_Dark',stone='MAT_Greybox_Paving',metal='MAT_Greybox_Metal_Bronze',glass='MAT_Greybox_Glass_Window',grass='MAT_GB_GrassLawn',sand='Arena_sand',wood='Arena_wood',oak='Arena_oak',rock='MAT_GB_TerrainRock',crag='MAT_GB_CragOutcrop',slate='MAT_Greybox_Roof_Slate',coping='Rear_Coping',lead='Rear_RoofLead',warm='Rear_WarmGlass',recess='Rear_Recess',iron='Rear_WroughtIron',stonebed='Rear_SplitRock')
 if grey:legend.update(warm=legend['glass'],coping=legend['trim'],lead=legend['metal'],iron=legend['metal'],stonebed=legend['crag'],recess=legend['dark'],copper=legend['metal'],paleGlass='MAT_Greybox_Glass_Skylight')
 if key in legend:return db[legend[key]]
 assert key in ['copper','paleGlass']
 name='R3 • '+key
 if name in db:return db[name]
 m=db.new(name);m.use_nodes=True;node=m.node_tree.nodes.get('Principled BSDF')
 c,r,metallic=((.105,.229,.206,1.),.52,.64)if key=='copper'else ((.16,.237,.241,1.),.23,.32)
 m.diffuse_color=c
 node.inputs['Base Color'].default_value=c;node.inputs['Roughness'].default_value=r;node.inputs['Metallic'].default_value=metallic
 if key=='paleGlass':
  node.inputs['Transmission Weight'].default_value=.21
  node.inputs['Emission Color'].default_value=(.38,.246,.122,1.)
  node.inputs['Emission Strength'].default_value=.063
 return m
def shade(o):
 m=o.data
 if not any(k and k.name in surfaces.FINISHES for k in m.materials):return
 if 'STUDY_LanternGlass'in m.materials:return
 old=m.uv_layers.get('Study_Metres')
 if old:m.uv_layers.remove(old)
 surfaces.project(o)
def packet(d,meta):
 assert sha(d/'packet'/meta['file'])==meta['sha256']
 return np.load(d/'packet'/meta['file'])
def apply(s,d,stem,spec,grey):
 cols={}
 def collection(key):
  if key not in cols:
   c=bpy.data.collections.new('R3 • '+key)
   s.collection.children.link(c);cols[key]=c
  return cols[key]
 project=[];changed=[]
 with packet(d,spec['artifacts'][0]) as a:
  for k,q in spec['edits'].items():
   o=s.objects[k];op=q['op']
   if op=='retire':
    bpy.data.objects.remove(o,do_unlink=True)
    continue
   assert o.data.users==1,k
   if op=='translate':
    target=world(o)+q['delta'];w=o.matrix_world.copy();w.translation+=Vector(q['delta']);o.matrix_world=w
    bpy.context.view_layer.update();assert np.max(abs(world(o)-target))<.00005,k
   elif op=='terrain':
    m=mesh(k+' • R3',a[q['v']],a[q['f']]);old=o.data
    for mw in old.materials:m.materials.append(mw)
    m.polygons.foreach_set('material_index',np.ascontiguousarray(a[q['mi']],dtype=np.int32));m.polygons.foreach_set('use_smooth',a[q['smooth']]);m.update()
    o.data=m
   elif op in ('put','plant'):
    assert len(o.data.vertices)==q['baseCount']
    put(o,a[q['v']])
    if q.get('sel'):
     mask=a[q['sel']];b=bmesh.new();b.from_mesh(o.data)
     dead=[v for v in b.verts if not mask[v.index]]
     bmesh.ops.delete(b,geom=dead,context='VERTS')
     b.to_mesh(o.data);b.free();o.data.update()
     assert len(o.data.vertices)==int(mask.sum())
    if op=='put' and not grey and not k.startswith(('FOL_','TER_','STUDY_Slate','P3_Rock','P5_Rock','L2_')):project.append(o)
    if q['name']!=k:o.name=q['name']
    assert o.name==q['name']
   changed.append(o.name)
 print('displacements applied',len(changed),flush=True)
 with packet(d,spec['artifacts'][1]) as a:
  for k,q in spec['additions'].items():
   assert k not in s.objects,k
   m=mesh(k,a[q['v']],a[q['f']])
   for key in q['mats']:m.materials.append(mat(key,grey))
   m.polygons.foreach_set('material_index',a[q['mi']]);m.update()
   o=bpy.data.objects.new(k,m)
   group=('Bedrock' if k.startswith(('P3_RockHill','TER_'))else 'Oval' if k.startswith(('R3_Field_','R3_Quay')) else 'Eastern court' if k.startswith(('R3_StairHouse','R3_Watch','R3_Transverse','R3_OpenBell','R3_HighCrown','R3_NorthSpiral','R3_ClockCourt','R3_BelfryFoot'))else 'Conservatories' if k.startswith(('R3_Winter','R3_Palm','R3_Fern','R3_Sun','R3_Porch','R3_Propag','R3_Glass','R3_Orang'))else 'North ward')
   collection(group).objects.link(o);assert o.name==k
   o['r3_solid_count']=q['solids'];o['r3_finish_only']=q['decor']
   if not grey:project.append(o)
 bpy.context.view_layer.update()
 if not grey:
  for o in s.objects:
   if o.name.startswith('West_') and o not in project:project.append(o)
  for o in project:shade(o)
  if (d/'packet'/'grove.npz').exists():
   from wooded4 import planted4
   planted4(d,collection('Slope planting'))
 bpy.context.view_layer.update()
 return changed
def build4(folder,stem,write):
 d=P/folder;spec=load(d/'packet'/(stem+'.json'));grey=stem=='layout'
 src=P/'J'/(stem+'.blend');dst=d/src.name
 assert not dst.exists()
 assert sha(src)==load(I/'pins.json')['J/'+src.name]==spec['source']
 assert sha(d/'design.json')==spec['design']
 s=open3(src);pins=locks(s);base={o.name:fingerprint(o)for o in s.objects}
 source=load(P/'J'/(stem+'-edits.json'))
 assert base==dict(source['unchanged'],**source['new'])and pins==source['locks']
 assert s.unit_settings.scale_length==1.
 changed=apply(s,d,stem,spec,grey)
 sig={o.name:fingerprint(o)for o in s.objects}
 assert pins==locks(s)
 actual={n:x for n,x in sig.items()if x!=base.get(n)}
 untouched={n:x for n,x in sig.items()if x==base.get(n)}
 removed=sorted(set(base)-set(sig))
 assert all(n in spec['edits']for n in removed)
 assert all(n in spec['edits']or n in spec['additions']or n in changed or n.startswith('STUDY_Foliage_')for n in actual)
 assert all(n in sig and sig[n]==code for n,code in base.items()if n not in spec['edits'])
 dup=defaultdict(list)
 for n,x in sig.items():
  if s.objects[n].type=='MESH':dup[x].append(n)
 duplicates=[v for v in dup.values()if len(v)>1 and any(q in actual for q in v)]
 print(stem,'counts',len(actual),len(untouched),len(removed),'identical changed meshes',duplicates[:6],flush=True)
 rec=dict(locks=pins,source=sha(src),changed=sorted(actual),unchanged=untouched,new=actual,removed=removed,duplicates=duplicates,design=spec['design'])
 s['r3_private_proposal']=folder
 if write:
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
  s=open3(dst);assert locks(s)==pins
  assert {o.name:fingerprint(o)for o in s.objects}==sig
  rec['sha256']=sha(dst)
 save(d/(stem+'-edits.json'),rec)
 if grey:
  np.savez(d/'layout.npz',**evaluated_triangles(s,bpy.context.evaluated_depsgraph_get()))
 else:assess(s,d,load(d/'design.json'))
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 gpu()
 for k in args[1:]:
  for stem in ['layout','candidate']:build4(k,stem,args[0]=='save')
