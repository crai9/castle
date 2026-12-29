"""Supplement the north range with the measured crossing and a rear-facing roof test."""
from try10 import *
from picks10 import *
import court3,spire10,roof10
from court3 import guardwall,spanwall,covered,belt
DG=np.array([-8.92,-2.6,-19.8,-10.55,-4.28,1.91,8.92,-2.36,0.,1.59])
def clerestory(b):
 # The short west return between the cupola and the turret has a low pitched roof.
 c=datum3.p['small'][:2];p=datum3.p['dome'][:2];v=unit(c-p);a=p+v*4.47;q=c-v*1.99;d=3.
 b.select('RoundLink')
 for k in ['Guard']:
  b.data.pop('R3_RoundLink_'+k,None)
 b.data['R3_RoundLink_Courses']=[s for s in b.data['R3_RoundLink_Courses']if np.max(s[0][:,2])<70.51]
 # Slender windows, the roof connects to the outward side of the nearer cone.
 covered(b,a,q,d,70.49,73.01,8,70.83,1.08,.66,.618,.38,True)
 belt(b,a,q,73.01,73.14,3.24)
 theta=math.atan2(v[1],v[0])
 lane.weather(b,(a+q)/2,73.14,74.06,d+.297,np.linalg.norm(q-a),theta)
def extension10(b,grey):
 clerestory(b)
 # Cap of the far dome seen over the western corner. Recess the top tier into a crenellated parapet.
 p=domeXY
 for k in list(b.data):
  if not k.startswith('R3_Observatory_'):continue
  for i,(v,f,m,v0,a0,deco)in enumerate(b.data[k]):
   w=v.copy();x,y,z=w.T
   w[:,:2]+=[.411,1.03]
   taper=np.clip((z-79.84)/6.1,0.,1.)
   w[:,:2]-=(w[:,:2]-p-[.411,1.03])*(.158*taper)[:,None]
   z+=.17*ease(74.,86.,z)
   b.data[k][i]=(w,f,m,v0,a0,deco)
  if k.endswith(('Finial','Roof','Ridges')):
   for v,*_ in b.data[k]:
    v[:,2]+=.33
 p=p+[.411,1.03]
 b.select('Observatory')
 b.band('Battlement','trim',p,89.84,90.094,5.32,6.194,32,pi/16)
 tooth(b,p,6.039,90.08,90.799,24,.517,.862,pi/16)
 for j in range(28):
  theta=2*pi*j/28;axis=plane(theta)[0]
  b.block('Beat','trim',p+axis*5.849,89.019,89.84,.584,.319,theta,True,(1.26,1.21))
 b.select('ChimeLink')
 # Meet the shifted eastern dome on a real abutment. Recreate the span, including both walls.
 for k in list(b.data):
  if k.startswith('R3_ChimeLink_'):del b.data[k]
 court3.crossing(b,datum3.p['left'][:2],p,3.05)
 return b
def concept10(d=DG,leaves=False,watch=True,spire=1,profile=1):
 main,parts=corridor10(d,True,0.,16.,.56,watch,leaves)
 def move(k,v,grey,m):
  w,sel,key=main(k,v,grey,m);n0=part(k)
  if n0 in ('P4_MiddleSpire','P4_MiddleSpireCap','STR_RearMiddleSpire') and spire:
   w=w.copy();w[:,:2]+=[-6.2,10.96];w[:,2]+=9.18*np.clip((w[:,2]-65.)/26.,0.,1.)
  if n0 in ('P4_Step','P4_StepRoof','STR_RearMiddleStep'):
   w=w.copy();w[:,2]+=.91*np.clip((w[:,2]-66.)/10.,0,1.)
  return w,sel,key
 def forms(grey):
  a=parts(grey)
  if profile:extension10(a[0],grey)
  return a
 return move,forms
if __name__=='__main__':
 t=pilot10(*concept10())
 np.savez(M/'g2-base.npz',**t)
 checkrun('G2',t)
 dump(A/'tenth/g2-a.json',test_zbuffer(t,'G2'))
 dump(A/'tenth/g2-ground.json',loads4(t))
