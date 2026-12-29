"""Post-build measurements on real reopened Blender surfaces, no generating primitives used as answers."""
from solid7 import *
import basin3, stadium3 as stad
from src.refinement.run import digest
def vv(t,k):return t['v'][indices(t,k)]
bear={'R3_Quay_Post':('R3_Quay_Planks',),'R3_BelfryFoot_Plinth':('R3_BelfryFoot_Foundation',),'STR_ClockBellTower':('R3_BelfryFoot_Plinth','R3_BelfryFoot_Collar'),'R3_Field_Base':('R3_Field_Foot',),'R3_Orangery_Plinth':('R3_Orangery_Base',),'R3_Transverse_Apron':('R3_ClockCourt_Walk','R3_Transverse_Floor'),'R3_Watch_Base':('R3_Watch_Plinth',),'R3_Watch_Plinth':('R3_Watch_Foot',),'West_S09_Pier':('West_S09_Toe','West_S09_Belt','West_S09_Face')}
def support(t):
 terrain=loads4(t)
 for k,u in terrain.items():
  if u['min']>-.002:continue
  src=bear[k];v=vv(t,k)
  base=v[v[:,2]<v[:,2].min()+.001]
  # Resolve concrete or plinth directly underneath projecting ledges.
  f=Field(t,lambda n:n in src)
  q=f(base)-base[:,2]
  reach=sum(q>=-.002)
  u.update(bearing=src,bottom_samples_touching=reach,corner_count=len(base),best=q.max(),worst_bearing=q.min())
  if reach<len(base):
   print(k,'directly supported',(reach,len(base)),q.min(),q.max())
   mask=np.flatnonzero(t['names']==k)[0]
   tri=t['v'][t['f'][t['ids']==mask]]
   floor=tri[tri[:,:,2].max(1)<base[0,2]+.001]
   inside=floor.mean(1)
   delta=f(inside)-inside[:,2]
   u.update(internal=len(inside),supported_inside=sum(delta>=-.002))
   print('  face centres',len(inside),sum(delta>=-.002))
  assert reach>0 or u.get('supported_inside',0)>0,k
 return terrain
def seats(g):
 out={};f=Field(g,lambda n:n in ('R3_Field_Treads','R3_Field_Deck','R3_Field_HillDeck','R3_Field_Walk','R3_Field_Turf','R3_Field_Access','R3_Field_Row','R3_Field_Seat','R3_Field_Plank'))
 pts=[];spans=[]
 for side in [-1,1]:
  scale=1.5 if side<0 else 1.
  nr=int(12*scale);dt=.38/scale
  for j in range(16):
   a=-stad.Q+j*stad.pitch
   if j in (1,5,10,14):
    for u in (.27,.50,.73):
     t=a+stad.pitch*u
     line=[stad.p3.xy(t,5.50-2.*dt+dt*(i+.50),side) for i in range(nr*2+2)]
     spans.append((len(pts),len(line)));pts.extend(line)
  for j in [0,2,3,4,6,7,8,9,11,12,13,15]:
   t=-stad.Q+(j+.25)*stad.pitch
   seat=[stad.p3.xy(t,5.50+2.*dt*(i+.81),side)for i in range(nr)]
   z=f(seat)
   out[str(side)+' at '+str(j)]=dict(rows=len(z),deviation=np.max(abs(np.diff(z)-.36)))
 # 10 treads plus threshold and outer landing at north end
 for u in [-1.45,0.,1.45]:
  line=[stad.p3.at(-stad.T-a,u)for a in [3.86]+[(i+.5)*.34+4.18 for i in range(10)]+[9.3]]
  spans.append((len(pts),len(line)));pts.extend(line)
 z,n,q=f(pts,True);rise=[];width=[];bad=[]
 for start,count in spans:
  sl=slice(start,start+count);dz=abs(np.diff(z[sl]))
  if count==12:dz=dz[:-1]
  if abs(dz-.18).max()>.001:bad.append((start,count,z[sl],n[sl]))
  rise.extend(dz);width.extend(np.linalg.norm(np.diff(np.array(pts[sl]),axis=0),axis=1))
 print('aisle',len(z),len(bad),min(rise),max(rise),'run',min(width),'seating error',max(a['deviation']for a in out.values()))
 if bad:print(str(bad[0])[:521])
 res=dict(lines=len(spans),samples=len(z),count_rise=len(rise),min_rise=min(rise),max_rise=max(rise),min_run=min(width),invalid=len(bad),seating=out)
 return res
def oval(g):
 stats=basin3.wet(g)
 soil=Field(g,bed);limit={}
 for n in ['Turf','Walk','Deck','HillDeck','Access','Gallery']:
  q=vv(g,'R3_Field_'+n);q=q[q[:,2]>0]
  h=soil(q)-q[:,2]
  limit[n]=dict(probes=len(q),invasion=int((h>.001).sum()),tightest=-h.max())
 for k in limit:assert limit[k]['invasion']==0,(k,limit[k])
 return dict(water_clearance_min=stats[:,-1].min(),depth_probes=len(stats),terrain=limit,treads=seats(g))
def readymodel(folder):
 d=R/folder;rep={};out=d/'after'
 for typ in ['candidate','layout']:
  meta=read(d/(typ+'-edits.json'));orig=read(R/'J'/(typ+'-edits.json'))
  assert digest(d/(typ+'.blend'))==meta['sha256']
  assert meta['source']==orig['sha256'] and meta['locks']==orig['locks']
  assert not meta['duplicates']
  rep[typ]=dict(sha256=meta['sha256'],locks=len(meta['locks']),untouched=len(meta['unchanged']),changed_and_new=len(meta['new']),removed=len(meta['removed']),duplicate_groups=len(meta['duplicates']))
  g=detail(folder,typ=='layout')
  rep[typ]['oval']=oval(g)
  rep[typ]['support']=support(g)
  assert rep[typ]['oval']['treads']['invalid']==0
  assert rep[typ]['oval']['water_clearance_min']>4.0
  a=stad.p3
  q=[a.at(-66.51,u)for u in np.linspace(-1.72,1.72,21)]
  heights=stad.FF-1.80-Field(g,bed)(q)
  rep[typ]['outer_landing_to_soil_m']=[heights.min(),heights.max()]
  assert max(abs(heights))<.04
  if typ=='layout':
   layout=read(d/'layout-walk.json')
   assert layout['route']['passed']and layout['sockets']['passed']and layout['stair_volume']['triangles']==0
   alias=vv(g,'TER_RearCrossingBank');Δ=abs(alias-rock).max()
   assert Δ<.00004
   rep[typ]['alias_terrain_max_error']=Δ
   rep[typ]['walk']=layout['route']['samples_checked'];rep[typ]['sockets']=layout['sockets']['sockets_passed']
  else:rock=vv(g,'P3_RockHill').copy()
  if typ=='candidate':
   tag=read(d/'design.json')['stand'];rec=np.load(M/(tag+'-trees.npz'));q=rec['pos']
   water=Field(g,lambda n:n=='L2_Water')(q)
   error=Field(g,bed)(q)-q[:,2]
   plants=dict(count=len(q),min_embed=error.min(),flooded=int((error+q[:,2]<water+.15).sum()),plan=Counter(rec['how'].tolist()),bank=read(d/'bank-roots.json'),grove=read(out/'grove.json'))
   print('plants',plants)
   assert not plants['flooded'] and plants['min_embed']>.26 and not plants['bank']['final_wet'];rep['plants']=plants
   rep['eyes']={}
   for name,p in TEST.items():
    top=Field(g,bed)(p)[0];rep['eyes'][name]=p[2]-top
   print('eyes',rep['eyes'])
   # Check the unobstructed foreground of the 1683 px lawn camera.
   f,z=raster_faces(g,*cam5('below',1683));ids=np.r_[g['ids'],-1][f]
   nv=np.r_[g['names'],np.array(['sky'])]
   sel=np.char.startswith(nv,'TER_R3_Estuary')[ids]
   assert not sel.any();rep['lawn_estuary_pixels']=int(sel.sum());print('foreground overlap',sel.sum())
 checks=read(out/'checks.json');extra=read(out/'placement-checks.json');r=checks['rear']
 for category in ['route','sockets','joins']:assert checks[category]['passed'],category
 assert read(out/'solid-cameras.json')==read(R/'J/after/solid-cameras.json')
 assert not any(r['door_blockers'].values())
 assert min(r['range_wall_intersections'].values())>0 and r['east_wing_return_overlap_tris']>0
 assert max(u['max_air'] for u in r['foundations'].values())<.001
 seen={};sensitivity={}
 for k,v in {**r,**extra}.items():
  if not isinstance(v,dict):continue
  if 'max_abs_dz'in v:
   if k=='east_stairs':
    sensitivity.update(unmoved_east_stairs=([v['samples'],len(v['misses'])]));continue
   assert not v['misses']and not v['centre_obstacles'] and not v.get('headroom'),(k,v)
   seen[k]=dict(samples=v['samples'],error=v['max_abs_dz'])
  elif 'triangles'in v:assert not v['triangles'],v
 rep['route']=dict(main=checks['route']['samples_checked'],sockets=checks['sockets']['sockets_passed'],joins=len(checks['joins']['probes']),door_blockers=sum(len(v)for v in r['door_blockers'].values()),rear_foundations=len(r['foundations']),rear_passage=seen,datum=sensitivity,bridge={k:dict(width=v['width_m'],head=v['head_m'])for k,v in r['bridge_sections'].items()})
 dump(out/'assay.json',rep)
 print(folder,'checked',sum(u['samples']for u in seen.values()),'rear / new probes')
 return rep
if __name__=='__main__':
 for k in sys.argv[1:]:readymodel(k)
