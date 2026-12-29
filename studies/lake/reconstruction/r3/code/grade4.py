from bank4 import eastbank
from ledges4 import *
from src.rear.geometry.terrain import rock_hill
from scipy.spatial import cKDTree
def slope_bank(v):
 w=v.copy()
 x,y,z=v.T
 check=(x>-71)&(x<12)&(y>199)&(y<341)&(z>18.65)
 xx,yy,zz=v[check].T
 a,r=p3.local(v[check]).T;d=footprint(a,r)
 # Keep the top of the short steps and the near abutment. Cool a steep break just above the grandstand.
 u=r-41.03*np.sqrt(np.maximum(.01,1.-(a/71.1)**2))
 slope=1.07+.073*np.sin(a*.375)+.189*np.cos(.43*a)
 dz=np.maximum(.0,u+.16)
 base=20.544+slope*dz+np.maximum(0.,dz-9.28)*.171
 base+=ease(0.,7.3,dz)*(1.3*irregular(xx,yy)+1.37*np.sin(.75*dz+.159*a)+.58*np.cos(.3*yy))
 base=np.minimum(base,58.)
 wt=ease(-61,-41.,a)*ease(34.75,20.5,a)*ease(40.,24.,u)*ease(-1.6,.41,u)*ease(198.,215.,yy)
 wt*=1.-lowerpath(xx,yy)
 w[check,2]=zz-np.maximum(0.,zz-base)*wt
 return w
def edited4(mode):
 f=effect4(mode)
 def apply(k,v,grey,m):
  q,mask,name=f(k,v,grey,m)
  if k in ('TER_DistantValley','P3_RockHill','TER_MainCliffCampus'):q=slope_bank(q)
  elif k=='P3_RockCrags':
   tag=groups(k);move=q[:,2]-slope_bank(q)[:,2];h=np.zeros(tag.max()+1);np.maximum.at(h,tag,move);q[:,2]-=h[tag]
  return eastbank(k,q),mask,name
 return apply
def hill_proxy(mode):
 # Rebuild the same base field with its generator. Reconcile the collision height to J then apply the same cut.
 b=ShellBuilder();rock_hill(b);v,f=b.parts['RockHill']
 assert np.max(abs(v-np.load(M/'J-candidate-raw.npz')['P3_RockHill']))<.00002
 w=edited4(mode)('P3_RockHill',np.asarray(v),True,mode)[0]
 store=Store(True);store.tag='P3'
 store.add('RockHill','rock',w,cv([(face[0],face[j],face[j+1]) for face in f for j in range(1,len(face)-1)]))
 return store
def pieces4(mode,grey):
 arch=[add_model(mode,grey),field(grey),hothouse(grey),eastern(H3 if mode=='arcade' else H2,grey)]
 if grey:arch.append(hill_proxy(mode))
 if mode=='arcade':arch.append(poolhouse(grey))
 return arch
def dry4(mode='arcade',grey=False):
 return combine(updated(context(grey),mode,grey,edited4(mode)),*[b.model() for b in pieces4(mode,grey)])
def coreg(mode,grey,bedrock):
 g=dry4(mode,grey)
 return combine(g,bedrock.model())
def export_rocks(tag,mode):
 planted(mode);g=dry4(mode)
 b,rows=clusters(g)
 table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 print('rock solids',len(rows))
 return g,b
def read4(mode,tag):
 planted(mode)
 raw,b=export_rocks(tag,mode);g=combine(raw,b.model())
 v,rec=forest4(g,mode,tag)
 from green3 import replace_forest
 screen=replace_forest(dict(np.load(M/'J-trees.npz')),v)
 for n in ['36','37','up','low','high','autumn','ivy','below']:
  x,y,z=plantmap(combine(g,selectbox(screen,-228,154,-390,422)),n,tag,TEST[n],w=1080 if n in ['low','high'] else 788)
  if n in ('36','37'):
   print(n,Counter(x[y].ravel()).most_common(12))
 if mode=='arcade':
  for n in ['36','37','low','high']:
   diag(g,tag+'-plain',n,TEST[n],w=916)
if __name__=='__main__':read4(*sys.argv[1:])
