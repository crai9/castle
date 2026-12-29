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
 from types import SimpleNamespace
 gpu()
 for tag in ['layout','candidate']:
  f=P/'J'/(tag+'.blend');assert sha(f)==load(I/'pins.json')['J/'+f.name]
  s=open3(f);rec=load(f.with_name(tag+'-edits.json'));assert locks(s)==rec['locks']
  assert s.unit_settings.scale_length==1
  assert {o.name:fingerprint(o) for o in s.objects}==dict(rec['unchanged'],**rec['new'])
  print(tag,len(s.objects),'checked',flush=True)
 import inspect3
 inspect3.key='J';survey(s)
 pick=[o for o in s.objects if plants(o) and o.type=='MESH']
 a=evaluated_triangles(SimpleNamespace(objects=pick),bpy.context.evaluated_depsgraph_get())
 x,y,z=a['v'].T;sel=((x>-230)&(x<10)&(y>-220)&(y<225))[a['f']].any(1)
 ix,f=np.unique(a['f'][sel],return_inverse=True)
 np.savez(M/'plants.npz',v=a['v'][ix],f=f.reshape(-1,3),names=a['names'],ids=a['ids'][sel])
 print('plants',len(ix),flush=True)
 import shutil
 d=P/'recheck';d.mkdir(exist_ok=True);(d/'after').mkdir(exist_ok=True);shutil.copyfile(P/'J/recipe.json',d/'recipe.json');diagnose(d)
 for name in ['checks','solid-cameras']:assert load(d/'after'/(name+'.json'))==load(P/'J/after'/(name+'.json'))
