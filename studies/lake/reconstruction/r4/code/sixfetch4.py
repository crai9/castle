"""Read only tree mesh pairs from the frozen comparison to check and reuse their stems."""
from pathlib import Path
import sys
N4=Path(__file__).resolve().parents[1];sys.path[:0]=[str(N4.parent/'recon3/code'),str(N4/'code')]
from base import *
from src.refinement.render_worker import check_device
import planting
def inside(s):
 p=N4/'inputs/Q/candidate.blend';reg=load(N4/'measure/raw-candidate.json')
 assert sha(p)==reg['scene']
 scene=open3(p);check_device(scene,'METAL')
 out={}
 for site in load(N4/'code/six.json')['sites']:
  wood=scene.objects[site['wood']];leaves=scene.objects[site['leaves']]
  vertices=[world(o)for o in (wood,leaves)]
  posed=planting.place(site,*vertices)
  for o,v in zip((wood,leaves),vertices):
   k=o.name
   assert fingerprint(o)==reg['signature'][k]
   if k in out:continue
   assert not o.parent and not len(o.modifiers) and not len(o.constraints)
   out[k]=v
   t=o.data;t.calc_loop_triangles()
   f=np.empty(len(t.loop_triangles)*3,np.int32)
   t.loop_triangles.foreach_get('vertices',f)
   out['f_'+k]=f.reshape(-1,3)
  print(site['code'],len(vertices[0]),len(vertices[1]),posed[0][:9].mean(0),flush=True)
 target=N4/'measure/six-pairs.npz'
 np.savez(target,**out)
 print('saved',target,sha(target),flush=True)
if __name__=='__main__':gpu();inside(None)
