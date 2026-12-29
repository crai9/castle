"""G. New cross wing in the east, restore the original reserved stair,
recover the side postern and winter retaining wall, survey the bell from both ends."""
from live9 import *
from picks10 import eye,shape
from steeple4 import eastern
import wardset3,spire10,roof10,datum3,court4
from read8 import counts
from solid7 import prepare,project
from geom3 import diag,topmap
from collections import Counter
from collections import defaultdict
from PIL import Image
d0=np.array([-9.45,-2.65,-19.89,-12.42,-4.54,2.72,9.35,-2.31,0.,1.56])
def compact(d,grey):
 b=eastern(d,grey)
 for k in ['Hip','Perch','Finial']:b.data.pop('R3_StairHouse_'+k,None)
 b.select('StairHouse')
 c=np.array([65.,16.])
 b.block('Hip','slate',c,106.69,107.64,7.1,7.1,0,False,(.42,.42))
 b.block('Perch','lead',c,107.64,107.81,3.02,3.02)
 b.block('Bell','wall',c,107.81,108.42,1.65,1.65)
 b.block('Cap','slate',c,108.42,108.82,1.86,1.86,0,False,(.5,.5))
 b.rod('Finial','metal',xyz(c,108.79),xyz(c,109.03),.052,.032,n=8,decor=False)
 b.select('OpenBell')
 for z0 in [90.,99.5]:
  z=z0+d[3]
  for j in range(4):
   a=j*pi/2;v,w=plane(a)
   b.block('Drip','trim',bellpos(d)+v*4.84,z,z+.7,.72,10.4 if j%2 else 8.96,a)
 return b
def north10(grey,climbers=False):
 b=spire10.make10(grey,datum3.p)
 roof10.block10(b)
 if climbers and not grey:
  from climber10 import climb
  climb(b)
 return wardset3.merged(b,grey)
def guard10(v,w,n,grey,dz,partial):
 # Do not drop the entire terrace over a dispute about the ridge behind it.
 i=0
 for k,(m,f)in wardset3.tagged(grey)[n].items():
  j=i+len(m)
  if k in wardset3.stair_ids():w[i:j,2]=v[i:j,2]-dz*np.clip((v[i:j,2]-44.)/20.,0.,1.)
  elif k not in wardset3.hold_paths():
   w[i:j,2]+=partial*(v[i:j,2]-w[i:j,2])
  i=j
 return w
def alternate10(d=d0,dz=0.,partial=.82,climbers=False,watch=False,arch=True):
 # All geometry rebuilt in J coordinates. No view-specific closures or edits.
 bench8.DEF1[:]=d
 move,forms=build9('arcade')
 orig=court4.ZCUT
 def adjust(k,v,grey,m):
  w,sel,ren=move(k,v,grey,m)
  if w is None:return w,sel,ren
  n=part(k)
  if n in ['STR_MachicolatedKeep','STUDY_Court_MachicolatedKeep']:
   w=w.copy();w[:,2]+=d[9]*np.clip((v[:,2]-85.0)/6.5,0.,1.)
  if n in ['P3_RetainingWalls','STR_RearHighRetaining','STR_RearTerraces']:
   w=guard10(v,w.copy(),n,grey,dz,partial)
  if n in ['P3_HighBlock','STR_RearHighKeep']:
   w=w.copy();w[:,2]+=.356*(v[:,2]-w[:,2])
  # Restore parts of the old eastern roofline. Keep high walls under both ranges.
  role=next((t for t in orig if n in ('P4_'+t,'P4_'+t+'Roof')),court4.MIDS.get(n))
  f={'Step':.247,'BackRoof':.338,'Middle':.691,'RightLink':.36,'Cross':.81,'EndGable':.15}
  if n=='STR_RearMiddleEastReturn':frac=f['EndGable']+ease(110.,103.,v[:,1])*(f['RightLink']-f['EndGable'])
  else:frac=f.get(role)
  if frac is not None:
   w=w.copy();w[:,2]+=frac*(v[:,2]-w[:,2])
  if n in ('P4_MiddleSpire','P4_MiddleSpireCap','STR_RearMiddleSpire'):
   # Keep the turret eaves and lower it through the roof bundle as one piece.
   w=w.copy();w[:,:2]+=[-1.25,-.15];w[:,2]-=4.38*np.clip((w[:,2]-64.)/22.,0,1)
  return w,sel,ren
 def pieces(grey):
  a=forms(grey)
  if not watch:a[3]=compact(d,grey)
  if arch:
   for k in list(a[0].data):
    if k.startswith(('R3_Range_','R3_IvyGallery_','P3_HighLantern','STR_RearHighLantern')):del a[0].data[k]
   a+=[north10(grey,climbers)]
  return a
 return adjust,pieces
def pilot10(move,form,grey=False):
 return combine(updated(context(grey),'arcade',grey,move),*[b.model()for b in form(grey)])
def test_zbuffer(t,key,verbose=True):
 baseline=detail('J')
 results={}
 for n in ['below','winter','above','reverse']:
  a,ix=counts(baseline,n,1683);b,j=counts(t,n,1683)
  oc=(ix==-1)&(j!=-1);lost=(ix!=-1)&(j==-1)
  wall=(a=='P3_RetainingWalls')[ix];match=(b=='P3_RetainingWalls')[j]&wall
  marks={k:[int(sel.sum()),int((sel&(b==k)[j]).sum())]for k in a if any(x in k for x in ['Steps','Bridge','Stair','Skybridge']) and (sel:=(a==k)[ix]).any()}
  results[n]=dict(present=oc.sum(),missing=lost.sum(),sky=oc[:190].sum(),items=Counter(b[j[:190][oc[:190]]]).most_common(12),wall=[wall.sum(),match.sum()],marks=marks)
  if verbose:print(key,n,'top',oc[:190].sum(),'taken',oc.sum(),'opened',lost.sum(),'wall',int(match.sum()),'/',int(wall.sum()),[str(k)+'='+str(c)for k,c in results[n]['items'][:3]])
 return results
def pilotviews(t,key,frames=None):
 data=prepare(t)
 for n,w,rect in frames or [('ivy',1459,None),('winter',1300,None),('below',880,[860,0,1683,370]),('autumn',1000,[0,200,1300,799]),('wide',988,None),('up',866,None)]:
  m,W,H=frustum(n,eye if n=='ivy'else TEST[n],rect,w)
  a,c=project(t,data,m,W,H)
  Image.fromarray(a).save(R/'pilots'/f'{key}-{n}.png')
if __name__=='__main__':
 g=pilot10(*alternate10())
 np.savez(M/'pilot10.npz',**g)
 print('pilot',len(g['f']),flush=True)
 dump(A/'tenth/g0-ground.json',loads4(g))
 dump(A/'tenth/g0-old.json',test_zbuffer(g,'G0'))
 pilotviews(g,'G0')
