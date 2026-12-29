"""Depth-tested registered geometry maps and structural sight lines."""
from space3 import *
from src.greybox.plate_visibility import raster_faces,visible_edges
from PIL import Image,ImageDraw,ImageFont
from types import SimpleNamespace
def planmatrix(bounds):
 x1,x2,y1,y2=bounds
 # rasterizer divides by w for both coordinates; use near-ortho eye 100 km up.
 s=1e5
 return np.array([[2*s/(x2-x1),0,0,-s*(x1+x2)/(x2-x1)],[0,2*s/(y2-y1),0,-s*(y1+y2)/(y2-y1)],[0,0,-1,s],[0,0,-1,s]])
def color(n):
 if n.startswith(('TER_','P3_Rock','P4_ApproachRock','P5_Rock')):return (112,128,120)
 if n=='Rear mountain ranges':return (128,151,171)
 if n.startswith('L2_Water'):return (92,152,188)
 if n.startswith('P3_HighNeedle'):return (245,117,68)
 if n.startswith('P3_HighLantern'):return (220,150,93)
 if n.startswith(('P3_HighRange','P3_HighRidge')):return (218,169,125)
 if n.startswith('P3_HighFar'):return (222,193,78)
 if n.startswith('P3_HighCone'):return (176,175,61)
 if n.startswith('P3_HighBlock'):return (174,138,106)
 if n.startswith('P3_RetainingWalls'):return (186,156,123)
 if n.startswith('P3_TerraceSteps'):return(188,103,88)
 if n.startswith(('West_','R3_')):return (97,178,169)
 if n.startswith('P3_'):return (208,198,153)
 if n.startswith('P4_'):return (184,180,167)
 if n.startswith('P5_'):return (164,184,166)
 if n.startswith('STR_TallGrand'):return (198,96,75)
 if n.startswith(('STR_Round','STR_Skybridge')):return (181,157,66)
 if n.startswith(('STR_ClockBell','Rear_Belfry','STUDY_Skyline_Clock')):return (132,180,205)
 if n.startswith('STR_GreatHall'):return (169,187,115)
 if n.startswith(('FOL_','STUDY_Foliage_')):return (69,104,75)
 return (174,178,181)
def font(pt=18,bold=False):
 for f in (['/System/Library/Fonts/Supplemental/Arial Bold.ttf','/System/Library/Fonts/Helvetica.ttc'] if bold else ['/System/Library/Fonts/Supplemental/Arial.ttf','/System/Library/Fonts/Helvetica.ttc']):
  if Path(f).exists(): return ImageFont.truetype(f,pt)
 return ImageFont.load_default(size=pt)
def skin(g,m,w,h,roles=color,edges=True,plan=False):
 # Structural diagnostic with role colours and directional shading. No materials changed.
 f,d=raster_faces(g,m,w,h)
 ids=np.r_[g['ids'],-1][f]
 tri=g['v'][g['f']]
 norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 norm/=np.maximum(1.e-10,np.linalg.norm(norm,axis=1,keepdims=True))
 del tri
 rgb=np.array([roles(name) for name in g['names']]+[(231,238,243)],float)
 sun=np.array([-.45,.33,.76]) if plan else np.array([0,0,.55])-.54*m[0,:3]/np.linalg.norm(m[0,:3])-.32*m[3,:3]
 shade=(.79+.28*(norm@sun)+.10*norm[:,2])[f].astype(np.float32)
 z=1/np.maximum(d,1.e-6);z[d==0]=1.e7
 if plan:shade*=np.clip(.82+.0028*(1.e5-z),.70,1.25)
 for axis in [0,1]:
  edge=ids!=np.roll(ids,1,axis)
  edge|=abs(z-np.roll(z,1,axis))>.8
  if edges:
   k=(f!=np.roll(f,1,axis))&(~edge)&(f>=0)
   edge[k]|=(norm[f[k]]*norm[np.roll(f,1,axis)[k]]).sum(1)<.85
  shade[edge]*=.77
  for step in [3,8,16]:
   for sign in [-1,1]:
    dz=z-np.roll(z,step*sign,axis)
    shade*=1-.08*np.clip(dz*5,0,1)*np.clip(1-dz/(2+.6*step),0,1)
 shade[f<0]=1
 out=np.empty((h,w,3),np.uint8)
 for i in range(3):out[:,:,i]=np.clip(shade*rgb[:,i][ids],0,255)
 return Image.fromarray(out),ids,d
def topmap(g,key,box,scale,points={},values=True):
 x,X,y,Y=box
 m=planmatrix(box)
 im,ids,d=skin(g,m,round(scale*(X-x)),round(scale*(Y-y)),plan=True)
 draw=ImageDraw.Draw(im,'RGBA')
 f=font(14,True)
 for i in range(math.ceil(x/10),math.ceil(X/10)):
  u=round((i*10-x)*scale)
  draw.line([u,0,u,im.height],fill=(20,21,30,60))
  draw.text((u+1,3),str(i*10),fill='white',font=f,stroke_width=2,stroke_fill='#343838')
 for j in range(math.ceil(y/10),math.ceil(Y/10)):
  v=round((Y-10*j)*scale)
  draw.line([0,v,im.width,v],fill=(20,21,30,60))
  draw.text((0,v+1),str(j*10),fill='white',font=f,stroke_width=2,stroke_fill='#343838')
 for label,p in points.items():
  u,v=scale*(p[0]-x),scale*(Y-p[1])
  color0=('#b9e7ff' if label.startswith('J ') else '#f6b4d0')
  radius=round(p[3]*scale) if len(p)>3 else 5
  draw.ellipse([u-radius,v-radius,u+radius,v+radius],fill=(157,26,62,60) if radius>5 else '#fcd338',outline='#e63568',width=3)
  draw.text((u+4,v-20),label,fill=color0,stroke_width=2,stroke_fill='#181c20',font=f)
 im.save(R/'pilots'/(key+'.png'))
def diag(g,key,n,p=None,w=1260,box=None,output=None):
 m,W,H=frustum(n,p,box,w)
 im,ids,d=skin(g,m,W,H)
 if output is None:output=R/'pilots'/(key+'-'+n+'.png')
 im.save(output)
 return ids,d
def test():
 g=detail()
 for k,name in [('L0-rightCrop-both','north'),('L0-rightCrop-free','free')]:
  rec=read(A/'night-models.json')[k]
  points=rec['triangulated']
  for n,r in [('apex',8.7),('flank',4),('mid',4.0),('left',3.65),('outer spire',4.5),('dome',5.6),('range',5.6),('small',2.8),('cupola',3.7)]:points[n]=[*points[n],r]
  for n in ['Needle','Rear peak','Rear lantern','Rear cone','Middle tip','Bell tip']:points['J '+n]=L['world_landmarks'][n]
  if name=='north':
   topmap(g,name,[-95,75,35,221],7,points)
   np.save(M/'J-star.npy',np.array([1.]))
  else:topmap(g,name,[-55,120,20,210],5,points)
  diag(g,name,'wide',rec['left'],1140)
 for n in poses:
  diag(g,'J',n,w=1100)
  print(n,flush=True)
if __name__=='__main__':test()
