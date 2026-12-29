"""Read the exterior reveals, glass and lamps from the evaluated triangles."""
from picks10 import *
from scipy.spatial import cKDTree
import walk10 as lane
def survey10(g,center=O):
 # Select only exterior edges of the shaft. Top and bottom of both openings for the three visible bays.
 out={}
 for key,prefix in [('Shaft','stone'),('Lights','glass')]:
  v=g['v'][indices(g,'R3_Range_'+key)].astype(float)
  v=v[(v[:,2]>89.79)&(v[:,2]<97.75)]
  angles=np.arctan2(*(v[:,:2]-center)[:,::-1].T)
  pts=[]
  for b,t in [(94.,97.73),(89.79,93.18)]:
   for high in [True,False]:
    for ang in (33.,77.,121.):
     q=v[(v[:,2]>b)&(v[:,2]<t)&(abs(angles-np.deg2rad(ang))<np.deg2rad(24))]
     d=np.linalg.norm(q[:,:2]-center,axis=1);q=q[d>d.max()-(.209 if key=='Shaft'else .26)]
     z=q[:,2];j=abs(z-(max(z) if high else min(z)))<.00035
     e=q[j]
     if key=='Lights':
      m=np.linalg.norm(e[:,:2]-center,axis=1);e=e[m>m.max()-.005]
     pts.append(e.mean(0))
  out[prefix]=np.array(pts)
 return out
def measure10(folder,p=eye,center=O,record=True):
 g=detail(folder)
 pairs=survey10(g,center);res={}
 for typ,x in pairs.items():
  for key,pose in [('fit',TEST['ivy']),('ring',p)]:
   y=pixel('ivy',pose,x)
   dt=y-coords
   res[typ+'-'+key]=dict(world=x,picks=coords,projected=y,residual=dt,count=len(y),rms=np.sqrt(np.mean((dt**2).sum(1))),median=np.median(np.linalg.norm(dt,axis=1)),worst=np.max(np.linalg.norm(dt,axis=1)))
   print(folder,typ,key,*(round(res[typ+'-'+key][k],1)for k in ('rms','median','worst')),flush=True)
 pts=pairs['stone']
 if 'R3_LampGallery_Lamp' in g['names']:
  a=read(A/'tenth/night-link.json');v=g['v'][indices(g,'R3_LampGallery_Lamp')]
  lamps=lane.lights10()
  candidates=np.array([q.mean(0)for p0 in lamps if len(q:=v[np.linalg.norm(v-p0,axis=1)<.289])==12])
  assert len(candidates)==len(lamps)
  for n in ['wide','close']:
   c=candidates[2:2+len(a['observed'][n])]
   z=pixel(n,TEST[n],c);d=z-a['observed'][n]
   ids,depth=crop3(n,TEST[n],None,int(size[n][0]),g)
   x,y=z.astype(int).T
   hits=g['names'][ids[y,x]]
   res[n]=dict(measured=c,picks=a['observed'][n],projected=z,residual=d,seen=hits,rms=np.sqrt(np.mean((d**2).sum(1))),worst=np.max(np.linalg.norm(d,axis=1)))
   print(n,round(res[n]['rms'],2),round(res[n]['worst'],2),hits)
 if record:dump(V/'fit'/(folder+'-oriel.json'),res)
 return res
if __name__=='__main__':
 for m in sys.argv[1:]:measure10(m)
