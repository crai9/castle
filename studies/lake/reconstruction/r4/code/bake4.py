"""Blender. Reapply the frozen mesh edits to each Q scene separately. Verify each file after reopen."""
from pathlib import Path
import sys
N4=Path(__file__).resolve().parents[1]
if N4.parent.name=='recon4':N4=N4.parent
sys.path[:0]=[str(N4.parent/'recon3/code'),str(N4/'code')]
from assemble8 import *
import assemble8
from src.refinement.render_worker import check_device
from routes19 import actual19
from assess11 import entry
from src.rear.geometry import curtain
from src.rear.mass import xy
from collections import defaultdict
from types import SimpleNamespace
from keys4 import code
oldmat=assemble8.mat
def material(k,grey):
 if not grey and 'R3 • '+k in bpy.data.materials:return bpy.data.materials['R3 • '+k]
 return oldmat(k,grey)
assemble8.mat=material
def weather(s,spec):
 for k in spec['additions']:
  if k.startswith('STUDY_Foliage'):continue
  slots=s.objects[k].data.materials
  for j,m in enumerate(slots):
   if 'R3 • Weathered '+m.name in bpy.data.materials:slots[j]=bpy.data.materials['R3 • Weathered '+m.name]
 obj=s.objects['R3_S04_Lights']
 for i,m in enumerate(obj.data.materials):
  if m.name=='Rear_WarmGlass':obj.data.materials[i]=bpy.data.materials['MAT_Greybox_Glass_Window']
 for v in s.objects:
  if v.type=='MESH' and v.name.startswith('R4_'):
   v['landmark_id']=code(v.name,s['r4_variant'])
def forest(s,d,check=False):
 from mathutils import Matrix
 import planting
 pairs=load(d/'design.json')['r4'].get('trees',[])
 for site in pairs:
  a,b=site['wood'],site['leaves']
  src=[s.objects[n] for n in (a,b)]
  target=planting.place(site,*[world(t) for t in src])
  for t,q,tag in zip(src,target,['Wood','Leaves']):
   k='STUDY_Foliage_'+tag+'_R4_Slope_'+site['code']
   if not check:
    assert k not in s.objects
    tr=t.copy();tr.name=k
    tr.matrix_world=Matrix(planting.affine(site))@t.matrix_world
    tr['source_tree']=t.name
    tr['r4_plant_anchor']=site['surface_xyz']
    t.users_collection[0].objects.link(tr)
   else:
    tr=s.objects[k];assert tr.data==t.data
    err=np.max(np.abs(world(tr)-q))
    assert err<.0003,(k,err)
 if pairs:print('Checked planting' if check else 'Planted',len(pairs),'whole pairs',flush=True)
def signature(s):return {o.name:fingerprint(o)for o in s.objects}
def produce(d,stem):
 grey=stem=='layout';spec=load(d/'packet'/(stem+'.json'))
 src=N4/'inputs/Q'/(stem+'.blend');dst=d/(stem+'.blend');original=load(N4/'measure'/('raw-'+stem+'.json'))
 assert sha(src)==original['scene']==spec['source'] and spec['design']==sha(d/'design.json')
 if dst.exists():
  rec=load(d/(stem+'-edits.json'))
  assert rec['sha256']==sha(dst) and rec['packet']==sha(d/'packet'/(stem+'.json'))
  s=open3(dst);check_device(s,'METAL');assert locks(s)==original['locks']
  assert signature(s)==dict(rec['unchanged'],**rec['new'])
  print('REOPEN',dst,flush=True)
  return s
 s=open3(src);check_device(s,'METAL')
 base=signature(s);pins=locks(s);assert pins==original['locks'] and base==original['signature']
 assert s.unit_settings.scale_length==1.0
 s['r4_variant']=d.name
 print('EDIT',stem,len(spec['edits']),len(spec['additions']),flush=True)
 changed=assemble8.apply(s,d,stem,spec,grey)
 if not grey:weather(s,spec);forest(s,d)
 bpy.context.view_layer.update()
 if not grey:forest(s,d,True)
 sig=signature(s)
 assert pins==locks(s)
 actual={n:x for n,x in sig.items()if x!=base.get(n)}
 unchanged={n:x for n,x in sig.items()if x==base.get(n)}
 removed=sorted(set(base)-set(sig))
 assert all(n in spec['edits']for n in removed)
 assert all(n in spec['edits']or n in spec['additions']or n in changed or n.startswith('STUDY_Foliage_')for n in actual)
 assert all(n in sig and sig[n]==key for n,key in base.items()if n not in spec['edits'])
 dup=defaultdict(list)
 for k,v in sig.items():
  if s.objects[k].type=='MESH':dup[v].append(k)
 dup=[v for v in dup.values()if len(v)>1 and any(q in actual for q in v)]
 assert not dup,dup[:5]
 print('EDITED',stem,len(actual),len(unchanged),len(removed),flush=True)
 rec=dict(source=sha(src),changed=sorted(actual),unchanged=unchanged,new=actual,removed=removed,duplicates=dup,design=spec['design'],locks=pins,packet=sha(d/'packet'/(stem+'.json')))
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
 rec['sha256']=sha(dst);save(d/(stem+'-edits.json'),rec)
 s=open3(dst);check_device(s,'METAL')
 assert locks(s)==pins and signature(s)==sig
 assert sha(src)==original['scene'] and s.unit_settings.scale_length==1.
 print('REOPENED',stem,len(sig),'objects',len(pins),'camera locks',flush=True)
 return s
def module(d):
 ref=root/'src/refinement/scene.py'
 ctx=dict(__name__='private_scene',__file__=str(ref))
 old=sys.argv
 try:
  sys.argv=['blender','--','solid-after',str(d)]
  source=ref.read_text().split('\nif phase == "build":')[0].replace('cam.data.clip_end = 32000 if fit else 3000','cam.data.clip_end = 32000')
  exec(compile(source,str(ref),'exec'),ctx)
 finally:sys.argv=old
 return ctx
def modelcheck(g,d,stem):
 q=dict(np.load(d/('expected-'+stem+'.npz')))
 def stats(g):
  ix=np.bincount(g['ids'],minlength=len(g['names']));start=np.cumsum(np.r_[0,ix])
  return {k:(int(ix[j]),g['v'][g['f'][start[j]:start[j+1]].ravel()].reshape(-1,3))for j,k in enumerate(g['names'])if ix[j]>0}
 aa,bb=stats(g),stats(q)
 different=sorted(set(aa)^set(bb))
 print('REPLAY',len(aa),len(bb),'delta',different[:18],flush=True)
 assert not different
 bad=[];worst=0.
 for k,(n,v)in aa.items():
  m,w=bb[k]
  if m!=n:bad.append((str(k),n,m));continue
  err=max(np.max(abs(v.min(0)-w.min(0))),np.max(abs(v.max(0)-w.max(0))))
  worst=max(err,worst)
  if err>.00025:bad.append((str(k),float(err)))
 print('max extent error',worst,'bad',bad[:9],flush=True)
 assert not bad,bad[:8]
 return dict(objects=len(aa),max_extent_discrepancy_m=float(worst),faces=len(g['f']))
def checks(s,d,stem):
 grey=stem=='layout';name='grey'if grey else 'detail'
 design=load(d/'design.json')
 if not grey:forest(s,d,True)
 mod=module(d)
 measured,offset=translated(s,design)
 out=d/'after'
 if not grey:
  mod['diagnose'](out)
  r=load(out/'checks.json');g=dict(np.load(out/'geometry.npz'))
  print('REAR foundations',[(k,round(v['max_air'],3))for k,v in r['rear']['foundations'].items()if v['max_air']>.001],flush=True)
  matrices={v['name']:mod['set_view'](v)for v in mod['recipe']['views']}
  assert matrices==load(P/'J/after/solid-cameras.json')
  save(out/'solid-cameras.json',matrices)
 else:
  rc=check.audit.SceneRaycaster(exclude_humans=True)
  r=dict(route=check.audit.audit_gate2_walkthrough(check.SPEC,rc),sockets=check.audit.audit_gate3_interior_sockets(check.SPEC,rc))
  del rc
  g=evaluated_triangles(s,bpy.context.evaluated_depsgraph_get())
 np.savez(d/(name+'.npz'),**g)
 print('CHECKS',stem,[(k,t.get('passed'))for k,t in r.items()if isinstance(t,dict)],flush=True)
 r['source_check']=modelcheck(g,d,stem)
 r['stair_volume']=reserved(s,g)
 r['stair_flights']=actual19(g,load(d/'stairs19.json'))
 paths=np.array([[*xy(x,y),z]for x,y,z in curtain.FLIGHT]);paths[:,2]-=design['step']
 route=dict(east_postern=strip(g,paths))
 route.update(landing8(g,d));route.update(entry(g,d))
 for k,v in load(d/'gallery.json').items():route[k]=strip(g,np.asarray(v),.752 if k=='ivy_north'else .98)
 r['passages']=route
 save(d/(stem+'-checks.json'),r)
 print('stairs',[(k,t['issues'],t['blocked'])for k,t in r['stair_flights'].items()if t['issues']or t['blocked']][:3],flush=True)
 print('PASSAGE',[(k,round(a['max_abs_dz'],3),a['centre_obstacles'],len(a['headroom']))for k,a in route.items()if a['max_abs_dz']>=.01 or a['headroom']or a['centre_obstacles']],flush=True)
 assert r['route']['passed'] and r['sockets']['passed'] and r['route']['samples_checked']==825
 if not grey:assert r['joins']['passed']
 assert not r['stair_volume']['triangles'] and not any(a['issues'] or a['blocked']for a in r['stair_flights'].values())
 assert not any(a['max_abs_dz']>=.01 or a['headroom']or a['centre_obstacles']for a in route.values())
 print('FINAL MODEL CHECK',stem,'passages',len(route),'samples',sum(a['samples']for a in route.values()),flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 gpu()
 for label in args:
  label,_,single=label.partition('/')
  d=N4/label
  for stem in ([single] if single else ['layout','candidate']):
   scene=produce(d,stem)
   checks(scene,d,stem)
