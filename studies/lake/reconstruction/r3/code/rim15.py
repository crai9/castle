"""Test both sides and two end runs of the actual triangulated water body against the valley."""
from shots14 import *
from scipy.ndimage import label
A15=A/'fifteen';A15.mkdir(exist_ok=True)
T15=E13/'terrain42'
def private15(name):
 spec=importlib.util.spec_from_file_location('independent_'+name,str(T15/(name+'.py')))
 module=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(module)
 return module
rim=private15('rim')
proposed=private15('propose')
params15=read(T15/'rim_parameters.json')
p15=proposed.parameters_from(T15/'terrain_parameters.json')
def stamp15(t,parms=params15):
 g={**t,'v':t['v'].copy()}
 i=indices(g,'L2_Water')
 w,_=rim.seat_rim(g['v'][i],[],'L2_Water',parms)
 g['v'][i]=w
 return g
def perimeter15(g,pitch=.125,verbose=True,object_name='L2_Water'):
 v=g['v'][indices(g,object_name)]
 z=v[v[:,2]>-.2]
 assert len(v)==2*len(z)
 pairs=z[np.lexsort((z[:,0],z[:,1]))].reshape(-1,2,3)
 assert np.all(pairs[:,1,1]==pairs[:,0,1])
 rim=np.vstack([pairs[:,0],pairs[::-1,1],pairs[:1,0]])
 ds=np.linalg.norm(np.diff(rim,axis=0),axis=1)
 counts=np.ceil(ds/pitch).astype(int);s=np.repeat(np.arange(len(ds)),counts)
 delta=(np.arange(len(s))-np.repeat(np.cumsum(counts)-counts,counts)+.5)/counts[s]
 p=rim[s]+delta[:,None]*(rim[s+1]-rim[s])
 bedz=Field(g,bed)(p);cross=bedz-p[:,2]
 bad=(cross<-.001);marks,count=label(bad)
 groups=[]
 for j in range(1,count+1):
  ok=marks==j;q=p[ok];length=np.sum((ds/counts)[s[ok]])
  r=dict(start=q[0],end=q[-1],length=length,opening=np.min(cross[ok]),n=len(q))
  groups.append(r)
 r=dict(open=np.sum((ds/counts)[s[bad]]),tested=len(q)if False else len(p),bad=bad.sum(),min=float(cross.min()),perimeter=ds.sum(),pitch=pitch,groups=groups)
 if verbose:
  print('sidewalls',r['tested'],round(r['perimeter'],1),r['bad'],round(r['open'],3),round(r['min'],3),len(groups),flush=True)
  for u in sorted(groups,key=lambda t:-t['length'])[:8]:print(u['start'][:2].round(1),u['end'][:2].round(1),round(u['length'],1),round(u['opening'],2),flush=True)
 return r
def sample15():
 out={}
 for f in ['Court12B','Loch13']:
  g=shoregeom(detail(f))
  for key,v in [(f,g),(f+'seat',stamp15(g))]:
   print(key,flush=True)
   out[key]=perimeter15(v,pitch=.09375)
 dump(A15/'sides.json',out)
if __name__=='__main__':sample15()
