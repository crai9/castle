from basin3 import *
def exclusions(q,r,h):
 x,y,z=q.T
 a,d=p3.local(q).T
 outside=footprint(a,d)
 bad=outside<r+1.37
 qtop=np.c_[x,y,z+h*.91]
 # preserve a planted ground shoulder at the bottom of the up shot
 eye=cam['up']
 over=pixel('up',eye,qtop)
 dist=(qtop-eye[:3])@axes(eye)[2]
 rpx=focal('up',eye)*r/np.maximum(1.,dist)
 crossing=(over[:,0]+rpx>-75.)&(over[:,0]-rpx<2085.)&(over[:,1]-rpx*.2<np.interp(over[:,0],[0,720,990,1400,1530,1960],[1460,1440,1390,1250,1180,1063]))
 bad|=crossing&(dist>1.)&(dist<64.)&(y>177.)
 bad|=(np.hypot(x+34.84,y-228.71)<r+7.)
 bad|=np.hypot(x+70.78,y-318.58)<r+12.1
 bad|=(lowerpath(x,y)>.19)&(r>1.)
 # The river side is a planted promontory. Keep the bottom gallery visible.
 for key,xx,yy in [('low',[1320,1600,1740,1900,2040,2170],[2840,2750,2650,2570,2420,2290]),('high',[1660,1900,2000,2150,2290,2350],[1920,1800,1940,1870,1700,1590])]:
  top=pixel(key,cam[key],qtop);u=top[:,0];py=top[:,1]
  bad|=(u>xx[0])&(u<xx[-1])&(py<np.interp(u,xx,yy)-12.)&(x<-99.)&(y<230.)
 # keep the new conservatories on an open shelf, allow vegetation below the sightline.
 if active:
  XY=q[:,:2]-[-78.90,-102.64]
  step=XY@[.608,-.794];along=XY@[.794,.608]
  bad|=(step>-17.-r)&(step<31.+r)&(along<=6.85+r)&(along>=-10.9-r)
  span=(x>-142.)&(x<-55.)&(y<-71.)&(y>-161.)
  pix=pixel('high',gl_cam,qtop)
  bad|=span&(along<-9.)&(pix[:,0]>5200.)&(pix[:,0]<6800.)&(pix[:,1]<1770.)
 return bad
def forestbeds(old,soil,wall,gen,count):
 # Sample actual bedrock support with a slope limit before selecting the nearest receiving slope.
 grid=gen.uniform([-422,-89],[64,588],(65042,2));x,y=grid.T
 Z,n,s=soil(grid,True)
 a=(Z>1.17)&(s<1.80)&(wall(grid)<Z-1.8)&((x< -64)|(y>232))
 u=np.c_[grid[a],Z[a]]
 u=u[~exclusions(u,np.full(len(u),3.2),np.full(len(u),9.3))]
 tree=cKDTree(u[:,:2]);j=tree.query(old[:,:2],k=500)[1]
 # Mix close, intermediate and distant receiving beds, including the opposite shore of the new arm.
 batch=gen.uniform(0,1,(len(old),count))**1.31*499
 j=np.take_along_axis(j,batch.astype(int),axis=1)
 j[:,-42:]=gen.integers(0,len(u),(len(old),42))
 return u[j,:2]
from scipy.spatial import cKDTree

active=False
gl_cam=np.array(read(A/"steeple-arcade.json")["cameras"]["high"])
