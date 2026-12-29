"""Read the actual world vertices, incl individual lead, ivy, flashing and slate meshes."""
from pathlib import Path
import sys
N4=Path(__file__).resolve().parents[1];sys.path.insert(0,str(N4.parent/'recon3/code'))
from base import *
from src.refinement.render_worker import check_device
from collections import Counter
def collect(stem):
 p=N4/'inputs/Q'/(stem+'.blend')
 assert any(k['sha']==sha(p)for k in load(N4/'inputs/sources.json').values())
 scene=open3(p);check_device(scene,'METAL')
 assert scene.unit_settings.scale_length==1
 target=N4/'measure'/('raw-'+stem)
 sig={o.name:fingerprint(o)for o in scene.objects}
 names={o.name:world(o) for o in scene.objects if o.type=='MESH' and len(o.data.vertices) and not o.name.startswith(('FOL_','STUDY_Foliage_'))}
 print('SNAP',stem,len(names),sum(x.nbytes for x in names.values())//1024**2,'MB',flush=True)
 np.savez(target.with_suffix('.npz'),**names)
 save(target.with_suffix('.json'),dict(scene=sha(p),locks=locks(scene),signature=sig,materials=sorted(m.name for m in bpy.data.materials),data=sha(target.with_suffix('.npz'))))
if __name__=='__main__':
 gpu()
 for name in ('candidate','layout'):collect(name)
