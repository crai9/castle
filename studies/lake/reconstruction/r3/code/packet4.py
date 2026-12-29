"""Host preparation for saved proposals. Each ticket pins both untouched inputs and outputs by digest."""
from metrics4 import *
from datum3 import p as actualStations
from src.refinement.run import load_recipe,digest
from hashlib import sha256
from src.greybox import promoted_layout as pl
def matter(d,mode):
 for side in ['before','after','packet']:(d/side).mkdir(parents=True,exist_ok=True)
 prev=read(R/'J/recipe.json')
 obj=dict(build='candidate',feature='lake_recon3_'+d.name.lower(),baseline=str((R/'J/candidate.blend').relative_to(repo)),render_profile='rear',rear_probes=True,views=prev['views'])
 dump(d/'inspection.json',obj);r=load_recipe(d/'inspection.json')
 r.update(baseline_sha256=digest(R/'J/candidate.blend'),source_sha256=digest(R/'J/layout.blend'),reference_sha256=prev['reference_sha256'],replant=False)
 dump(d/'recipe.json',r)
 dump(d/'design.json',dict(mode=mode,anchors=actualStations,east=(H3 if mode=='arcade'else H2),keys=xlabels,step=16. if mode=='arcade' else 0,poses=TEST,arena=B,units='metres'))
def stash(d,stem,payload):
 path=d/'packet'/(stem+'.npz');np.savez(path,**payload)
 return dict(file=path.name,sha256=digest(path))
def basic(k,o,dest,mat):
 key='a'+str(len(mat))
 spec={f:v for f,v in o.items() if not isinstance(v,np.ndarray)}
 for x0 in ('v','f','mi','smooth','sel'):
  if x0 in o and o[x0] is not None:
   dest[key+'_'+x0]=o[x0];spec[x0]=key+'_'+x0
 mat[k]=spec
def projectionTrees(g):
 # Grey tree controls and their four original crowns move as complete matching pairs.
 j=detail();raw=np.load(M/'J-candidate-raw.npz');k='FOL_Backdrop_North'
 pt=raw[k+'_Trunks'].reshape(4,16,3).mean(1)
 dz=Field(g,bed)(pt)-Field(j,bed)(pt);b={}
 for name in [k,k+'_Trunks']:
  q=raw[name].copy().reshape(4,-1,3);q[:,:,2]+=dz[:,None];b[name]=q.reshape(-1,3)
 return b
def filterGrey(b):
 e=Store(True)
 for k,q in b.data.items():
  structural=[z for z in q if not z[-1]]
  if structural:e.data[k]=structural
 return e
def inside(d,mode,grey,b,ctl,plants,*,movement=None,forms=None,relocate=None,supplement=None):
 stem='layout' if grey else 'candidate'
 pck={};spec={};files=[];rec={}
 c=catalogue(grey)
 src={**dict(np.load(M/f'J-{stem}-raw.npz')),**dict(np.load(M/f'J-{stem}-extra.npz'))}
 if supplement is not None and not grey:
  assert not set(src).intersection(supplement)
  src.update(supplement)
 delta=movement or edited4(mode)
 kept=set(c);names={}
 seen=[]
 for k,prop in c.items():
  if relocate and k in relocate:
   spec[k]=dict(op='translate',name=k,delta=relocate[k]);continue
  if k.startswith('L3_'):
   spec[k]=dict(op='retire');kept.remove(k);continue
  if k not in src:continue
  orig=src[k];v=orig
  if k=='TER_DistantValley':v=finer(grey)['v']
  # Never operate on a previously edited file.
  if k in ctl:w,sel,name=ctl[k],None,k
  else:w,sel,name=delta(k,v,grey,mode)
  if name==k and sel is None and np.array_equal(w,orig):continue
  if sel is not None:
   edge=sel[src[k+'_f']]
   assert np.all(edge.all(1)==edge.any(1)),k
  if w is None:
   spec[k]=dict(op='retire');kept.remove(k);continue
  if name!=k:
   assert name not in kept;kept.remove(k);kept.add(name)
  assert prop['vertices']==len(orig) and prop['links']==1 and not prop['modifiers']
  if k=='TER_DistantValley':
   valley=dict(finer(grey));valley['v']=w
   basic(k,dict(op='terrain',name=name,**valley),pck,spec)
  else:
   basic(k,dict(op='put',v=w,sel=sel,name=name,baseCount=len(orig)),pck,spec)
 if not grey:
  for k,v in plants.items():
   if k not in c or len(v)!=c[k]['vertices']:raise ValueError((k,v.shape))
   assert c[k]['links']==1 and k not in spec,k
   basic(k,dict(op='plant',v=v,name=k,baseCount=len(v)),pck,spec)
 files.append(stash(d,stem+'-edit',pck));pck={}
 additions={}
 for a in (forms(grey) if forms else pieces4(mode,grey))+[filterGrey(b) if grey else b]:
  for name,q in a.arrays():
   assert name not in kept and name not in additions,name
   assert len(name)<=62
   # Sane stored precision, including tiny lights.
   v=q['v'].astype(np.float32);tri=v[q['f']]
   h=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
   assert np.min(h)>1e-11,(name,np.min(h))
   basic(name,dict(op='new',**q),pck,additions)
   seen.append([name,q['solids'],len(q['v']),len(q['f']),q['volume'],q['min_area'],q['decor'],*q['v'].min(0),*q['v'].max(0)])
 files.append(stash(d,stem+'-add',pck))
 table(d/(stem+'-new.csv'),'name,closed_parts,vertices,triangles,volume_m3,min_triangle_m2,detail_only,x_min,y_min,z_min,x_max,y_max,z_max',seen)
 index=dict(stem=stem,mode=mode,source=digest(R/'J'/(stem+'.blend')),design=digest(d/'design.json'),edits=spec,additions=additions,artifacts=files)
 dump(d/'packet'/(stem+'.json'),index)
 print('prepared',stem,len(spec),'edits',len(additions),'new groups',sum(t[1]for t in seen),'solid parts',sum(t[3] for t in seen),'faces')
def pack(name,mode,tag=None,grove=False):
 d=R/name;assert not (d/'candidate.blend').exists() and not (d/'layout.blend').exists()
 matter(d,mode)
 if not tag:tag=name
 g,b=base4(mode,tag)
 t=combine(g,b.model())
 ctl=projectionTrees(t)
 if not (M/(tag+'-forest.npz')).exists():forest4(t,mode,tag)
 plants=dict(np.load(M/(tag+'-forest.npz')))
 if grove:
  from grove4 import extras
  extras(t,plants,tag,d,mode)
 for grey in [True,False]:inside(d,mode,grey,b,ctl,plants)
if __name__=='__main__':pack(*sys.argv[1:])
