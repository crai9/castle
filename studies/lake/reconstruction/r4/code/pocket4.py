"""Confirm each placement against our own survey and retain the source triangles."""
from site4 import *
from keys4 import code
import pocket,planting
from section4 import Region
from mason3 import Store
def revised(sites):
 g=geometry('Q')
 t=Region(g,[-55,-110,-5],[56,-69,44],lambda k:code(k,'Q')=='TR')
 with np.load(M/'six-pairs.npz')as raw:
  for site in sites:
   k=site['code']
   if k not in pocket.settings()['pairs']:continue
   rec=pocket.settings()['pairs'][k]
   assert site['wood']==rec['wood']and site['leaves']==rec['leaves']
   wood,leaves=pocket.place(k,raw[site['wood']],raw[site['leaves']])
   z,name=t.vertical(wood[:9].mean(0,keepdims=True)*[1.,1.,0.],49,-1)
   embed=z[0]-rec['buried_root_xyz'][2]
   print('New anchor',k,z[0],name,embed,flush=True)
   assert .05<embed<1.
   del site['scale_xy']
   site.update(rec,embed_m=float(embed),surface_xyz=[*rec['buried_root_xyz'][:2],float(z[0])],top_z=float(max(wood[:,2].max(),leaves[:,2].max())),matrix=pocket.pair_matrix(k).tolist())
   assert max(abs(a-b).max()for a,b in zip([wood,leaves],planting.place(site,raw[site['wood']],raw[site['leaves']])))<1.e-7
 return sites
def stones():
 c=select(geometry('Q'),lambda s:s=='STUDY_Ascent_FracturedCrag')
 assert c['v'].shape==(34104,3) and c['f'].shape==(64960,3)
 b=Store(False)
 b.tag='STUDY_Ascent_Fractured'
 for verts,(key,r)in zip(pocket.stones(c['v']),pocket.settings()['stones'].items()):
  i=r['block_index'];f=c['f'][80*i:80*(i+1)]-42*i
  assert set(f.ravel())==set(range(42))
  b.add('BlindBay','crag',verts,f)
 return b
if __name__=='__main__':
 opt=revised(read(N/'code/six.json')['sites'])
 print([x[0]for x in stones().arrays()])
