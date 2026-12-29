"""Freeze one host construction for both Blender and mesh inspection. Source is corrected Q."""
from edit4 import *
from functools import partial
from collections import defaultdict
import sys,math
import lantern4,curve4,portals4,bear4,ivy_cross,night_trial
from path4 import sw
from mason3 import Store
D4=N/'code'
first=dict(placement=[39.,12.64,106.35,.60,math.radians(-18.4),62.],new_sconces=True)
def design(label):
 if label=='R':return first
 import lantern_porch4,planting,winter_bearing4
 west=list(winter_bearing4.PLACEMENT)
 middle=dict(new_sconces=True,backrange=True,terraces=True,trees=planting.sites())
 renovated=dict(middle,bridgehood=True,northseat=True)
 if label=='Z2':
  return dict(design('Z'),saddle=False,placement=design('T')['placement'],left_drum=True)
 if label=='Z':return dict(design('Y'),garden='seat',west_panel=True,blank_light=True)
 if label=='Y':
  import pocket4
  opts=design('X')
  return dict(opts,corner=True,bridge_socket=True,pocket=True,trees=pocket4.revised(opts['trees']))
 if label=='X':
  return dict(design('V'),stepped=True,upper_levels=True)
 if label=='V':
  return dict(design('U'),seated_keep=True,southern_ridge=True,oval=True,tiers=0.)
 if label=='U':
  import winter_saddle4
  return dict(renovated,placement=list(winter_saddle4.PLACEMENT),saddle=True,levels=True,slots=True,mi_green=True,trees=read(D4/'six.json')['sites'])
 if label=='T':return dict(renovated,placement=read(M/'east-finalists.json')[1]['param'])
 return {'S':dict(middle,placement=list(lantern_porch4.PLACEMENT),porch=True),
         'W':dict(middle,placement=west,winter_bearing=True)}[label]
def binder(grey,opt):
 gallery=curve4
 if opt.get('levels'):
  import curve5
  gallery=curve5
 if opt.get('stepped'):
  import curve6
  gallery=curve6
 ops=[gallery.remove,portals4.cut,bear4.edit,partial(lantern4.remap,key=opt['placement'])]
 if opt['new_sconces']:ops.append(night_trial.edit)
 cr=bear4.build(grey)
 if opt.get('blank_light'):
  import chimney_blind4
  cr=chimney_blind4.filter_store(cr)
 pieces=[gallery.build(grey),portals4.build(grey),lantern4.trial('empty',grey),cr,ivy_cross.build(grey)]
 if opt.get('garden'):
  import garden_r4
  ops.append(partial(garden_r4.edit,option=opt['garden']))
  pieces.append(garden_r4.build(grey,opt['garden']))
 if not grey and opt.get('left_drum'):
  import left_r4
  ops.append(left_r4.edit)
  pieces.append(left_r4.build(grey))
 if not grey and opt.get('west_panel'):
  import clock_west
  pieces.append(clock_west.build(False))
 if opt.get('bridge_socket'):
  import skybridge_bed4
  pieces.append(skybridge_bed4.build(grey))
 if grey and opt.get('bridge_socket'):
  import skybridge_socket4
  pieces.append(skybridge_socket4.build())
 if not grey and opt.get('pocket'):
  import pocket4
  pieces.append(pocket4.stones())
 if opt.get('upper_levels'):
  import north_levels
  ops.append(north_levels.edit)
  upper=north_levels.build(grey)
  if upper:pieces.append(upper)
 if opt.get('southern_ridge'):
  import ridge4
  ops.append(ridge4.edit)
 if opt.get('seated_keep'):
  import lawn_seated4
  ops.append(lawn_seated4.edit)
  pieces.append(lawn_seated4.build(grey))
 if opt.get('oval'):
  import oval4
  ops.append(partial(oval4.edit,drop=opt['tiers']))
  pieces.append(oval4.build(grey))
 if opt.get('bridgehood'):
  import ivy_hood
  pieces.append(ivy_hood.build(grey))
 if opt.get('northseat'):
  import north_flashed
  ops.append(north_flashed.edit)
  pieces.append(north_flashed.build(grey))
 if opt.get('slots'):
  import north_slots
  ops.append(north_slots.edit)
  pieces.append(north_slots.build(grey))
 if opt.get('saddle'):
  import winter_saddle4
  ops.append(winter_saddle4.edit)
  pieces.append(winter_saddle4.build(grey))
 if opt.get('winter_bearing'):
  import winter_bearing4
  ops.append(winter_bearing4.edit)
  pieces.append(winter_bearing4.build(grey))
 if opt.get('porch'):
  import lantern_porch4
  pieces.append(lantern_porch4.build(grey))
 if opt.get('backrange'):
  import ivy_middle
  pieces.append(ivy_middle.build(grey))
 if opt.get('terraces'):
  import wall_trial
  ops.append(wall_trial.edit)
  pieces.append(wall_trial.build(grey))
 return ops,pieces
def ivy(opt):
 import climber10 as creeper
 old=creeper.straightface
 def mount(xy):
  p,n,t=old(xy)
  k,z=xy.T
  nr=(p[:,:2]-creeper.s.O)@creeper.s.out
  s=(k-4.455)*1.156+.284
  # The main stem starts on the arched end pier and is pinned up to the crest.
  s=np.interp(z,[68.,75.,77.,82.,87.],[.13,.15,.15,.65,1.])*s
  depth=nr+.503
  if opt.get('stepped'):
   import crown6
   depth=crown6.ivy_depth(z,depth)
  pos=sw.pos(np.clip(s,0,sw.L),-depth)
  axis=sw.pos(s,1)-sw.pos(s,0)
  return np.c_[pos,z],np.c_[-axis,np.zeros(len(p))],np.c_[axis[:,1],-axis[:,0],np.zeros(len(p))]
 round_old=creeper.roundface
 if opt.get('corner'):
  import ivy_corner,crown6
  creeper.roundface=lambda xy:ivy_corner.corner(round_old(xy),sw,crown6)
 creeper.straightface=mount
 try:
  b=Store(False);creeper.climb(b)
 finally:creeper.straightface=old;creeper.roundface=round_old
 return {k:v for k,v in b.arrays()if 'IvyOriel' in k}
def collect(label,opt,grey,savepacket=True):
 stem='layout'if grey else'candidate'
 d=N/label;out=d/'packet';out.mkdir(exist_ok=True,parents=True)
 reg=read(M/('raw-'+stem+'.json'));path=M/('raw-'+stem+'.npz')
 assert sha(path)==reg['data'] and reg['scene']==sha(I/'Q'/(stem+'.blend'))
 edits={};add={};arr={};aux={};g=geometry('Q',grey)
 ops,parts=binder(grey,opt)
 planned=merge(transform(g,ops,grey),*parts)
 assert all(code(k,label)for k in planned['names']),[k for k in planned['names']if not code(k,label)]
 print(stem,'planned',len(planned['names']),len(planned['f']),flush=True)
 np.savez(d/('expected-'+stem+'.npz'),**planned)
 save(M/(label+('-layout'if grey else '-detail')+'.json'),{k:[a,b]for k,a,b in bounds(planned)})
 def pack(data,x):
  k='b'+str(len(data));data[k]=x;return k
 with np.load(path)as raw:
  for k in raw.files:
   if k not in ('TER_R3_SouthRange','STR_MachicolatedKeep','STUDY_Range_GardenArcade','STR_GardenArcade') and not k.startswith(('R3_','P3_High','P3_RetainingWalls','P4_','STUDY_Slate_','STR_Rear','STUDY_Skyline','STR_Arched')):continue
   v=raw[k];x=v;n=k;keep=None
   for op in ops:
    x,ok,n=op(n,x,grey)
    if ok is not None:keep=ok if keep is None else keep&ok
    if n is None:break
   if n is None:
    edits[k]=dict(op='retire');continue
   if keep is None and n==k and np.array_equal(v,x):continue
   item=dict(op='put',baseCount=len(v),name=n,v=pack(arr,x))
   if keep is not None:item['sel']=pack(arr,keep.astype(bool))
   edits[k]=item
 packed=defaultdict(list)
 for t in parts:
  for k,it in t.data.items():packed[k].extend(it)
 total=Store(grey);total.data=packed
 new=dict(total.arrays())
 if not grey:
  cr=ivy(opt)
  for k in cr:
   assert k in reg['signature']
   edits[k]=dict(op='retire')
  new.update(cr)
  if opt.get('mi_green'):
   import ivy_middle_green
   green=ivy_middle_green.additions()
   assert not set(new)&set(green)
   new.update(green)
 for k,q in new.items():
  assert k not in reg['signature'] or edits[k]['op']=='retire',k
  entry={a:pack(aux,np.ascontiguousarray(q[a]))for a in ('v','f','mi')}
  entry.update({a:q[a] for a in ('solids','decor','mats')})
  add[k]=entry
 files=[]
 for key,data in [('edits',arr),('new',aux)]:
  path=out/(stem+'-'+key+'.npz');np.savez(path,**data);files.append(dict(file=path.name,sha256=sha(path)))
 paths=dict(source=reg['scene'],design=sha(d/'design.json'),edits=edits,additions=add,artifacts=files)
 save(out/(stem+'.json'),paths)
 print('packet',stem,len(edits),len(new),sorted(set(a for q in new.values()for a in q['mats'])),flush=True)
def freeze(label):
 d=N/label
 assert not any((d/(k+'.blend')).exists() for k in ['candidate','layout']),label
 opt=design(label)
 data=read(R/'Lantern19/design.json')
 data.update(variant=label,r4=opt)
 save(d/'design.json',data)
 for name in ('arrival','gallery','stairs19','jetty'):
  q=read(R/'Lantern19'/(name+'.json'))
  if name=='stairs19':
   for pt in q['courtSteps']['points'][:-1]:pt[1]=153.23+(pt[1]-153.23)*(.266/.321)
  if name=='arrival':
   w=q.pop('watch_sill');pts=[p for p in w['points'] if p[0]>=39.69]
   q['side_lookout']=dict(points=pts,width=w['width'])
  if name=='gallery':q['ivy_north']=[[x,y,79.989] for x,y in sw.C[::5]]
  save(d/(name+'.json'),q)
 views=read(R/'J/recipe.json')
 views.update(feature='r4_'+label.lower(),baseline=str((I/'Q/candidate.blend').relative_to(root)),build='candidate',candidate_east_translation_m=data['east'][5:8],baseline_east_translation_m=data['east'][5:8],baseline_sha256=sha(I/'Q/candidate.blend'))
 views.pop('source_sha256',None)
 save(d/'recipe.json',views)
 (d/'after').mkdir(exist_ok=True)
 for grey in [True,False]:collect(label,opt,grey)
 (d/'code').mkdir(exist_ok=True)
 for f in D4.glob('*.py'):shutil.copyfile(f,d/'code'/f.name)
 for fn in ['pair.json','sites.json','six.json','pocket.json']:shutil.copyfile(D4/fn,d/'code'/fn)
 save(d/'code'/'sha.json',{f.name:sha(f)for f in (d/'code').glob('*.py')})
if __name__=='__main__':
 for x in sys.argv[1:]:freeze(x)
