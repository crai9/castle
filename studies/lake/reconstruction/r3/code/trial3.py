from solve3 import *
from geom3 import topmap,diag,planmatrix,skin,color
from src.greybox.plate_visibility import raster_faces
from PIL import Image,ImageDraw
def getkey(key='shore-rightCrop-needle'):
 rec=read(A/'joint.json')[key]
 return {k:np.array(v) for k,v in rec['cameras'].items()},{k:np.array(v) for k,v in rec['models'].items()}
def quantiles(x):
 return np.round(np.percentile(x,[15,50,85],axis=0),1)
def inspect(cam):
 u,v,val=data()
 q,g,x,y=tri('wide',cam['wide'],'close',cam['close'],u,v)
 t=(abs(err(F(rel(cam['wide'],cam['close'])),u,v))<.8)&(x>0)&(x<360)
 for bounds in [(1130,745,1490,826),(1180,855,1464,1031),(1176,1040,1478,1170),(1463,650,1587,1197),(1446,554,1626,634),
 (1076,556,1232,728),(1500,538,1618,676),(1996,497,2052,965),(1583,349,1956,700),(1642,689,1916,1132),(2392,1164,2541,1493),
 (0,542,153,1082),(116,1195,302,1335),(343,1003,625,1194),(888,829,982,995),(716,1280,1005,1509),(972,1153,1127,1261),
 (1111,1160,1355,1422),(2250,1000,2359,1162),(842,676,983,1031),(918,457,1050,638)]:
  l,h,r,b=bounds;idx=t&(u[:,0]>l)&(u[:,0]<r)&(u[:,1]>h)&(u[:,1]<b)
  if idx.sum():print(bounds,int(idx.sum()),quantiles(q[idx]).T.ravel().tolist())
 dump(A/'depth-windows.json',dict(cam=cam))
 np.savez(M/'night-points.npz',u=u[t],v=v[t],xyz=q[t],holdout=val[t])
def sample(g,box,scale=8):
 x,X,y,Y=box;w,h=int((X-x)*scale),int((Y-y)*scale)
 # true Z using camera down angle 1: plan z s inverse has cm precision, approximate only
 m=planmatrix(box)
 f,d=raster_faces(g,m,w,h)
 ids=np.r_[g['ids'],-1][f]
 z=np.where(d>0,1e5-1/np.maximum(1e-8,d),-999)
 def pull(xp,yp):
  a=np.clip(((Y-np.asarray(yp))*scale).astype(int),0,h-1)
  b=np.clip(((np.asarray(xp)-x)*scale).astype(int),0,w-1)
  return z[a,b],np.r_[g['names'],np.array(['sky'])][ids[a,b]]
 return pull
def getground(g):return select(g,lambda n:ground(n) and not n.startswith('Rear '))
def survey(g,p):
 zz=sample(getground(g),[-120,100,50,245],6)
 walk=sample(select(g,lambda n:n.startswith(('P3_UpperLanding','P3_TerraceSteps','P5_LowerSteps','P5_LowerShelf','P3_NWLanding','P3_IntermediateCourt'))),[-120,100,50,245],6)
 rest=sample(select(g,lambda n:not ground(n)),[-120,100,50,245],6)
 for k,v in p.items():
  r=v[4]/2;u=np.arange(72)*2*np.pi/72;xy=np.vstack([np.array([[v[0],v[1]]]),v[:2]+r*np.stack([np.cos(u),np.sin(u)],1)])
  h,l=zz(*xy.T);w,_=walk(*xy.T);b,o=rest(*xy.T)
  print(k,np.round(v,1),round(float(h.min()),1),round(float(h.max()),1),set(l.tolist()),round(float(b.max()),1),set(o.tolist()),'walk',sum(w>0))
def site(cam,p,g):
 t=cam['up'];r=rays('up',t,[531,1044])
 p['eastDome']=np.r_[t[:3]+r*((201.5-t[1])/r[1]),6.3,14.5]
 survey(g,p)
 topmap(g,'site',[-70,50,95,215],9,{k:[*v[:3],v[4]/2] for k,v in p.items()})
def setup(key):
 cam,obj=getkey(key);return dict(poses,**cam),obj
if __name__=='__main__':
 cam,p=getkey();inspect(cam)
 g=detail();site(cam,p,g)
 for n in LW:diag(g,'shore',n,p=cam[n],w=980)
