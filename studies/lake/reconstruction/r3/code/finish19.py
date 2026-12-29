from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from assemble8 import *
import assemble8
from assess11 import entry,assess
assemble8.assess=assess
from appearance19 import configure,weather
assemble8.apply=weather(apply)
def gallery(g,d):
 r={key:strip(g,np.asarray(q),.98)for key,q in load(d/'gallery.json').items()}
 r.update(entry(g,d))
 print('PASSAGES',[(k,t['samples'],round(t['max_abs_dz'],4),len(t['headroom']),t['centre_obstacles'])for k,t in r.items()],flush=True)
 return r
def clear(r):
 for k,u in r.items():
  assert not u['headroom'] and not u['centre_obstacles'] and u['max_abs_dz']<.01,(k,str(u)[:1024])

from touches4 import touches
from routes19 import actual19
from src.rear.foreground import crossings
def gates(folder):
 tag=load(P/folder/'design.json')['stand']
 g=dict(np.load(M/(tag+'-raw.npz')))
 h=BVHTree.FromPolygons(g['v'].tolist(),g['f'].tolist(),all_triangles=True)
 names=g['names'][g['ids']]
 a=crossings.survey(h,names);v=crossings.vaults(h,names)
 a2=landing8(g,P/folder)
 a2.update(gallery(g,P/folder));clear(a2)
 assert all(z['max_abs_dz']<.01 and not (z['headroom']or z['centre_obstacles'])for z in a2.values()),str(a2)[:1250]
 print('Projected spans and both barrels clear',[(key,t['head_m'])for key,t in a.items()],flush=True)
 save(P/folder/'packet/preflight.json',dict(walk=a,vault=v))
if __name__=='__main__':
 gpu()
 for folder in sys.argv[sys.argv.index('--')+1:]:
  assemble8.mat=configure(mat,load(P/folder/'palette.json'))
  gates(folder)
  if 'probe' in sys.argv:break
  build4(folder,'layout',True)
  d=P/folder;s=bpy.context.scene
  rc=check.audit.SceneRaycaster(exclude_humans=True)
  audit=dict(route=check.audit.audit_gate2_walkthrough(check.SPEC,rc),sockets=check.audit.audit_gate3_interior_sockets(check.SPEC,rc))
  g=dict(np.load(d/'layout.npz'))
  audit['stair_volume']=reserved(s,g)
  audit['quay']=landing8(g,d)
  audit['gallery']=gallery(g,d);clear(audit['gallery'])
  assert not audit['stair_volume']['triangles']
  assert np.allclose((audit['stair_volume']['hi']+audit['stair_volume']['lo'])[:2]*.5,load(d/'design.json')['bell_center'],atol=.00005)
  assert 'P3_RockHill' not in s.objects and 'TER_RearCrossingBank' in s.objects
  save(d/'layout-walk.json',audit)
  print('layout walk and sockets',folder,audit['route']['passed'],audit['sockets']['passed'],audit['stair_volume']['triangles'],flush=True)
  del rc,s,g
  build4(folder,'candidate',True)
  data=load(d/'after/placement-checks.json');gc=gallery(dict(np.load(d/'after/geometry.npz')),d);clear(gc)
  data.update(gc);save(d/'after/placement-checks.json',data)
  for stage in ['after/geometry','layout']:
   g=dict(np.load(P/folder/(stage+'.npz')));r=touches(g)
   save(P/folder/(stage+'-junctions.json'),r)
   audit19=actual19(g,load(d/"stairs19.json"))
   save(P/folder/(stage+"-staircase.json"),audit19)
   assert not any(a["issues"] or a["blocked"] for a in audit19.values())
  print('Junctions complete',folder,flush=True)
