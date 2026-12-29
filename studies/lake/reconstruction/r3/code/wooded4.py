"""Shared sprays and laterals for Blender and the world-space, depth-tested planting check."""
import numpy as np
seedling=13923
def shape(rec,bark,spray):
 rng=np.random.default_rng(331056)
 tips=[]
 pos,h,tint,cover=(rec[k]for k in ('pos','h','tint','cover'))
 pine=tint==1;n=len(pos)
 for p,u,d in zip(pos,h,cover):bark(p-[0,0,d],p+[0,0,u*.856],u*.0187,u*.0043,5)
 az=rng.uniform(0.,6.284,n)
 for j in range(11):
  t=(j+rng.uniform(.1,.9,n))/11;ang=az+j*2.399+rng.uniform(-.198,.198,n)
  spread=np.sqrt(np.maximum(0,1.-(2*t-1.)**2))
  reach=np.where(pine,.395-.327*t,.399*spread)*rng.uniform(.855,1.08,n)
  dc=np.c_[reach*np.cos(ang),reach*np.sin(ang),np.where(pine,.03+.15*t,.109+.142*t)]
  origin=pos.copy();origin[:,2]+=h*(.089+.69*t)
  tip=origin+h[:,None]*dc*.70
  for a,b,u in zip(origin,tip,h):bark(a,b,u*.0084,u*.0027,4)
  for l in range(7):
   # Connected fans. Small offshoots grow along each main limb.
   u=np.where(t<.67,.39,.47)+rng.uniform(-.318,.19,n)
   if l==0:u[:]=0.
   dist=.977-u
   phi=ang+rng.normal(0,.58,n)
   side=reach*dist*rng.uniform(.86,1.32,n)
   out=np.c_[side*np.cos(phi),side*np.sin(phi),dc[:,2]*dist*rng.uniform(.71,1.16,n)]
   sprig=origin+dc*(u*h)[:,None]
   spray(sprig,h*np.linalg.norm(out,axis=1),tint,width=1.19,direction=out)
 # Crown centre and wind-sheared tip are rooted on the upper trunk.
 for j in range(12):
  t=(j+.57)/12;ang=az+j*2.399
  r=np.where(pine,.195-.146*t,.31-.163*t)
  dc=np.c_[np.cos(ang)*r,np.sin(ang)*r,.083+.061*rng.random(n)]
  sprig=pos.copy();sprig[:,2]+=h*(.62+t*.218)
  spray(sprig,h*np.linalg.norm(dc,axis=1),tint,width=1.31,direction=dc)
def preview(rec):
 rng=np.random.default_rng(seedling);cards=[];n=len(rec['pos'])
 def unit(v):return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
 def spray(centers,length,color,width,direction):
  axis=unit(direction);across=unit(np.cross(axis,rng.normal(size=(n,3))))
  across[np.cross(axis,across)[:,2]<0]*=-1
  long=length*rng.uniform(.64,1.35,n)
  axis*=long[:,None];across*=(long*width*rng.uniform(.35,.62,n))[:,None]
  centers=centers+.4*axis
  cards.append(np.stack((centers-.4*axis,centers-across,centers+.6*axis,centers+across),axis=1))
 shape(rec,lambda *args:None,spray)
 pts=np.array(cards,dtype=np.float32)
 m=len(pts)*n
 return dict(v=pts.reshape(-1,3),f=np.arange(4*m,dtype=np.int32).reshape(-1,4)[:,[[0,1,2],[0,2,3]]].reshape(-1,3),names=np.array(['STUDY_Foliage_Leaves_R3']),ids=np.zeros(2*m,dtype=np.int32))
def planted4(d,collection):
 from base import bpy,world,save
 from study.foliage import _Plant,WOODLAND
 from hashlib import sha256
 rec=dict(np.load(d/'packet/grove.npz'));pos=rec['pos'];n=len(pos)
 mats={k:bpy.data.materials['STUDY_Foliage_'+name+'_Spray']for k,(name,c) in enumerate(WOODLAND[:6])}
 plant=_Plant(collection,'R3',seedling,mats,[],twigs=True)
 shape(rec,plant.branch,plant.spray)
 plant.finish();bpy.context.view_layer.update()
 wood=world(bpy.data.objects['STUDY_Foliage_Wood_R3']);leaf=world(bpy.data.objects['STUDY_Foliage_Leaves_R3'])
 tips=preview(rec)['v']
 error=abs(leaf-tips).max()
 assert error<.00009,error
 stems=wood[:n*10].reshape(-1,10,3)[:,:5].mean(1)
 embed=pos[:,2]-stems[:,2]
 assert np.max(abs(stems[:,:2]-pos[:,:2]))<.00015 and embed.min()>.42
 save(d/'after/grove.json',dict(plants=n,sprays=int(len(leaf)/4),max_vertex_error=error,minimum_embed=embed.min(),branches=n*12,source_hash=sha256((d/'packet/grove.npz').read_bytes()).hexdigest()))
 print('new rooted cover',n,'leaves',len(leaf),'validation error',error,'embed',embed.min(),flush=True)
