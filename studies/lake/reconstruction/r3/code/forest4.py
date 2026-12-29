from ground4 import *
import crown3
from green3 import parts,small_forest
from geom3 import color
def frond(t,changes):
 # Root paired sculpted shrubs as coherent islands. Adjacent branches and sprays move together.
 # Smallest clustering distance from twig geometry with separate heads covering multiple shoots.
 from scipy.spatial import cKDTree
 from scipy.sparse.csgraph import connected_components
 a=originalplants();tag='STUDY_Foliage_Wood_RearShrubNear';tag2=tag.replace('Wood','Leaves')
 counts=parts(a,tag);v=a[tag];base=np.cumsum(np.r_[0,counts[:-1]])
 leaf=a[tag2].reshape(-1,4,3);q=leaf.mean(axis=1)
 stems=np.add.reduceat(v,base,axis=0)/counts[:,None]
 tree=cKDTree(stems)
 G=tree.sparse_distance_matrix(tree,.54,output_type='coo_matrix')
 cnt,tags=connected_components(G,directed=False)
 old=Field(detail(),bed);new=Field(t,bed)
 low=np.full(cnt,np.inf);np.minimum.at(low,tags,stems[:,2])
 root=np.where(stems[:,2]-low[tags]<.075)[0]
 loc=np.zeros((cnt,3))
 for i in range(3):np.add.at(loc[:,i],tags[root],stems[root,i])
 loc/=np.bincount(tags[root])[:,None]
 d=new(loc)-old(loc)
 if abs(d).max()>.005:
  take=v.copy();take[:,2]+=np.repeat(d[tags],counts);changes[tag]=take
  l2=leaf.copy();l2[:,:,2]+=d[tags[tree.query(q)[1]]][:,None];changes[tag2]=l2.reshape(-1,3)
 print('twigs roots',len(loc),'changed',sum(abs(d)>.005),np.quantile(d,[0,.5,1]))
def forest4(t,mode,name):
 crown3.active=mode=='arcade'
 v,rec=suit(t,mode,True)
 q=follow_cards(t,v,mode);frond(t,v);dump(M/(name+'-cards.json'),q)
 print('paired',len(v),'cards',sum(a[0]for a in q.values()),'roots',np.percentile(rec['cover'],[0,50,100]))
 print('under',np.unique(rec['name'][rec['pos'][:,2]+rec['cover']<0.55],return_counts=True))
 np.savez(M/(name+'-forest.npz'),**v);np.savez(M/(name+'-trees.npz'),**rec)
 return v,rec
def plantmap(g,n,tag,u,w=1030,box=None):
 ids,d=crop3(n,u,box,w,g)
 names=np.r_[g['names'],np.array(['sky'])]
 cs=np.array([color(k) if k!='sky' else [230,237,240]for k in names])
 temp=np.concatenate([((np.roll(ids,1,axis=i)!=ids)|(np.roll(ids,-1,axis=i)!=ids))[...,None]for i in [0,1]],axis=2).any(2)
 rgb=(cs[ids]*(1.-temp*.137)[:,:,None]).astype(np.uint8)
 Image.fromarray(rgb).save(R/'pilots'/f'{tag}-{n}.png')
 return names,ids,d
def cams4(mode):
 return dict(field_cam,**{k:np.array(v)for k,v in read(A/('steeple-'+mode+'.json'))['cameras'].items()})
def plot(mode,tag,reset=True):
 g=full4(mode)
 if reset:v,rec=forest4(g,mode,tag)
 else:v=dict(np.load(M/(tag+'-forest.npz')))
 from green3 import replace_forest
 f=replace_forest(dict(np.load(M/'J-trees.npz')),v)
 c=cams4(mode);g=combine(g,selectbox(f,-218,171,-392,511),mountains())
 for n in ['low','high','autumn','up','wide','ivy','winter','below','36','37']:
  names,ids,dp=plantmap(g,n,tag,c[n],w=1190 if n in ['low','high']else 828)
  if n in ['low','high']:
   print(n,'sites',[(s,int(sum(np.isin(ids[n:],[]) if False else np.bincount(np.maximum(ids,0).ravel(),minlength=len(names))[np.char.startswith(names,s)]))) for s in ['R3_Suns','R3_Porch','R3_Field','West_S01','West_S02','R3_Head']])
if __name__=='__main__':plot(*sys.argv[1:])
