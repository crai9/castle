"""Frozen crown pairing across the main scene and the seven additional reaches in J.
Use each stem's full position, ground delta and original cover. Never drape individual leaves."""
from south13 import *
from green3 import verts,parts,TW,TL,forests
from scipy.spatial import cKDTree
import plant3
g13=('L2Reach1','L2Reach2','L2c_EastWood','L2c_Foot','RearValley3','RearValley4','RearValley7')
def fetch13():
 pack=M/'stand13.npz'
 if not pack.exists():
  a={}
  for k,v,f in verts(dict(np.load(M/'J-trees.npz'))):
   if k.endswith(g13):
    a[k]=v
    if k.startswith(TW):a[k+'_f']=f
  np.savez(pack,**a)
 return dict(np.load(pack))
def far13(a):
 yield from forests(a)
 for k,N in [('L2Reach1',4),('L2Reach2',4),('L2c_EastWood',5),('L2c_Foot',5)]:
  w=a[TW+k].reshape(-1,2*N,3);v=a[TL+k]
  r=w[:,:N].mean(1);n=len(r)
  assert len(v)%(n*4)==0
  idx=np.arange(n)
  yield k,r,np.repeat(idx,2*N),np.tile(np.repeat(idx,4),len(v)//(n*4))
def landcheck(old,new,p):
 # Raster tree measurements and water clearance on triangulations with real XY order.
 h=Field(old,bed);z=Field(new,bed)
 wet=Field(new,lambda k:k=='L2_Water');wet0=Field(old,lambda k:k=='L2_Water')
 def step(k,root,strict=True):
  oldpos=root.astype('float64')
  target=uplift(oldpos,'anchor',p)
  x0=h(oldpos);x1=z(target)
  before=wet0(oldpos);after=wet(target)
  cover0=x0-oldpos[:,2];change=x1-x0
  diff=target-oldpos
  diff[:,2]=change
  diff[np.max(abs(diff),axis=1)<.00004]=0.
  moves=np.linalg.norm(diff,axis=1)>.00007
  delta=target[:,0]-oldpos[:,0]
  before_wet=x0<before+.15;after_wet=x1<after+.15
  ungrounded=cover0<.01
  print(k,'n',len(root),'moved',moves.sum(),'wet',before_wet.sum(),after_wet.sum(),'initial floats',ungrounded.sum(),'shift',np.percentile(change,[0,50,100]).round(2),'x',np.percentile(delta,[0,100]).round(2),flush=True)
  # New contact below roots or loss of dry margin needs a different receiving site.
  if strict:assert not (after_wet&(~before_wet|moves)).any(),(k,root[after_wet][:5])
  r=dict(count=len(root),moved=int(moves.sum()),initial_ground_min=cover0.min(),old_flooded=before_wet.sum(),new_flooded=after_wet.sum(),shift_xyz=[diff.min(0),diff.max(0)],uncovered=int(ungrounded.sum()),new_sites_uncovered=int((ungrounded&moves).sum()))
  return diff,r
 return step
def pair13(a,step,strict=True):
 r={};v={};index={}
 for k,w,it,il in far13(a):
  dx,rep=step(k,w,strict)
  rho=np.linalg.norm(a[TL+k][:,:2]-w[il,:2],axis=1).max()
  rep['max_radius']=rho
  assert rho<20.,(k,rho)
  if np.any(dx):
   for stem,s in [(TW,it),(TL,il)]:v[stem+k]=(a[stem+k]+dx[s]).astype(np.float32)
  index[k]=dict(base=w,shift=dx,roots=w+dx)
  r[k]=rep
 return v,index,r
def forest13(t,mode,tag,settings=None):
 p=winner13()if settings is None else settings
 old=detail('Court12B')
 step=landcheck(old,t,p)
 a=fetch13()
 v,tree,r=pair13(a,step)
 changes=dict(np.load(M/'i12b-forest.npz'))
 primary=dict(np.load(M/'i12b-trees.npz'));delta,r['primary']=step('primary',primary['pos'])
 primary['pos']+=delta
 primary['cover']=Field(t,bed)(primary['pos'])-primary['pos'][:,2]
 ids=np.linalg.norm(delta,axis=1)>.0001
 primary['how'][ids]='reseat'
 assert primary['cover'].min()>.26
 q=groups3()
 for k,itrunk in q[-1].items():
  for prefix,ix in [(TW,itrunk),(TL,q[-2][k])]:
   if np.any(delta[ix]):
    if prefix+k not in changes:changes[prefix+k]=originalplants()[prefix+k].copy()
    changes[prefix+k]+=delta[ix]
 canopy='STUDY_Ground_ValleyCanopy'
 before=changes[canopy].reshape(-1,24,3);root=before[:,:12].mean(1);root[:,2]=before[:,:12,2].min(1)
 dc,r['canopy']=step('canopy',root)
 before+=dc[:,None,:]
 assert not set(v).intersection(changes)
 changes.update(v)
 out=M/(tag+'-trees.npz');np.savez(out,**primary)
 np.savez(M/(tag+'-whole.npz'),**{k:np.c_[v['base'],v['shift']]for k,v in tree.items()})
 dump(M/(tag+'-reaches.json'),r)
 return changes,primary
def clean13(t,v,d,tag):
 b=read(R/'Court12B/bank-roots.json')
 q=v['STUDY_Ground_ValleyCanopy'].reshape(-1,24,3)
 root=q[:,:12].mean(1);z=Field(t,bed)(root);w=Field(t,lambda k:k=='L2_Water')(root)
 base=q[:,:12,2].min(1)
 b.update(checked=len(q),final_wet=int((z<w+.62).sum()),least_embed=float((z-base).min()),source='Court12B',reaches=read(M/(tag+'-reaches.json')))
 assert not b['final_wet']
 dump(d/'bank-roots.json',b)
def canopy13(t,v,tag,d,mode):
 rec=dict(np.load(R/'Court12B/packet/grove.npz'))
 z=Field(t,bed)(rec['pos'])
 assert np.max(abs(z-rec['pos'][:,2]))<.001
 np.savez(d/'packet/grove.npz',**rec)
 table(d/'grove.csv','zone,x,y,ground,height,embed,tint,grade',([name,*pt,h,c,int(i),s]for name,pt,h,c,i,s in zip(rec['label'],rec['pos'].round(3),rec['h'].round(3),rec['cover'].round(3),rec['tint'],rec['slope'].round(3))))
 return rec
if __name__=='__main__':
 t=detail('Court12B');p=winner13()
 g=adapt13(t,p)
 fn=landcheck(t,g,p);v,idx,r=pair13(fetch13(),fn,False)
 r['least']={k:(d['initial_ground_min'],d['new_sites_uncovered'])for k,d in r.items()}
 dump(A13/'trunks.json',r)
 print(r['least'])
