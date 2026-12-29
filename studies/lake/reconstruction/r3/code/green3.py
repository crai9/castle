"""Plant and rock handling. Keep individual trunks and their complete crowns paired."""
from probe3 import *
from collections import Counter
import re
def verts(g):
 start=0
 for i,k in enumerate(g['names']):
  j,q=np.searchsorted(g['ids'],[i,i+1])
  if j==q:continue
  tri=g['f'][j:q];l,r=tri.min(),tri.max()+1
  assert l==start,(k,l,start)
  yield str(k),g['v'][l:r],tri-int(l)
  start=r
def gather():
 g=dict(np.load(M/'J-trees.npz'))
 cat=catalogue(False);out={};rows=[];stats=Counter()
 for n,v,f in verts(g):
  x,y,z=v.T
  test=((x>-157)&(x<-30)&(y>=-70)&(y<=435)&(z>-2))|((x>-39)&(x<62)&(y>100)&(y<225))|((x>-145)&(x<19)&(y>-360)&(y<-105))
  if not test.any():continue
  assert len(v)==cat[n]['vertices'],(n,len(v),cat[n]['vertices'])
  prefix=re.sub(r'[0-9_]+$','',n.replace('STUDY_Foliage_',''))
  stats[prefix]+=1;out[n]=v
  if not ('Leaves' in n or n.startswith('STUDY_Ground_')):out[n+'_f']=f
  rows.append((n,prefix,len(v),int(test.sum()),*np.min(v,0).round(2),*np.max(v,0).round(2)))
 print(stats);print(len(out))
 table(M/'planting.csv','name,type,n,local,x,y,z,a,b,c',rows)
 np.savez(M/'local-trees.npz',**out)
def parts(a,tag):
 f=a[tag+'_f'];cut=np.flatnonzero(f[1:,0]>f[:-1].max(1))
 # min and max vertex of each vertex-disjoint tapered trunk
 from scipy.sparse import csr_matrix
 from scipy.sparse.csgraph import connected_components
 e=csr_matrix((np.ones(f.size),(f.ravel(),f[:,[1,2,0]].ravel())),shape=(len(a[tag]),)*2)
 _,i=connected_components(e,directed=False)
 assert np.all(np.diff(i)>=0)
 return np.bincount(i)
if __name__=='__main__':gather()
TW='STUDY_Foliage_Wood_';TL='STUDY_Foliage_Leaves_'
def forests(a):
 for k in a:
  if not k.startswith(TW) or k.endswith('_f'):continue
  name=k[len(TW):];leaf=TL+name
  if leaf not in a:continue
  v=a[k];l=a[leaf]
  if name=='L2e' or name=='L2Reach0':
   sides=5 if name=='L2e' else 4;count=len(v)//(sides*2);N=52 if name=='L2e'else 30
   u=np.arange(count);base=v.reshape(count,-1,3)[:,:sides].mean(1)
   assert len(l)==4*N*count
   yield name,base,np.repeat(u,sides*2),np.tile(np.repeat(u,4),N)
  elif name.startswith('RearValley'):
   rows=read(R/'roots'/'F-trees.json')
   path=read(R/'roots'/(name+'.json'))
   pos=[];counts=[];cards=[];start=0
   for n,j,_,_,_,_,act in rows:
    if n!=name or act=='omit':continue
    i,_,_,_,stop=path[j]
    last=start+path[j+1][0]-i if j+1<len(path)else len(v)
    counts.append(last-start);cards.append(stop-(path[j-1][4] if j else 0))
    pos.append(v[start:start+5].mean(0));start=last
   assert start==len(v) and sum(cards)==len(l),(name,start,len(v),sum(cards),len(l))
   arr=np.arange(len(pos));yield name,np.array(pos),np.repeat(arr,counts),np.repeat(arr,cards)
  elif name.startswith(('RearGrove','RearSpec','Canopy_','RearCopse','RearBank','Tree_T','Cluster_C')):
   counts=parts(a,k)
   if counts[0]!=18 or sum(counts==18)!=1:continue
   yield name,v[:9].mean(0,keepdims=True),np.zeros(len(v),np.int32),np.zeros(len(l),np.int32)
def batch(a):
 r={};idx={};leaf={};wood={};i=0;names=[];local=[]
 for n,b,k,l in forests(a):
  r[n]=b;idx[n]=np.arange(len(b))+i;leaf[n]=l+i;wood[n]=k+i;i+=len(b);names+=len(b)*[n];local+=list(range(len(b)))
 return np.vstack(list(r.values())),np.array(names),np.array(local),idx,leaf,wood
def chunk(xy):return np.ptp(xy[:,:2],axis=0)
def study():
 a=dict(np.load(M/'local-trees.npz'));rt,names,local,idx,leaf,wood=batch(a)
 g=detail();t=model3('arcade');before=Field(g,bed);after=Field(t,bed)
 legacy=before(rt)-rt[:,2];levels,obj,slope=after(rt,True);delta=levels-before(rt)
 hits=Field(select(t,lambda n:n.startswith(('R3_','West_','P3_HighBlock','P3_HighRange','P3_RetainingWalls'))))
 room=hits(rt)
 for k in idx:
  i=idx[k];changed=(abs(delta[i])>.015)|(room[i]>levels[i]+.15)
  if changed.any():print(k,len(i),int(changed.sum()),'delta',round(delta[i].min(),2),round(delta[i].max(),2),'strike',int((room[i]>levels[i]+.2).sum()),'cover',round(legacy[i].min(),2),round(legacy[i].max(),2))
 np.savez(M/'root-pilot.npz',pos=rt,name=names,id=local,soil=levels,tag=obj,dz=delta,embed=legacy,hit=room)
@lru_cache(None)
def originalplants():return dict(np.load(M/'complete4.npz'))
@lru_cache(None)
def groups3():return batch(originalplants())
@lru_cache(None)
def forestg():
 a=selectbox(dict(np.load(M/'J-trees.npz')),-175,63,-185,465)
 # preserve the full-array vertex indices for testing grouped restorations.
 return a
def replace_forest(g,change):
 v=g['v'].copy()
 for k,q,t in verts(g):
  if k in change:
   assert change[k].shape==q.shape,k
   r=(q.__array_interface__['data'][0]-g['v'].__array_interface__['data'][0])//q.strides[0]
   v[r:r+len(q)]=change[k]
 return dict(g,v=v)
def small_forest(change):
 g=dict(np.load(M/'J-trees.npz'));v=g['v']
 for k,q,t in verts(g):
  if k in change:
   assert change[k].shape==q.shape,k
   q[:]=change[k]
 return selectbox(g,-181,60,-185,475)
def proposed(t,mode,verbose=False):
 a=originalplants();r,n,l,idx,leaf,wood=groups3()
 b=Field(detail(),bed);af=Field(t,bed)
 legacy=b(r)-r[:,2];levels,obj,steep=af(r,True)
 add=levels-b(r);how=np.full(len(n),'retain',dtype=object)
 new=r.copy();new[:,2]+=add;how[abs(add)>.0001]='reseat'
 sc=np.ones(len(r))
 change={}
 for k,i in idx.items():
  for tag,ix in [(TW+k,wood[k]),(TL+k,leaf[k])]:
   if not np.any(np.abs(new[i]-r[i])>.0005)and np.all(sc[i]==1):continue
   v=a[tag];q=v-r[ix];u=sc[ix]
   fixed=q*u[:,None]+new[ix];change[tag]=fixed
 return change,dict(name=n,root=r,slot=l,pos=new,how=how,scale=sc,cover=levels-new[:,2])
def run3():
 t=model3('arcade')
 change,out=proposed(t,'arcade')
 f=small_forest(change)
 print('trees',len(change),len(f['v']))
 g=combine(t,f,mountains())
 for n in ['low','high','wide']:
  d=report(g,n,label='grove',show=True,verbose=n!='wide')
if __name__=='__main__':run3()
