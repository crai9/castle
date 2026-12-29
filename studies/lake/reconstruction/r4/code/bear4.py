"""Replace the two conflicting roof systems, retain the old contact polygons, carry one common cornice."""
from site4 import *
from middle4 import slices
from mason3 import Store,portal,plane,pi,xyz
from ivy_cross import inset,OUTLINE,BEARING
from roof4 import shiftz
from math import atan2
import shapely as sh
from shapely.geometry import Polygon,LineString
import math
TABLE=73.25
def key4(k):return k.removeprefix('STUDY_Slate_').removeprefix('Lead_').removeprefix('Flash_')
def edit(k,v,grey=False):
 n=key4(k)
 if n.startswith('R3_Clerestory_'):return None,None,None
 if k==n and n in ('STR_RearMiddleEastReturn','STR_RearMiddleCross','P4_Cross','P4_RightLink'):
  patch=v.copy();mask=np.zeros(len(v),bool)
  for t,s in slices(n,v,grey):
   if t.startswith('EndGable'):
    patch[s]=shiftz(v[s],6.5);mask[s]=True
    continue
   if t in ('Cross_Body','Cross_ForeBay_Body','Cross_Rear_Body','RightLink_Body','RightLink_Return_Body'):
    # Retain the old grade and plan. Seat each new roof at the same independent level.
    ztop=v[s][:,2].max()
    patch[s,2]=np.where(v[s,2]>60.,TABLE,v[s,2]);mask[s]=True
    assert np.all((patch[s,2]==TABLE)|(patch[s,2]<60)),(k,t,patch[s,2])
   elif t.startswith(('Cross_Slits','Cross_Flank','Cross_ForeLight','RightLink_Lights')):
    dz={'Cross_Slits':5.17,'Cross_Flank':5.31,'Cross_ForeLight':1.53,'RightLink_Lights':9.31}[next(a for a in ('Cross_Slits','Cross_Flank','Cross_ForeLight','RightLink_Lights')if t.startswith(a))]
    patch[s]=shiftz(v[s],dz);mask[s]=True
  return patch,mask,k
 if n.startswith(('P4_Cross','P4_RightLink')):return None,None,None
 if n.startswith('P4_EndGable'):return shiftz(v,6.5),None,k
 return v,None,k
def lower():
 data=np.load(M/'raw-candidate.npz')
 footprints=[]
 for n in ('P4_Cross','P4_RightLink'):
  v=data[n]
  for t,s in slices(n,v,False):
   if t in ('Cross_Body','Cross_ForeBay_Body','Cross_Rear_Body','RightLink_Body','RightLink_Return_Body'):
    footprints.append(Polygon(v[s][:4,:2]))
 return sh.union_all(footprints)
def caps(b,region,lo,hi,label,mat):
 # Triangulation including the non-convex central court.
 for t in sh.get_parts(sh.constrained_delaunay_triangles(region)):
  points=np.array(t.exterior.coords)[:-1]
  if t.area>.000001:b.layers(label,mat,[np.c_[points,np.full(3,h)]for h in [lo,hi]])
def linear(b,label,mat,a,c,z,h,w,decor=False):
 yaw=atan2(*(c-a)[::-1]);b.block(label,mat,(c+a)/2,z,h,np.linalg.norm(c-a),w,yaw,decor)
def rails(b,lines):
 for l in sh.get_parts(lines):
  if not hasattr(l,'coords'):continue
  p=np.array(l.coords)
  for a,c in zip(p,p[1:]):
   if np.linalg.norm(c-a)<.07:continue
   linear(b,'Parapet','wall',a,c,TABLE+.188,TABLE+1.222,.309)
   linear(b,'Coping','coping',a,c,TABLE+1.217,TABLE+1.323,.37,True)
def build(grey=False):
 b=Store(grey);b.tag='R4_Clerestory'
 under=lower(); upper=Polygon(inset(.255))
 # Only one flat bed where the existing wall caps and the new cross join.
 united=sh.union_all([under,upper])
 caps(b,united.buffer(.026,join_style=2),TABLE-.015,TABLE+.206,'Deck','stone')
 rails(b,under.boundary.difference(upper.buffer(.15)))
 # The tall study is hollow above and below the new occupied level.
 # Support the underside at corner bearings exposed beyond the two old volumes.
 x=inset(.789)
 anchor=[]
 for a,c in zip(x,np.roll(x,-1,axis=0)):
  length=np.linalg.norm(c-a);N=int(np.ceil(length/8.25))
  for i in range(N):
   p=a+i*(c-a)/N
   if under.contains(sh.Point(p)):continue
   anchor.append(p)
   b.block('Pier','dark',p,43.0,62.74,1.57,1.57)
   b.block('Pier','wall',p,62.734,TABLE-.3,1.38,1.38)
   b.block('Spring','trim',p,TABLE-.32,TABLE-.004,1.52,1.52,top=(1.21,1.21))
 # Load paths straddle open ground under the clear central bay.
 for l in sh.get_parts(Polygon(inset(.72)).boundary.difference(under.buffer(-.143))):
  p=np.array(l.coords)
  for a,c in zip(p,p[1:]):
   if np.linalg.norm(c-a)>.04:linear(b,'Bearing','wall',a,c,TABLE-.984,TABLE+.035,.88)
 # Vertical lights on the front and the westward return. Rear contact with the cap is blind.
 edges=inset(.255)
 for i,(a,c) in enumerate(zip(edges,np.roll(edges,-1,axis=0))):
  length=np.linalg.norm(c-a)
  if i in (2,3):linear(b,'Return','wall',a,c,TABLE+.187,BEARING+.026,.77);continue
  v=(c-a)/length;ang=atan2(*v[::-1])-pi/2
  count=max(1,round(length/3.97));w=length/count
  for j in range(count):
   center=a+v*(j+.5)*w
   aperture=min(1.8,w-.86)
   portal(b,'Bay',center,ang,-.753,0,w/2,w/2,TABLE+.185,BEARING+.018,74.30,76.66,1.155,aperture,shape=.26,glass='leaded',deco=2,windows=2,splay=.053,ns=12)
  u=plane(ang)[0]
  for h in [73.52,77.99,78.291]:linear(b,'Trim','trim',a-u*.04,c-u*.04,h,h+.131,.34,True)
 # Square returns close each joint, leaving the gallery volume open.
 for a,c in zip(inset(.265),inset(.905)):
  b.block('Respond','wall',(a+c)*.5,73.432,78.576,.806,.812)
 caps(b,upper.buffer(-.33),78.373,78.564,'Ceiling','stone')
 return b
if __name__=='__main__':
 from edit4 import transform
 for grey in (True,False):
  g=transform(geometry('Q',grey),[edit],grey)
  print(grey,len(g['f']),len(build(grey).model()['f']))
