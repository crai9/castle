from pathlib import Path
import bpy,bmesh,sys,os,hashlib,runpy,numpy as np
from collections import Counter
sys.path.insert(0,str(Path(__file__).parent))
from inspect_l2 import coords,world,locks as camera_locks,gpu
from survey import *
from basin import *
import wood,modify,outcrops
from greybox.plate_visibility import evaluated_triangles
from types import SimpleNamespace
def digest(f):
 with f.open('rb') as b:return hashlib.file_digest(b,'sha256').hexdigest()
def fingerprint(o):
 h=hashlib.sha256(np.asarray(o.matrix_world).tobytes())
 if o.type=='MESH':h.update(coords(o).tobytes())
 return h.hexdigest()
def mesh(a,name,bottom,sweep=False):
 h,w=a.shape[:2];n=w*h
 q=faces(a)
 b=np.arange(n,dtype=np.int32).reshape(h,w)
 per=np.r_[b[0,:-1],b[:-1,-1],b[-1,:0:-1],b[:0:-1,0]]
 bot=per+n if sweep else np.arange(len(per))+n
 wall=np.c_[per,bot,np.roll(bot,-1),np.roll(per,-1)]
 vertices=a.reshape(-1,3);foot=vertices.copy() if sweep else vertices[per].copy()
 foot[:,2]=bottom
 v=np.vstack([vertices,foot])
 quads=np.vstack([q,wall]).tolist()
 if sweep:quads.extend((n+q[:,::-1]).tolist())
 else:
  ctr=len(v)
  v=np.vstack([v,[(a[0,0,0]+a[0,-1,0])/2,(a[0,0,1]+a[-1,0,1])/2,bottom]])
  quads.extend(np.c_[np.full(len(per),ctr),np.roll(bot,-1),bot].tolist())
 m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],quads);m.update()
 assert not m.validate()
 return m,len(q)
def integrity(o):
 b=bmesh.new();b.from_mesh(o.data)
 d=dict(nonmanifold=sum(not e.is_manifold for e in b.edges),winding=sum(not e.is_contiguous for e in b.edges),degenerate=sum(p.calc_area()<1.e-8 for p in b.faces),volume=b.calc_volume(signed=True))
 b.free();return d
def measure(s,k,grey,rec):
 from mathutils.bvhtree import BVHTree
 obj=s.objects[valley];level=s.objects[water]
 rec['locks']=camera_locks(s)
 ints=[o.name for o in s.objects if o.name.startswith(('INT_','RES_'))]
 rec['reserves']=ints
 name='layout' if grey else 'candidate'
 # Cast through all rim segments and cap ends. Include the retained campus slab when it forms the bank.
 a=ribbon(k);v=np.r_[a[:,0],a[::-1,1]]
 val=[];bad=[]
 for p,q in zip(v,np.roll(v,-1,axis=0)):
  count=max(1,int(np.ceil(np.linalg.norm((q-p)[:2]))))
  for x,y,z in np.linspace(p,q,count,endpoint=False):
   u=wood.ground(obj,x,y)
   if -148<=x<=188 and -210<=y<=105:u=max(u,wood.ground(s.objects['TER_MainCliffCampus'],x,y))
   val.append(u-Z)
   if u<Z:bad.append([x,y,u])
 rec['rim']={'samples':len(val),'min cover':min(val),'exposed':bad[:20],'failures':len(bad)}
 print(k,name,'rim',rec['rim'],flush=True)
 assert not bad
 if not grey:
  points=np.load(M/f'{k}-wood.npz')['roots']
  offsets=[wood.ground(obj,x,y)-z for x,y,z in points]
  rec['stand embed']=[min(offsets),max(offsets)]
  assert min(offsets)>.61
  # Older relief belongs to the planting group. Include top surface separately in full landscape tests.
  ranges=s.objects[rear]
  t=evaluated_triangles(SimpleNamespace(objects=[ranges]),bpy.context.evaluated_depsgraph_get())
  np.savez(P/k/'old-range.npz',**t)
def diagnose(work):
 # Use the approved scene diagnostics. Only the two temporary lake poses get a deeper clip plane.
 src=(I/'scene.py').read_text()
 assert src.count('cam.data.clip_end = 3000')==1
 src=src.replace('cam.data.clip_end = 3000','cam.data.clip_end = 32000')
 path=str(root/'src/refinement/scene.py')
 sys.argv=['blender','--','solid-after',str(work)]
 exec(compile(src,path,'exec'),dict(__name__='__main__',__file__=path))
def create(k,grey):
 work=P/k;tag='layout' if grey else 'candidate'
 src=P/'P'/('layout.blend' if grey else 'candidate.blend')
 dst=work/(tag+'.blend')
 assert not dst.exists(),dst
 bpy.ops.wm.open_mainfile(filepath=str(src));s=bpy.context.scene;gpu();items=s.objects
 rec={'source':digest(src),'input count':len(items)}
 base={o.name:fingerprint(o) for o in items};pins=camera_locks(s)
 soil=items[valley]
 modify.redo(soil,k,grey,rec)
 modify.stone(s,k,grey,rec)
 rec['water fingerprint']=fingerprint(items[water])
 assert rec['water fingerprint']==base[water]
 if not grey:
  import planting
  planting.seat(s,k,rec)
  canopy=items['STUDY_Ground_ValleyCanopy']
  w=world(canopy);print('Old canopy extents',w.min(0),w.max(0),'visibility',not canopy.hide_render,flush=True)
 bpy.context.view_layer.update()
 print('Study',k,tag,'soil',rec['grid changes'],rec.get('trees'),flush=True)
 changed={o.name:fingerprint(o) for o in items if base.get(o.name)!=fingerprint(o)}
 assert set(base)<=set(items.keys())
 assert all(j in [valley,outcrops.rock,'STUDY_Ground_ValleyCanopy','STUDY_Foliage_L2_Woodland'] or 'L2e' in j or (('L2Reach' in j or 'RearValley' in j) and j.startswith('STUDY_Foliage_')) for j in changed)
 rec.update(changed=list(changed),untouched=len(s.objects)-len(changed),duplicates=[j for j,v in Counter(changed.values()).items() if v>1],transform=[j for j in changed if any(abs(u-1)>.00001 for u in items[j].scale)])
 rec['integrity']={j:integrity(items[j]) for j in list(changed)+[water]}
 for name,counts in rec['integrity'].items():
  if 'Leaves_' not in name:assert not any(counts[t] for t in ['nonmanifold','winding','degenerate']) and counts['volume']>0,(name,counts)
 assert not rec['duplicates'] and not rec['transform']
 assert camera_locks(s)==pins
 s['L2e']=f'{k} • unapproved • Z = -0.18 m • render via local inspection recipe'
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dst));s=bpy.context.scene
 assert camera_locks(s)==pins
 assert all(fingerprint(o)==changed.get(o.name,base.get(o.name)) for o in s.objects)
 measure(s,k,grey,rec)
 rec['sha256']=digest(dst)
 save(work/(tag+'-edits.json'),rec)
 if grey:np.savez(work/'layout.npz',**evaluated_triangles(s,bpy.context.evaluated_depsgraph_get()))
 else:
  diagnose(work)
  checks=load(work/'after/checks.json');oldchecks=load(L/'D/after/checks.json')
  print(k,'checks differ',[key for key in checks if checks[key]!=oldchecks[key]],'rear',[key for key in checks['rear'] if checks['rear'][key]!=oldchecks['rear'][key]],flush=True)
  assert all(checks[j]['passed'] for j in ['route','joins','sockets'])
if __name__=='__main__':
 gpu()
 for f in [P/"P/candidate.blend",P/"P/layout.blend",I/"scene.py"]:assert digest(f)==load(I/"hashes.json")[str(f.relative_to(root))]
 for k in sys.argv[sys.argv.index('--')+1:]:
  if '-' in k:
   key,tag=k.split('-');create(key,tag=='layout')
  else:
   for grey in [True,False]:create(k,grey)
