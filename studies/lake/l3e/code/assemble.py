from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from base import *
from drum import *
def create(s,p,grey):
 data=defaultdict(lambda:([],[]));seen=set()
 def emit(name,m,vs,faces):

  key=tuple(sorted(tuple(np.round(v,5)) for v in vs));assert key not in seen,(name,key);seen.add(key)
  v,f=data[name,m];j=len(v);v.extend(vs)
  for face in faces:f.append([j+i for i in face])
 generate(p,grey,emit)
 mats=dict(wall='MAT_Greybox_Stone_Warm',trim='MAT_Greybox_Stone_Trim',dark='MAT_Greybox_Stone_Dark',slate='MAT_Greybox_Roof_Slate' if grey else 'STUDY_RivenSlate')
 for (name,mat0),(v,f) in data.items():
  assert 'West_'+name not in s.objects
  m=bpy.data.meshes.new('L3e_'+name);m.from_pydata(v,[],f);m.update();assert not m.validate(),name
  b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
  assert all(e.is_manifold and e.is_contiguous for e in b.edges) and min(q.calc_area()for q in b.faces)>1.e-7 and b.calc_volume(signed=True)>0,name
  b.to_mesh(m);b.free()
  m.materials.append(bpy.data.materials[mats[mat0]])
  ob=bpy.data.objects.new('West_'+name,m);s.collection.objects.link(ob)
 bpy.context.view_layer.update()
 return len(seen)
def run(k,grey):
 p=k;d=P/k;tag='layout' if grey else 'candidate';src=P/'J'/(tag+'.blend');dst=d/src.name
 assert not dst.exists()
 s=open3(src);pins=locks(s);base={o.name:fingerprint(o) for o in s.objects}
 assert s.unit_settings.scale_length==1
 rec=dict(source=sha(src),design=parts(k));assert rec['source']==load(I/'pins.json')['J/'+src.name]
 rec['solids']=create(s,p,grey)
 if not grey:rec['trees']=dict(count=0,inherited=25)
 sig={o.name:fingerprint(o) for o in s.objects};changed=[n for n in base if base[n]!=sig[n]]
 assert not changed
 rec.update(unchanged=base,planting={o.name:base[o.name] for o in s.objects if plants(o)},changed=[],untouched=len(base),new={n:h for n,h in sig.items() if n not in base})
 assert all(n.startswith(('West_S04_','West_S05_')) and h not in base.values() for n,h in rec['new'].items())
 assert len(set(rec['new'].values()))==len(rec['new'])
 assert pins==locks(s)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
 s=open3(dst);assert pins==locks(s);assert all(fingerprint(o)==sig[o.name]for o in s.objects)
 assert all(list(s.objects[n].scale)==[1,1,1]for n in rec['new'])
 rec['locks']=pins;rec['sha256']=sha(dst)
 if grey:np.savez(d/'layout.npz',**evaluated_triangles(s,bpy.context.evaluated_depsgraph_get()))
 else:
  rec['plant_contact']={}
  for ob in s.objects:
   if ob.type!='MESH' or not plants(ob) or ob.hide_render:continue
   x,y,z=world(ob).T
   for _,(X,Y,b,F,r,E,Z,A,N) in parts(k).items():
    if (((x-X)**2+(y-Y)**2<(A+.14)**2)&(z>b)&(z<Z)).any():rec['plant_contact'][ob.name]=True
  print('contacts',rec['plant_contact'],flush=True);assert not rec['plant_contact']
  for n,h in load(d/'layout-edits.json')['new'].items():assert rec['new'][n]==h,n
 save(d/(tag+'-edits.json'),rec)
 print(k,tag,rec.get('trees'),changed,flush=True)
 if not grey:
  inspect3.key=k
  inspect3.pairs=dict(pairs)
  for i,(x,y,b,F,r,E,Z,A,N) in parts(k).items():
   for item,h in [('tip',Z),('spring',E),('belt',E-4),('base',F)]:
    inspect3.pairs[i+' model '+item]=[uv(n,[x,y,h]) for n in eyes]
  survey(s)
  diagnose(d)
  for name in ['checks','solid-cameras']:
   new=load(d/'after'/(name+'.json'));old=load(P/'J/after'/(name+'.json'));print(k,name,[j for j in new if new[j]!=old[j]],flush=True)
   assert new==old
if __name__=='__main__':
 gpu()
 for key in sys.argv[sys.argv.index('--')+1:]:
  for grey in [True,False]:
   if not (P/key/('layout-edits.json' if grey else 'candidate-edits.json')).exists():run(key,grey)
