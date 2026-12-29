from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from inspect3 import *
from rise import *
from plant import reseat,checktrees
from greybox.plate_visibility import evaluated_triangles
from collections import defaultdict
def fingerprint(o):
 h=hashlib.sha256(np.asarray(o.matrix_world).tobytes())
 if o.type=='MESH':
  h.update(coords(o).tobytes())
  idx=np.empty(len(o.data.loops),np.int32);o.data.loops.foreach_get('vertex_index',idx);h.update(idx.tobytes())
 return h.hexdigest()
def create(s,p,grey):
 data=defaultdict(lambda:([],[]));seen=set()
 def emit(name,m,vs,faces):
  key=tuple(sorted(tuple(np.round(v,5)) for v in vs));assert key not in seen,(name,key);seen.add(key)
  v,f=data[name,m];j=len(v);v.extend(vs)
  for face in faces:f.append([j+i for i in face])
 generate(p,grey,emit)
 col=bpy.data.collections.new('L3c • '+p+' • west slope');s.collection.children.link(col)
 mats=dict(wall='MAT_Greybox_Stone_Warm',trim='MAT_Greybox_Stone_Trim',dark='MAT_Greybox_Stone_Dark',slate='MAT_Greybox_Roof_Slate' if grey else 'STUDY_RivenSlate')
 for (name,mat0),(v,f) in data.items():
  m=bpy.data.meshes.new('West_'+name);m.from_pydata(v,[],f);m.update();assert not m.validate(),name
  b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
  assert all(e.is_manifold and e.is_contiguous for e in b.edges) and min(q.calc_area()for q in b.faces)>1.e-7 and b.calc_volume(signed=True)>0,name
  b.to_mesh(m);b.free()
  m.materials.append(bpy.data.materials[mats[mat0]])
  ob=bpy.data.objects.new('West_'+name,m);col.objects.link(ob)
 bpy.context.view_layer.update()
 return len(seen)
def diagnose(work):
 path=str(root/'src/refinement/scene.py');src=(I/'scene.py').read_text();assert src==Path(path).read_text()
 sys.argv=['blender','--','solid-after',str(work)]
 exec(compile(src.replace('cam.data.clip_end = 3000','cam.data.clip_end = 32000'),path,'exec'),dict(__name__='__main__',__file__=path))
def run(k,grey):
 p=k;d=P/k;tag='layout' if grey else 'candidate';src=P/'E2'/(tag+'.blend');dst=d/src.name
 assert not dst.exists()
 s=open3(src);pins=locks(s);base={o.name:fingerprint(o) for o in s.objects}
 rec=dict(source=sha(src),design=dict(towers=TOWERS,stationY=ys,stationX=xs,tops=tops,socket=socket,version=k));assert rec['source']==load(P/'E2'/(tag+'-edits.json'))['sha256']
 rec['solids']=create(s,p,grey)
 if not grey:rec['trees']=reseat(s,p)
 sig={o.name:fingerprint(o) for o in s.objects};changed=[n for n in base if base[n]!=sig[n]]
 assert all(n.startswith('STUDY_Foliage_')for n in changed)
 rec.update(changed=changed,untouched=len(base)-len(changed),new={n:h for n,h in sig.items()if n not in base})
 assert len(set(rec['new'].values()))==len(rec['new'])
 assert pins==locks(s)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
 s=open3(dst);assert pins==locks(s);assert all(fingerprint(o)==sig[o.name]for o in s.objects)
 assert all(list(s.objects[n].scale)==[1,1,1]for n in rec['new'])
 rec['locks']=pins;rec['sha256']=sha(dst)
 if grey:np.savez(d/'layout.npz',**evaluated_triangles(s,bpy.context.evaluated_depsgraph_get()))
 else:
  rec['plant_contact']=checktrees(s,p)
  print('contacts',rec['plant_contact'],flush=True);assert not rec['plant_contact']
  for n,h in load(d/'layout-edits.json')['new'].items():assert rec['new'][n]==h,n
 save(d/(tag+'-edits.json'),rec)
 print(k,tag,rec.get('trees'),changed,flush=True)
 if not grey:
  diagnose(d)
  for name in ['checks','solid-cameras']:
   new=load(d/'after'/(name+'.json'));old=load(P/'E2/after'/(name+'.json'));print(k,name,[j for j in new if new[j]!=old[j]],flush=True)
   assert new==old
if __name__=='__main__':
 gpu()
 for key in sys.argv[sys.argv.index('--')+1:]:
  for grey in [True,False]:
   if not (P/key/('layout-edits.json' if grey else 'candidate-edits.json')).exists():run(key,grey)
