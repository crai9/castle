from live16 import *
from shots14 import visible14,choices14
from view15 import setup15 as install15,extra15
import view13
def gates16():
 install15()
 d=list(choices14())
 for n in extra15:
  d.append((n,view13.namebase[n],view13.gate[n]))
 return d
def aperture16(g):
 # The outer limits are recovered on the outside face of each saved surround.
 marks={}
 for suffix,prefix,centre in [('Arch','arch',0.),('Slit','slit',e16)]:
  v=g['v'][indices(g,'R3_Postern_'+suffix)];q=local16(v)
  use=(abs(q[:,1])<.001)&(abs(q[:,0]-centre)<.813)&(v[:,2]>z16-.075)&(v[:,2]<z16+5.18)
  assert use.sum()>=17
  a=v[use];base=a[a[:,2]<a[:,2].min()+.001].mean(0)
  marks[prefix+'Head']=a[a[:,2].argmax()]
  marks[prefix+'Foot']=base
  if prefix=='arch':marks['archFoot'][2]=g['v'][indices(g,'R3_Postern_Setts'),2].max()
  assert abs(a[:,:2].mean(0)-pos16(centre,0,0)[:2]).max()<.015
 v=g['v'][indices(g,'R3_Postern_Copes')];q=local16(v)
 for name,x in [('crest',-5.856),('crestR',.988)]:
  y=v[(abs(q[:,0]-x)<.002)&(q[:,1]<0)]
  marks[name]=y[y[:,2].argmax()]
 return marks
def compare16(marks):
 d={}
 for mode in ['core','recommended','P','H']:
  c=pairs15()[mode];r={}
  for key in ['L','H','A']:
   n=orig13[key];v=c[n]
   err=[]
   for k,p in marks.items():
    if key not in obs16[k]:continue
    a=pixel(n,v,p);b=obs16[k][key]
    err.append(dict(key=k,xy=a,target=b,px=float(np.linalg.norm(a-b))))
   def rms(x):return np.mean([y['px']**2 for y in x])**.5
   r[key]=dict(marks=err,rms=rms(err),main=rms(err[:4]))
  print(mode,'arch and slit RMS',np.round([r[k]['main']for k in r],2))
  d[mode]=r
 return d
def earth16(g):
 v=g['v'][indices(g,'R3_Postern_Foot')]
 q=local16(v)
 a=np.linspace(*[fn(q[:,0])for fn in (np.min,np.max)],78)
 b=np.linspace(*[fn(q[:,1])for fn in (np.min,np.max)],55)
 r=p16+np.stack(np.meshgrid(a,b),axis=-1).reshape(-1,2)@B16
 z=Field(g,lambda k:k=='TER_MainCliffCampus')(r)
 diff=z-v[:,2].min()
 print('buried margins',len(z),diff.min(),diff.max())
 assert diff.min()>.05
 return dict(n=len(z),minimum=diff.min(),maximum=diff.max(),worst=r[diff.argmin()])
def proof16(folder,base='Cloister15',sight=True):
 d=R/folder;tag=read(d/'design.json')['stand'];report={}
 for grey in [True,False]:
  g=detail(folder,grey);marks=aperture16(g)
  score=compare16(marks);soil=earth16(g)
  r=read(d/'layout-walk.json')['gallery']if grey else read(d/'after/placement-checks.json')
  tests={k:r[k]for k in walk16()}
  for k,q in tests.items():assert q['max_abs_dz']<.001 and not(q['headroom']or q['centre_obstacles']or q['misses']),k
  report['layout'if grey else'detailed']=dict(landmarks=marks,cameras=score,contacts=soil,passages=tests)
 a=report['layout']['landmarks'];b=report['detailed']['landmarks']
 assert max(np.linalg.norm(a[x]-b[x])for x in a)<.001
 # All scrub fans near the chamber have one unchanged origin and the same children as before.
 from bracken16 import stoneBed16,sprays16
 key='STUDY_Foliage_Leaves_Scree_00'
 tagv=np.load(M/(tag+'-forest.npz'))[key];v0=originalplants()[key]
 with open(M/(tag+'-fronds.csv'))as f:t=list(csv.DictReader(f))
 ix=np.array([int(e['vertex_begin'])for e in t])
 dz=Field(g,stoneBed16)(tagv[ix])-tagv[ix,2]
 assert np.max(abs(dz-.071))<.001
 sp=sprays16(v0)
 maxerr=max(np.max(abs((tagv[i:j]-tagv[i])-(v0[i:j]-v0[i])))for i,j in sp[np.isin(sp[:,0],ix)])
 assert maxerr<.0001
 report['scrub']=dict(roots=len(ix),min_cover=dz.min(),max_cover=dz.max(),worst_irregularity=maxerr)
 if sight:
  m=mountains()
  report['coverage']=visible14(combine(detail(base),m),combine(g,m),('R3_Postern_',),1800,gates16())
 dump(d/'after/postern-survey.json',report)
def check16(folder='Postern16',base='Cloister15',sight=True):
 model15.verify15(folder,base,False)
 proof16(folder,base,sight)
if __name__=='__main__':
 if sys.argv[1:]==['trial']:
  g=dict(np.load(M/'n16-raw.npz'));earth16(g);compare16(aperture16(g))
 else:check16(*sys.argv[1:])
