from watergate9 import *
from picks10 import eye
from view9 import sheets9,boards9
from src.refinement.run import digest
from wooded4 import preview
g='Gallery10'
def install10():
 install()
 if g not in ss.sets:ss.sets.append(g);ss.labels.append('G   /   Gallery')
 gate['ivyring']=eye
 namebase['ivyring']='ivy';names5['ivyring']='Oriel · eight bays'
def foliage(d):
 f=d/'packet/candidate.json';spec=read(f)
 bags=[]
 if not (d/'palette.json').exists():return None
 with np.load(d/'packet'/spec['artifacts'][1]['file']) as a:
  for k,rec in spec['additions'].items():
   if not k.startswith('STUDY_Foliage_'):continue
   v=a[rec['v']];tris=a[rec['f']];mi=a[rec['mi']];key=np.argsort(mi)
   bags.append(dict(names=np.array([k+'__'+s for s in rec['mats']]),v=v,ids=mi[key].astype(np.int32),f=tris[key]))
 return combine(*bags)if bags else None
def enriched(folder):
 g0=detail(folder);d=R/folder
 tag=read(d/'design.json')['stand']if folder!='J'else ''
 v=dict(np.load(M/(tag+'-forest.npz'))) if tag else {}
 woods=replace_forest(dict(np.load(M/'J-trees.npz')),v)
 if tag:woods=combine(woods,preview(dict(np.load(d/'packet/grove.npz'))))
 extras=foliage(d) if (d/'palette.json').exists()else None
 if extras:woods=combine(woods,extras)
 return g0,combine(g0,woods,mountains())
def vegetated(folder,keys):
 # Assemble actual leaves as well as opacity-conservative cards in the background.
 d=R/folder;palette=read(d/'palette.json')if (d/'palette.json').exists()else {}
 source=Path(cc.__file__).read_text().split(' f=combine(g,woods,mountains());del woods,v\n')[1].split("if __name__")[0]
 def art10(k):
  if '__' in k and k.split('__')[-1]in palette:
   a=palette[k.split('__')[-1]]
   return np.power(a,.453)*218
  if k.startswith('R3_LampGallery_Lamp'):return (252,196,98)
  return art(k)
 save=ss.dump
 def put(p,q):
  if len(q)<12:p=p.with_name('canopy-10.json')
  save(p,q)
 scope={**vars(cc),'art':art10,'dump':put,'enriched':enriched}
 exec('def record(folder,keys):\n g,f=enriched(folder)\n'+source,scope)
 scope['record'](folder,keys)
def makeview(folder,keys=None,canopy=True):
 install10()
 if keys is None:keys=locked+['wide','ivy','close','autumn','up','low','high','34','36','37']+list(gate)
 for kind in ['solid','grey']:ss.drawset(folder,kind,keys)
 if canopy:vegetated(folder,keys)
if __name__=='__main__':
 install10()
 if sys.argv[1]=='old':
  for m in ss.sets[:-1]:makeview(m,['ivyring'])
 elif sys.argv[1]=='board':
  sheets9('pilots10',['J','Lantern7',f,g])
  for k in ['solid','canopy','grey']:
   ss.board('ivyring',k,models=['J','Lantern7',f,g],key='pilots10',w=787)
 else:
  for folder in sys.argv[1:]:makeview(folder)
