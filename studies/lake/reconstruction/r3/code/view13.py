from watergate9 import *
from picks10 import eye
from view9 import sheets9,boards9
from src.refinement.run import digest
from wooded4 import preview
g='Gallery10'
from uplands13 import rigs13
import cv2
def predict13(t,data,m,w,h):
 norm,rgb=data
 face,d=raster_faces(t,m,w,h);u=np.r_[t['ids'],-1][face];z=1./np.maximum(d,1.e-8)
 sun=np.array([0.,0.,.67])-.57*m[0,:3]/np.linalg.norm(m[0,:3])-.43*m[3,:3]
 light=(.784+(norm@sun)*.30+.075*norm[:,2])[face].astype(np.float32)
 contour=np.zeros((h,w),np.uint8)
 for axis in [0,1]:
  edge=abs(z-np.roll(z,1,axis))>(1.1+.00004*np.minimum(z,np.roll(z,1,axis))**2)
  facechange=u!=np.roll(u,1,axis)
  edge|=facechange
  contour[edge]=213
  nf=np.roll(face,1,axis)
  k=(face!=nf)&(~edge)&(face>=0)
  kink=(norm[face[k]]*norm[nf[k]]).sum(-1)<.82
  edge[k]|=kink
  water=np.r_[t["names"]=="L2_Water",False][u];edge[water&(~facechange)]=False
  light[edge]*=.706
  for s in [2,5,12,26]:
   for sign in [1,-1]:
    dz=z-np.roll(z,sign*s,axis);light*=1.-.058*np.clip(dz*8.,0.,1.)*np.clip(1.-dz/(1.+.45*s),0.,1.)
 light[water]=1.
 light[d==0]=1.
 out=np.empty((h,w,3),np.uint8)
 for q0 in range(3):out[:,:,q0]=np.clip(light*rgb[:,q0][u],0.,255.)
 mask=np.array([not bed(k) and not k.startswith(('L2_','Rear mountain','STUDY_Ground'))for k in t['names']]+[False])[u]
 edge=cv2.dilate(mask.astype(np.uint8),np.ones((3,3),np.uint8))
 border=(edge>0)&(cv2.erode(mask.astype(np.uint8),np.ones((3,3),np.uint8))==0)
 contour[edge==0]=0;contour[border]=255
 return out,contour

extra13=["lowbend","highbend"]
def install10():
 c=rigs13()["P"]
 ss.project=predict13
 for n,key in zip(["low","high"],extra13):
  gate[key]=c[n];namebase[key]=n;names5[key]=n.capitalize()+" lake · paired"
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
  if len(q)<12:p=R/"review/fit"/(folder+("-extra15.json"if "lowcore"in keys else "-extra13.json"))
  save(p,q)
 scope={**vars(cc),'art':art10,'dump':put,'enriched':enriched}
 exec('def record(folder,keys):\n g,f=enriched(folder)\n'+source,scope)
 scope['record'](folder,keys)
def make13(folder,keys=None,canopy=True):
 install10()
 if keys is None:keys=locked+['wide','ivy','close','autumn','up','low','high','34','36','37']+list(gate)
 for kind in ['solid','grey']:ss.drawset(folder,kind,keys)
 if canopy:vegetated(folder,keys)

