"""Probe each experimental placement in world metres, along with the unmodified, locked controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from base import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from greybox import promoted_layout as pl
from study import check
def translated(s,design):
 ref=np.asarray(design['east'][5:8])
 measured=[]
 for name,xy,z,datum in [('cone',pl.EAST_CONICAL_XY,pl.EAST_CONICAL_PEAK_Z,'STR_EastConicalTower'),('spire',pl.EAST_SPIRE_XY,pl.EAST_SPIRE_PEAK_Z,'STR_EastSpireTower')]:
  pts=world(s.objects[datum]);tip=pts[pts[:,2]>pts[:,2].max()-.001].mean(0)
  delta=tip-np.r_[xy,z]
  assert abs(delta-ref).max()<.001,(name,tip,delta,ref)
  measured.append(dict(name=name,tip=tip,translation=delta))
 return measured,ref
def strip(g,path,width=1.35):
 # Identical three-offset bearing and two-way centreline obstruction tests to the original probe.
 # Include an overhead ray for headroom at every sample.
 take=g['v'][g['f']]
 low=path.min(0)-[width+1.,width+1.,9.];top=path.max(0)+[width+1.,width+1.,4.1]
 sel=np.all(take.max(1)>=low,1)&np.all(take.min(1)<=top,1)
 ix,f=np.unique(g['f'][sel],return_inverse=True)
 tree=BVHTree.FromPolygons(g['v'][ix].tolist(),f.reshape(-1,3).tolist(),all_triangles=True)
 names=g['names'][g['ids'][sel]]
 blocks=set();samples=[];head=[]
 for i,pt in enumerate(path):
  v=path[min(i+1,len(path)-1),:2]-path[max(i-1,0),:2];t=np.array([-v[1],v[0]])/max(1.e-6,np.linalg.norm(v))
  for u in (-width,0.,width):
   x,y=pt[:2]+t*u
   hit,_,idx,_=tree.ray_cast((x,y,pt[2]+2.6),(0,0,-1),10.)
   if hit is None:samples.append((i,u,-10.,'missing'))
   else:samples.append((i,u,float(hit.z-pt[2]),str(names[idx])))
   hit,_,idx,length=tree.ray_cast((x,y,pt[2]+.2),(0,0,1),2.0)
   if hit is not None:head.append((i,u,float(length+.2),str(names[idx])))
 for seq in [path,path[::-1]]:
  for p,q in zip(seq,seq[1:]):
   for h in (.35,1.2,1.8):
    v=Vector(q-p)
    if v.length<1e-6:continue
    hit,_,idx,_=tree.ray_cast(Vector(p)+Vector((0,0,h)),v.normalized(),v.length)
    if idx is not None:blocks.add(str(names[idx]))
 return dict(samples=len(samples),max_abs_dz=max(abs(s[2])for s in samples),misses=[s for s in samples if abs(s[2])>.19],centre_obstacles=sorted(blocks),headroom=head)
def reserved(s,g):
 v=world(s.objects['INT_ClockBellTower_BelfryStair'])
 a=v.min(0)+.001;b=v.max(0)-.001
 return interference(g,a,b)
def interference(g,a,b):
 # Test entire cross-section at all triangles using a separating-axis test, including face/edge crossings.
 tri=g['v'][g['f']]
 sel=np.all(tri.max(1)>a,1)&np.all(tri.min(1)<b,1)
 t=tri[sel]-(a+b)/2;half=(b-a)/2.
 names=g['names'][g['ids'][sel]]
 e=np.roll(t,-1,axis=1)-t
 keep=np.ones(len(t),bool)
 for axis in [np.cross(e[:,0],e[:,1])]+[np.cross(e[:,i],q)for i in range(3)for q in np.eye(3)]:
  p=(t*axis[:,None]).sum(-1);ext=abs(axis)@half
  keep&=(p.max(1)>=-ext-1e-8)&(p.min(1)<=ext+1e-8)
 return dict(triangles=int(keep.sum()),hits=sorted(set(names[keep].tolist())),lo=a,hi=b)
def entry(g,d):
 return {key:strip(g,np.asarray(q['points']),q['width'])for key,q in load(d/'arrival.json').items()}
def assess(s,d,design):
 from src.rear.geometry import curtain
 from src.rear.mass import xy
 from src.rear.foreground import assemble as rear
 ref=root/'src/refinement/scene.py'
 source=(P/'versions/matching17/scene.py').read_text();assert source==ref.read_text()
 sys.argv=['blender','--','solid-after',str(d)]
 # Import only the checked functions. Adapt the far clip to the locked L0 survey as for J.
 module=dict(__name__='private_reference_scene',__file__=str(ref))
 exec(compile(source.split('\nif phase == "build":')[0].replace('cam.data.clip_end = 32000 if fit else 3000','cam.data.clip_end = 32000'),str(ref),'exec'),module)
 out=d/'after'
 measured,offset=translated(s,design)
 print('ray offsets',measured,flush=True)
 rc=check.audit.SceneRaycaster(exclude_humans=True)
 locked=check.exterior_joins(rc,s['study_layers'].split(','))
 report={'route':check.audit.audit_gate2_walkthrough(check.SPEC,rc),
         'sockets':check.audit.audit_gate3_interior_sockets(check.SPEC,rc),
         'joins':check.exterior_joins(rc,s['study_layers'].split(','),east_translation=offset)}
 save(out/'promoted-datum.json',dict(locked=locked,measured=measured,translated=report['joins']))
 print('actual probes',report['route']['passed'],report['sockets']['passed'],report['joins'],flush=True)
 del rc
 g=module['structure']();np.savez(out/'geometry.npz',**g)
 paths=np.array([[*xy(x,y),z] for x,y,z in curtain.FLIGHT]);paths[:,2]-=design['step']
 probes=dict(east_postern=strip(g,paths),stair_volume=reserved(s,g))
 if (d/'arrival.json').exists():
  probes.update(entry(g,d));vol=probes['stair_volume']
  assert not vol['triangles']
  assert np.allclose(vol['hi']-vol['lo'],[5.398,5.398,41.898],atol=.00005)
  assert np.allclose((vol['hi']+vol['lo'])[:2]*.5,design['bell_center'],atol=.00005)
 elif design['mode']=='arcade':
  x,y=np.array(design['east'][1:3])+[65.,16.]
  route=np.vstack([np.linspace([65.,16.,64.],[65.,11.,64.],24,endpoint=False),np.linspace([65.,11.,64.],[x,y+5.,64.],51,endpoint=False),np.linspace([x,y+5.,64.],[x,y,64.],24)])
  probes['bell_link']=strip(g,route,.97)
  # Full width on the bridge, with the 2.2 m porticoes tested independently, above.
  probes['bell_deck']=strip(g,np.linspace([63.70,10.95,64.],[63.70,y+5.08,64.],48),2.71)
  if 'lantern' in design:
   cx,cy=design['lantern']
   via=[(65.,16.,64.),(65.,6.45,64.),(cx,cy,64.)]
   path2=np.vstack([np.linspace(a,b,64,endpoint=False)for a,b in zip(via,via[1:])]+[np.array(via[-1:])])
   probes['east_to_watch']=strip(g,path2,.98)
   probes['watch_door']=strip(g,np.linspace([cx,cy,64.],[63.48,cy,64.],63),1.29)
   probes['bell_void']=interference(g,np.array([x-2.69,y-2.69,64.10]),np.array([x+2.69,y+2.69,93.75]))
   vol=probes['stair_volume']
   assert np.allclose(vol['hi']-vol['lo'],[5.398,5.398,41.898],atol=.00005)
   assert np.allclose((vol['hi']+vol['lo'])[:2]*.5,design['lantern'],atol=.00005)
 if (d/'jetty.json').exists():probes.update(landing8(g,d))
 save(out/'placement-checks.json',probes)
 print('placed route',str(probes)[:760],flush=True)
 r=rear.probes(g,'revision')
 report['rear']=r
 ref=load(P/'J/after/checks.json')
 save(out/'checks.json',report)
 for k in ['route','sockets','joins']:
  print(k,'same as J',ref[k]==report[k],flush=True)
 for k in r:
  q=r[k]
  if q==ref['rear'].get(k):continue
  if k=='foundations':print('air',[(name,round(v['max_air'],3))for name,v in q.items()if v['max_air']>.0003],flush=True)
  elif k=='east_stairs':print('postern at original height',q['max_abs_dz'],len(q['misses']))
  else:print(k,str(q)[:240])
 matrices={view['name']:module['set_view'](view) for view in module['recipe']['views']}
 assert matrices==load(P/'J/after/solid-cameras.json')
 save(out/'solid-cameras.json',matrices)
 print('LOCKS AND PROJECTIONS verified',d.name,len(g['v']),len(g['f']),flush=True)

def landing8(g,d):
 data=load(d/'jetty.json');anc={}
 for key,pts in data.items():
  q=np.array(pts)
  a=strip(g,q,1.11)
  anc['quay_'+key]=a
  print(key,a['samples'],a['max_abs_dz'],a['centre_obstacles'],len(a['headroom']),flush=True)
 return anc
