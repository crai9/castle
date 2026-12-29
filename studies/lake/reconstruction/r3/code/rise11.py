"""Open the small tower and fit and verify a full-size eastern stair and porch."""
from elevation11 import *
import wayhouse11 as south
import bench10
d11,r11=defaults(-2.66)
correction=np.array([.33,-.80])
def set_back(b):
 # A complete rigid relocation. Regenerate the stone span from its two endpoints.
 for k in list(b.data):
  if k.startswith('R3_Observatory_'):
   for v,*_ in b.data[k]:v[:,:2]+=correction
  if k.startswith('R3_ChimeLink_'):del b.data[k]
 court3.crossing(b,datum3.p['left'][:2],domeXY+[.411,1.03]+correction,3.05)
def spur11(b):
 # The high projecting field outcrop passes across the lower winter stair. Keep its toe embedded.
 key='TER_R3_Field'
 pts=np.array([v.mean(0)for v,*_ in b.data[key]])
 ix=np.flatnonzero(np.linalg.norm(pts-[-7.266,225.372,48.906],axis=1)<.01)
 assert len(ix)==1
 b.data[key][ix[0]][0][:,2]-=2.322
def scheme(d=d11,leaves=False,case=7,kind='shaft',width=r11,ctor=concept10):
 move,forms=plan11(d,leaves,case,kind,width,ctor)
 def package(grey):
  a=forms(grey)
  set_back(a[0])
  b=a[3];b.data.pop('R3_Watch_Door')
  # Bring the clear lintel to the full 3.05 m. The earlier proportional shrink squeezed it to 2.31.
  for key,items in b.data.items():
   if not key.startswith('R3_Watch_'):continue
   for xx,*_ in items:
    z=xx[:,2];xx[:,2]=np.interp(z,[34.,64.,64.+4.41*(d[12]-12.8-64.)/(96.91-64.),81.243,95.],[34.,64.,67.05,81.243,95.])
  a+=[south.work(Mason(grey))]
  return a
 return move,package
def checks11(d=d11,w=r11):
 # Check a route from the north plateau to the south room and from there into the lookout.
 return {**stairlink(d,w),**south.routes()}
def probe(t,label='H10'):
 for k,val in checks11().items():
  pts=val['points'];x=pts[:,:2]
  dv=np.gradient(x,axis=0);dv/=np.maximum(1e-12,np.linalg.norm(dv,axis=1)[:,None])
  s=dv[:,::-1]*[1,-1]*val['width'];q=np.vstack([np.c_[x+i*s,pts[:,2]]for i in [-1,0,1]])
  v,f,ids=t['v'],t['f'],t['ids']
  sub=select(t,lambda n:n.startswith(('R3_Watch_','R3_SouthRange','R3_ClockCourt','R3_StairHouse','STR_Arched','STR_Campus','TER_Main','STR_BellTower','STR_ClockBell','R3_BelfryFoot')))
  if k=='inside_stair':sub=select(sub,lambda n:n.startswith('R3_SouthRange')and n.endswith(('_Stair','_Course','_SolarFloor')))
  f=sub['f'];active=(sub['v'][f,2].min(axis=1)<pts[:,2].max()+2.36)&(sub['v'][f,2].max(axis=1)>40.)
  z,n,dz=Field({**sub,'ids':sub['ids'][active],'f':f[active]})(q[:,:2],True)
  if k=='inside_stair':
   w=q[:,2]<64.01;z[w]=Field(select(t,lambda v:v=='R3_SouthRange_Course'))(q[w,:2])
  m=abs(z-q[:,2])>.005
  print(k,m.sum(),'of',len(q),Counter(n[m].tolist()).most_common(3),q[m][:3].round(3),z[m][:3].round(3))
def test11(label='H10'):
 for grey in [True,False]:
  a=south.work(Mason(grey)).model()
  print('south count',len(a['f']))
  t=pilot10(*scheme(),grey=grey)
  probe(t,label)
  if grey:continue
  sky11(t)
  for n,p,box,W in [('low',cam0['low'],[5826,262,6999,1570],644),('high',cam0['high'],[5288,268,6102,1138],609),('below',TEST['below'],[1077,59,1296,296],580)]:
   diag(t,label,n,p=p,w=W,box=box)
if __name__=='__main__':test11('H12')
