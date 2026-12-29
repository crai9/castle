"""Project real mesh surfaces, including matched locks and full vertical projections. Variant-independent colour key."""
from metrics4 import *
from wooded4 import preview
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import cv2
from src.greybox.plate_visibility import raster_faces
cv2.setNumThreads(1)
DASH=R/'review';S=DASH/'solids';S.mkdir(exist_ok=True,parents=True)
sets=['J','Shore7','Court7','Lantern7']
labels=['J   /   Baseline','B   /   Shore','C   /   Court','D   /   Lantern']
pkeys=['wide','ivy','close','autumn','up','low','high','above','below','winter','reverse','34','36','37']
locked=['lake26','higher30','above','below','winter','reverse']
names5=dict(wide='Night · wide',close='Night · close',ivy='Oriel · daylight',autumn='Autumn inlet',up='Lower court',low='Low lake',high='Upper lake',lake26='Low lake · locked',higher30='Upper lake · locked',above='Aerial',below='Lawn',winter='Winter A',reverse='Winter B',**{'34':'Oval · roof','36':'Oval · north-west','37':'Oval · gate'})
namebase={'lake26':'low','higher30':'high'}
allmats=read(R/'J/after/solid-cameras.json')
def cam5(n,w):
 q=namebase.get(n,n)
 if n in locked:
  m=np.array(allmats[n]);size0=next(v['size'] for v in read(R/'J/recipe.json')['views'] if v['name']==n)
  return m,w,int(round(size0[1]*w/size0[0]))
 return frustum(q,TEST[q],None,w)
def art(name):
 k=str(name)
 if k.startswith(('TER_','P3_Rock','P5_Rock','P4_ApproachRock')):return (130,145,135)
 if k.startswith(('L2_Water','L1_Water')):return (96,144,167)
 if k.startswith(('R3_Field','L3_')):return (193,143,94)
 if k.startswith(('STR_Clock','Rear_Bell','Rear_Belfry','R3_Watch','R3_StairHouse','R3_ClockCourt','R3_Belfry','R3_Transverse','R3_OpenBell','STUDY_Skyline_Clock','STR_BellTower')):return (92,158,183)
 if k.startswith(('STR_East','STUDY_Skyline_East','P4_EastWing')):return (117,147,171)
 if k.startswith(('STR_TallGrand','R3_HighCrown','STUDY_Skyline_Buttressed','R3_NorthSpiral')):return (188,119,94)
 if k.startswith(('STR_RoundGrand','STR_Skybridge','STUDY_Skyline_Round')):return (205,166,103)
 if k.startswith(('R3_Suns','R3_Sun','R3_Propagation','R3_Porch','R3_Glass','R3_Fern','R3_Winter','R3_Orangery','R3_Palm')):return (133,175,145)
 if k.startswith(('P3_High','R3_Range','R3_IvyGallery','STR_RearHigh')):return (188,153,130)
 if k.startswith(('R3_','West_')):return (79,160,158)
 if k.startswith(('STR_GreatHall','STUDY_Hall')):return (192,180,123)
 if k.startswith(('P5_','P3_','P4_')):return (182,174,166)
 if k.startswith('STUDY_Foliage') or k.startswith('STUDY_Ground_Valley'):return (66,105,83)
 if k.startswith('Rear mountain'):return (155,175,184)
 return (184,184,178)
def prepare(t):
 norm=np.empty((len(t['f']),3),dtype=np.float32)
 for i in range(0,len(t['f']),300000):
  f=t['v'][t['f'][i:i+300000]]
  a=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
  norm[i:i+len(a)]=a/np.maximum(1.e-9,np.linalg.norm(a,axis=1,keepdims=True))
 return norm,np.array([art(k) for k in t['names']]+[(231,239,243)],np.float32)
def project(t,data,m,w,h):
 norm,rgb=data
 face,d=raster_faces(t,m,w,h);u=np.r_[t['ids'],-1][face];z=1./np.maximum(d,1.e-8)
 sun=np.array([0.,0.,.67])-.57*m[0,:3]/np.linalg.norm(m[0,:3])-.43*m[3,:3]
 light=(.784+(norm@sun)*.30+.075*norm[:,2])[face].astype(np.float32)
 contour=np.zeros((h,w),np.uint8)
 for axis in [0,1]:
  edge=abs(z-np.roll(z,1,axis))>1.1
  facechange=u!=np.roll(u,1,axis)
  edge|=facechange
  contour[edge]=213
  nf=np.roll(face,1,axis)
  k=(face!=nf)&(~edge)&(face>=0)
  kink=(norm[face[k]]*norm[nf[k]]).sum(-1)<.82
  edge[k]|=kink
  light[edge]*=.706
  for s in [2,5,12,26]:
   for sign in [1,-1]:
    dz=z-np.roll(z,sign*s,axis);light*=1.-.058*np.clip(dz*8.,0.,1.)*np.clip(1.-dz/(1.+.45*s),0.,1.)
 light[d==0]=1.
 out=np.empty((h,w,3),np.uint8)
 for q0 in range(3):out[:,:,q0]=np.clip(light*rgb[:,q0][u],0.,255.)
 mask=np.array([not bed(k) and not k.startswith(('L2_','Rear mountain','STUDY_Ground'))for k in t['names']]+[False])[u]
 edge=cv2.dilate(mask.astype(np.uint8),np.ones((3,3),np.uint8))
 border=(edge>0)&(cv2.erode(mask.astype(np.uint8),np.ones((3,3),np.uint8))==0)
 contour[edge==0]=0;contour[border]=255
 return out,contour
def drawset(folder,kind='solid',keys=None):
 grey=kind=='grey'
 t=detail(folder,grey)
 if keys is None:keys=['lake26','higher30','above','below','winter','reverse','wide','ivy','close','autumn','up','low','high','36','37','34']
 data=prepare(t)
 for n in keys:
  w=(1320 if grey else min(int(size[namebase.get(n,n)][0]),1856))
  m,w,h=cam5(n,w)
  name=S/f'{folder}-{kind}-{n}'
  im,alpha=project(t,data,m,w,h)
  Image.fromarray(im).save(str(name)+'.webp',quality=92,method=3)
  if kind=='solid':
   rgba=np.empty((*alpha.shape,4),np.uint8);rgba[:,:,:3]=[36,240,223];rgba[:,:,3]=alpha
   Image.fromarray(rgba).save(str(name)+'-edge.png',compress_level=3)
  print(folder,kind,n,w,flush=True)
def board(n,kind='solid',models=sets,key=None,w=749):
 pad=16;cols=2
 im0=Image.open(S/f'{models[0]}-{kind}-{n}.webp')
 h=round(im0.height*w/im0.width);r=(len(models)+1)//2
 out=Image.new('RGB',(cols*(w+pad)+pad,67+r*(h+55)),(24,33,40));draw=ImageDraw.Draw(out)
 draw.text((pad,14),names5[n]+'   /   '+('Structural layout' if kind=='grey' else 'Detailed massing' if kind=='solid' else 'Canopy coverage'),font=font(24,True),fill='#f4f0e8')
 for j,name in enumerate(models):
  ix=sets.index(name);x=pad+(j%cols)*(w+pad);y=56+(j//cols)*(h+55)
  im=Image.open(S/f'{name}-{kind}-{n}.webp')
  assert im.size==im0.size
  draw.text((x,y),labels[ix],font=font(17,True),fill='#c0d4de' if name=='J'else '#91ddcf')
  out.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y+30))
 target=DASH/(key or 'panels');target.mkdir(exist_ok=True)
 out.save(target/f'{kind}-{n}.jpg',quality=93,subsampling=0)
if __name__=='__main__':
 if sys.argv[1]=='boards':
  for kind in ['solid','grey','canopy']:
   for n in locked+pkeys:
    if all((S/f'{f}-{kind}-{n}.webp').exists()for f in sets):board(n,kind)
 else:
  for f in sys.argv[1:]:
   drawset(f);drawset(f,'grey')
