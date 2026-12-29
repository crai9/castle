from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from assess4 import *
def role(k):
 if k.startswith(('R3_','West_')):return '_'.join(k.split('_')[:2])
 return k
def touches(t):
 groups=defaultdict(list)
 for i,k in enumerate(t['names']):
  if k.startswith(('TER_','P3_Rock','P5_Rock','P4_ApproachRock','STR_CampusPlateau','L2_','STUDY_','FOL_','FIG_')):continue
  if k.endswith(('_Coping','_Reveal','_Iron','_Glass','_Tracery','_Rod','_Rose','_Finial','_StepsTrim','_Ribs','_BeltDecor')): continue
  a,c=np.searchsorted(t['ids'],[i,i+1])
  if c>a:groups[str(role(k))].append(t['f'][a:c])
 m={};cache={}
 for k,ff in groups.items():
  ids,f=np.unique(np.vstack(ff),return_inverse=True);v=t['v'][ids]
  m[k]=(v.min(0),v.max(0),v,f.reshape(-1,3))
 def make(k):
  if k not in cache:cache[k]=BVHTree.FromPolygons(m[k][2].tolist(),m[k][3].tolist(),all_triangles=True,epsilon=.00001)
  return cache[k]
 out=[]
 for i,a in enumerate(m):
  for b in list(m)[i+1:]:
   if not any(k.startswith(('West_','R3_','P3_High','STR_East','STR_ClockBell','P4_MiddleSpire'))for k in (a,b)):continue
   lo=np.maximum(m[a][0],m[b][0]);hi=np.minimum(m[a][1],m[b][1])
   if np.any(lo>hi+.0001):continue
   u=make(a);v=make(b)
   cross=u.overlap(v)
   if cross:
    k=np.unique([t[0]for t in cross]);f=m[a][2][m[a][3][k]].reshape(-1,3)
    out.append(dict(a=a,b=b,count=len(cross),lo=np.maximum(lo,f.min(0)),hi=np.minimum(hi,f.max(0))))
 return out
if __name__=='__main__':
 gpu()
 for n in sys.argv[sys.argv.index('--')+1:]:
  for stage in ['after/geometry','layout']:
   g=np.load(P/n/(stage+'.npz'));r=touches(dict(g));print(n,stage,len(r),flush=True)
   save(P/n/(stage+'-junctions.json'),r)
