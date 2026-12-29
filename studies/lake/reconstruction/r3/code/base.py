from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from inspect3 import *
import inspect3
from greybox.plate_visibility import evaluated_triangles
from collections import defaultdict
def fingerprint(o):
 h=hashlib.sha256(np.asarray(o.matrix_world).tobytes())
 if o.type=='MESH':
  h.update(coords(o).tobytes())
  idx=np.empty(len(o.data.loops),np.int32);o.data.loops.foreach_get('vertex_index',idx);h.update(idx.tobytes())
 return h.hexdigest()
def diagnose(work):
 path=str(root/'src/refinement/scene.py');src=(I/'scene.py').read_text();assert src==Path(path).read_text()
 sys.argv=['blender','--','solid-after',str(work)]
 exec(compile(src.replace('cam.data.clip_end = 3000','cam.data.clip_end = 32000'),path,'exec'),dict(__name__='__main__',__file__=path))
if __name__=='__main__':
 import shutil
 gpu()
 for f in ['build/castle_greybox.blend','build/greybox_zfight/rear_candidate/approach.blend']:
  s=open3(I/'accepted'/f)
  print('accepted',f,len(s.objects),s.unit_settings.scale_length,flush=True)
  assert s.unit_settings.scale_length==1
  save(M/('accepted-'+Path(f).stem+'-locks.json'),locks(s))
  a=world(s.objects['TER_MainCliffCampus'])
  print('main terrain size',len(a),a.min(0),a.max(0))
  if 'greybox'==Path(f).stem.split('_')[-1]:
   np.savez(M/'promoted.npz',**evaluated_triangles(s,bpy.context.evaluated_depsgraph_get()))
 for tag in ['layout','candidate']:
  f=P/'J'/(tag+'.blend');assert sha(f)==load(I/'pins.json')['J/'+f.name]
  s=open3(f);rec=load(f.with_name(tag+'-edits.json'));assert locks(s)==rec['locks']
  assert s.unit_settings.scale_length==1
  assert {o.name:fingerprint(o) for o in s.objects}==dict(rec['unchanged'],**rec['new'])
  print(tag,len(s.objects),'checked',flush=True)
  sel={}
  for o in s.objects:
   if o.type!='MESH':continue
   p=world(o)
   mask=(p[:,0]>-200)&(p[:,0]<-70)&(p[:,1]>-50)&(p[:,1]<200)
   if np.any(mask):
    sel[o.name]=[len(p),int(mask.sum()),p[mask].min(0),p[mask].max(0),plants(o),o.hide_render]
   if o.name.startswith(('TER_','P3_Rock')):np.save(M/(tag+'-'+o.name+'.npy'),p)
  save(M/(tag+'-features.json'),sel)
 inspect3.key='J';survey(s)
 d=P/'recheck';d.mkdir(exist_ok=True);(d/'after').mkdir(exist_ok=True);shutil.copyfile(P/'J/recipe.json',d/'recipe.json');diagnose(d)
 for name in ['checks','solid-cameras']:assert load(d/'after'/(name+'.json'))==load(P/'J/after'/(name+'.json'))
 print('J walk, sockets, joins, rear probes and projections match',flush=True)
