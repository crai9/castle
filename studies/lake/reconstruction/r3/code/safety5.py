"""Physical clearances for all three trials. Same water and planting rules for all of them."""
from bear5 import *
from grove4 import prospects,extras
from wooded4 import preview as sprays5
from scipy.spatial import cKDTree
def protected5():
 # Quarter-metre survey along both crossings and the articulated turns.
 ret=[]
 for k,path in profiles().items():
  for p0,p1 in zip(path,path[1:]):
   count=int(np.ceil(np.linalg.norm(p1-p0)/.24))
   ret.extend(np.linspace(p0,p1,count,endpoint=False))
  ret.append(path[-1])
 return np.array(ret)
def keep_clear(b,d,barrel=False):
 pts=protected5();tree=cKDTree(pts[:,:2]);reject=[]
 for name,solids in b.data.items():
  v=np.stack([a[0] for a in solids]);p=v.mean(1)
  r=np.linalg.norm(v[:,:,:2]-p[:,None,:2],axis=-1).max(1)
  dd,idx=tree.query(p[:,:2])
  s=(dd<r+2.25)&(v[:,:,2].min(1)<pts[idx,2]+3.8)&(v[:,:,2].max(1)>pts[idx,2]-.6)
  if barrel:
   # Protect both barrels, 2.65 m either side, below spring through the parapet.
   s|=(dd<r+3.52)&(v[:,:,2].min(1)<pts[idx,2]+4.4)&(v[:,:,2].max(1)>pts[idx,2]-16.)
  for i in np.flatnonzero(s):reject.append((name,int(i),*p[i],float(r[i]),dd[i],int(idx[i])))
  b.data[name]=[q for i,q in enumerate(solids)if not s[i]]
 print('rejected joint outcrops',Counter(t[0]for t in reject))
 table(d/'path-clearance.csv','batch,solid,x,y,z,radius,nearest_path_distance,station',reject)
def shorecover(t,plants,d,tag):
 # The old valley low-poly tree proxy is independent of the detailed planted layer.
 k='STUDY_Ground_ValleyCanopy';before=originalplants()[k].copy().reshape(-1,24,3)
 anchors=before[:,:12].mean(1);old=before[:,:12,2].min(1)
 soil=Field(t,bed);h=soil(anchors);water=Field(t,lambda n:n=='L2_Water')(anchors)
 wet=(h<water+.96)&(water>-99.)
 creep=(anchors[:,0]>-228)&(anchors[:,0]<-136)&(anchors[:,1]>162.)&(anchors[:,1]<346.)&(h<1.02)
 end=anchors[:,:2].copy();changed=wet|creep
 # Return the original clusters to the north and west banks. Protect the channel and all four look-down poses.
 rng=np.random.default_rng(673)
 sample=rng.uniform([-385.,175.],[-141.,537.],(24811,2))
 hi,nn,grad=soil(sample,True)
 take=(hi>1.29)&(hi<47.)&(grad<1.5)&(np.linalg.norm(sample-TEST['36'][:2],axis=1)>84.)
 for off in ringpoints(6,3.25):take&=soil(sample+off)>.17
 valid=sample[take];z=hi[take]
 tree=cKDTree(np.vstack([end[~changed],np.load(M/(tag+'-trees.npz'))['pos'][:,:2]]))
 clear=tree.query(valid)[0]
 new=[]
 for j in np.flatnonzero(changed):
  delta=np.linalg.norm(valid-end[j],axis=1)
  score=delta+np.maximum(0.,5.-clear)*29.+np.maximum(0.,3.21-clear)*140.+rng.normal(0.,3.6,len(delta))
  ix=np.argmin(score)
  end[j]=valid[ix];clear=np.minimum(clear,np.linalg.norm(valid-valid[ix],axis=1))
 h2=soil(end);zz=h2-old
 near=(anchors[:,0]>-261)&(anchors[:,0]<160)&(anchors[:,1]>-410)&(anchors[:,1]<441)
 use=changed|near&((zz<.20)|(zz>4.3))
 model=before.copy();model[use,:,:2]+=(end[use]-anchors[use,:2])[:,None]
 model[use,:,2]+=(zz[use]-.344)[:,None]
 p0=model[:,:12].mean(1);h2=soil(p0);wet2=(h2<Field(t,lambda n:n=='L2_Water')(p0)+.62)
 assert not np.any(wet2)
 actual=h2-model[:,:12,2].min(1)
 assert np.min(actual[use])>.335
 plants[k]=model.reshape(-1,3)
 rec=dict(count=len(model),over_water=int(wet.sum()),dry_moves=int(changed.sum()),replanted=int(use.sum()),final_wet=int(wet2.sum()),new_min_cover=actual[use].min(),nearest_new_root=float(cKDTree(end).query(end[changed],k=2)[0][:,1].min()))
 print('canopy',rec,flush=True)
 dump(d/'bank-roots.json',rec)
 table(d/'bank-roots.csv','x0,y0,z0,x,y,z,height_at_root,embed',np.c_[anchors[use],p0[use],h2[use],actual[use]].round(4))
def clean5(t,plants,d,tag):
 # Preserve the old floor if it was already valid. Test any new receiving beds at actual anchor positions.
 shorecover(t,plants,d,tag)
def traffic(d,rec):
 path=protected5()
 leaf=sprays5(rec)['v'].reshape(89,-1,4,3)
 q=rec['pos'];r=np.linalg.norm(leaf[:,:,:,0:2]-q[None,:,None,:2],axis=-1).max((0,2))
 v=leaf[:,:,:,2].max((0,2))
 dist,j=cKDTree(path[:,:2]).query(q[:,:2])
 bad=(dist<r+1.89)&(v>path[j,2]-.2)&(q[:,2]-rec['cover']<path[j,2]+3.12)
 if bad.any():
  print('skip',int(bad.sum()),'understory near paths')
  rec={k:a[~bad]for k,a in rec.items()};np.savez(d/'packet/grove.npz',**rec)
  table(d/'grove.csv','zone,x,y,ground,height,embed,tint,grade',([name,*pt,h,c,int(i),s]for name,pt,h,c,i,s in zip(rec['label'],rec['pos'].round(3),rec['h'].round(3),rec['cover'].round(3),rec['tint'],rec['slope'].round(3))))
 return rec
