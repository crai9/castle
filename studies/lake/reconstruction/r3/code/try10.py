from bench10 import *
import walk10 as lane
import re
from src.rear.mass import xy
from src.rear.geometry import steps
def hillside10(n,v,w,grey,s=.8):
 # Keep the high guard at the winter steps and behind the eastern cross-gable.
 # The newly surveyed bridge stands on open arches over the old flight and landing.
 i=0
 for k,(m,f)in wardset3.tagged(grey)[n].items():
  j=i+len(m);cx,cy=np.mean(m,axis=0)[:2]
  if k not in wardset3.hold_paths():
   v1=np.max(v[i:j,0]);u0=np.min(v[i:j,0])
   if k.startswith(("Retaining_Bend5_","Retaining_Bend6_")):alpha=.12
   elif u0>16.92:alpha=s if cy<163. else .44
   elif v1<2.2 and cy<147.:alpha=.36
   elif v1<8.4 and cy<153:alpha=.248
   else:alpha=0.
   w[i:j,2]+=alpha*(v[i:j,2]-w[i:j,2])
  i=j
 return w
def corridor10(d=d0,arc=True,keep=0.,dz=16.,s=.51,watch=False,leaves=False):
 f,pieces=alternate10(d,dz,keep,leaves,watch)
 def move(k,v,grey,m):
  w,sel,n=f(k,v,grey,m)
  if w is None:return w,sel,n
  if n in ['P3_RetainingWalls','STR_RearHighRetaining','STR_RearTerraces']:
   w=hillside10(n,v,w.copy(),grey,s)
  return w,sel,n
 def forms(grey):
  a=pieces(grey)
  if arc:
   for k in list(a[0].data):
    if k.startswith('R3_RotundaLink_'):del a[0].data[k]
   a.append(lane.passage(grey))
  return a
 return move,forms
def linkcheck(t,verbose=False):
 obs=read(A/'tenth/night-link.json')['observed'];coords=lane.lights10()
 info={}
 for n in ['wide','close','up','winter']:
  p=TEST[n];pts=pixel(n,p,coords)
  good=np.all((pts>0)&(pts<size[n]-1),1)
  ids,d=crop3(n,p,None,int(size[n][0]),t)
  x,y=pts[good].astype(int).T
  d0=(coords[good]-p[:3])@axes(p)[2]
  names=t['names'][ids[y,x]]
  resid=pts[2:len(obs[n])+2]-obs[n] if n in obs else []
  info[n]=dict(positions=coords,points=pts,eval=resid,visible=int(np.isin(names,['R3_LampGallery_Lamp','R3_LampGallery_Cage']).sum()),total=int(good.sum()),covers=names,before=d0-1./d[y,x])
  if verbose:print(n,len(x),list(names[2:8]),(d0-1./d[y,x])[2:8].round(3))
 return info
def routes(t):
 for key,pts in lane.paths().items():
  mask=select(t,lambda k:'_Gutter'not in k)
  pts=np.vstack([pts+np.r_[v*u,0.]for v in [-1.,0.,1.]for u in [(lane.u if key=='turning_bay' else lane.t)]])
  # Fast survey between deck and 2.5 m over it.
  ix=mask['v'][:,2];h=mask['f']
  m=(np.min(ix[h],axis=1)<72.96)&(np.max(ix[h],axis=1)>.0)
  g={**mask,'f':mask['f'][m],'ids':mask['ids'][m]}
  z,n,d=Field(g)(pts,True)
  fail=abs(z-pts[:,2])>.01
  print(key,len(pts),float(z.max()),int(fail.sum()),Counter(n[fail]),pts[fail][:3])
def checkrun(tag,t):
 print('checking',tag,flush=True);routes(t)
 dump(A/'tenth'/(tag+'-sight.json'),linkcheck(t,True))
 pilotviews(t,tag,[('ivy',1200,None),('up',963,None),('wide',1190,None),('close',941,[834,860,1530,1460]),('winter',980,None)])
if __name__=='__main__':
 t=pilot10(*corridor10())
 np.savez(M/'probe10.npz',**t)
 checkrun('G1',t)
