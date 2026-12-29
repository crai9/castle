"""Move entire stands, including leaf cards, then populate the vacant lower slopes."""
from inspect_l2 import *
from survey import *
from basin import *
from wood import ground
from study.foliage import _Plant
from outcrops import rock
import relief
def write(o,v):
 o.data.vertices.foreach_set('co',np.ascontiguousarray(v,np.float32).ravel());o.data.update()
def seat(s,k,rec):
 soil=s.objects[valley];rng=np.random.default_rng(773)
 def touched(x,y):return -414<x<-66 and -122<y<650
 occ=set()
 def key(x,y):return int(np.floor(x)),int(np.floor(y))
 def space(x,y):return all((key(x,y)[0]+i,key(x,y)[1]+j) not in occ for i in [-1,0,1] for j in [-1,0,1])
 def adjust(x,y,thin=False):
  l,r=channel(y,'P');side=1 if x>(l+r)/2 else -1
  for j in range(80):
   xx=x+side*(rng.uniform(1,12) if j else 0);yy=y+(rng.uniform(-7,7) if j else 0)
   z=ground(soil,xx,yy)
   if z<1.12:continue
   if k in ('V','W') and s.objects[rock].ray_cast((float(xx),float(yy),300),(0,0,-1))[0]:continue
   if thin and j<45 and (key(xx,yy) in occ or (j==0 and (z<1.9 or np.hypot(ground(soil,xx+.7,yy)-z,ground(soil,xx,yy+.7)-z)>.66))):continue
   occ.add(key(xx,yy))
   return np.array([xx,yy,z])
  raise ValueError((x,y))
 # Older trunks and cards use the compacted L2 trunk index, their actual world XY
 # incorporates all the later moves. Crown and stem always receive the same delta.
 trail=load(I/'F-trees.json');legacy=[]
 for g in ['RearValley0','RearValley1','RearValley4','RearValley5']:
  path=load(I/(g+'.json'));w=s.objects['STUDY_Foliage_Wood_'+g];leaf=s.objects['STUDY_Foliage_Leaves_'+g]
  trunk=coords(w);cards=coords(leaf);p=world(w)
  start=end=0
  for group,j,x,y,b,h,act in trail:
   if g!=group or act=='omit':continue
   i,_,_,_,stop=path[j]
   last=start+path[j+1][0]-i if j+1<len(path) else len(p)
   tip=end+stop-(path[j-1][4] if j else 0)
   c=p[start:start+5].mean(0)
   if touched(*c[:2]):
    dest=adjust(*c[:2]);d=dest-c-[0,0,.96]
    trunk[start:last]+=d;cards[end:tip]+=d
    legacy.append([g,j,*dest,*d])
   start=last;end=tip
  assert start==len(p) and end==len(cards),(g,start,end,len(p),len(cards))
  write(w,trunk);write(leaf,cards)
 table(M/f'{k}-older.csv','group,index,X,Y,Z,dx,dy,dz',legacy)
 # Paired closed masses have no separate trunk. Bring the lower lobe into the bank.
 canopy=s.objects['STUDY_Ground_ValleyCanopy'];v=world(canopy).reshape(-1,24,3)
 c=v[:,:12].mean(1);m=v[:,:12,2].min(1);off=np.zeros_like(c)
 for j,(x,y,z) in enumerate(c):
  if touched(x,y):
   dest=adjust(x,y);off[j]=dest-[x,y,m[j]+.19]
 write(canopy,coords(canopy).reshape(-1,24,3)+off[:,None])
 # Reach grouping predates the L2d lateral shifts.
 a=np.load(M/'P-wood.npz');p=a['roots'].copy()
 r=np.linalg.norm(np.load(M/'N-wood.npz')['roots'][:,:2]-eye[high][:2],axis=1)
 diff=np.zeros_like(p);sc=np.ones(len(p))
 for j,(x,y,b) in enumerate(p):
  if touched(x,y):
   dest=adjust(x,y,True);diff[j]=dest-[x,y,b+.64]
   sc[j]=(.6+.4*ramp(.8,5,dest[2]))*(.93+.19*wave(.16*x,.115*y,6))
 def translate(o,points,mask):
  v=points.copy();anchor=p[mask,None].copy();anchor[:,:,2]+=.64
  v[...,:2]=anchor[...,:2]+(v[...,:2]-anchor[...,:2])*sc[mask,None,None]
  v[...,2]+=np.maximum(v[...,2]-anchor[...,2],0)*(sc[mask,None]-1)
  points[:]=v+diff[mask,None]
 o=s.objects['STUDY_Foliage_L2_Woodland'];v=world(o).reshape(len(p),17,3);translate(o,v,np.ones(len(p),bool));write(o,v-o.location[:])
 for grp,(mask,t) in enumerate([(r<=870,30),((r>870)&(r<1860),19),(r>=1860,11)]):
  if not diff[mask].any():continue
  n=int(mask.sum())
  b=s.objects['STUDY_Foliage_Wood_L2Reach'+str(grp)]
  leaf=s.objects['STUDY_Foliage_Leaves_L2Reach'+str(grp)]
  v=world(b).reshape(n,8,3)
  assert np.max(abs(v[:,:4,:2].mean(1)-p[mask,:2]))<.003
  translate(b,v,mask);write(b,v-b.location[:])
  v=world(leaf).reshape(t,n,4,3).transpose(1,0,2,3).reshape(n,-1,3)
  translate(leaf,v,mask);write(leaf,v.reshape(n,t,4,3).transpose(1,0,2,3)-leaf.location[:])
 np.savez_compressed(M/f'{k}-wood.npz',roots=p+diff,height=a['height']*sc,delta=diff)
 rec['trees']=dict(legacy=len(legacy),lobes=int((off!=0).any(1).sum()),retained=len(p),reseated=int((diff!=0).any(1).sum()),lateral=int((diff[:,0]!=0).sum()))
 # Plant in sheltered bands of colluvium, keeping the low tongue, the L3
 # facade site, bedrock shelves, terraces and walking zone clear.
 def hit(o,x,y):
  yes,pt,normal,_=o.ray_cast((float(x),float(y),300),(0,0,-1))
  return (pt.z,normal.z) if yes else (-999.,0.)
 def top(x,y):return max(hit(soil,x,y),hit(s.objects['TER_MainCliffCampus'],x,y))
 rng=np.random.default_rng(9081)
 x=rng.uniform(-190,-61,22600);y=rng.uniform(-174,142,len(x))
 grove=.55+.94*wave(.056*x,.061*y,7)+.41*wave(.29*x,.17*y,9)+.23*np.cos(.24*y-.15*x)
 prob=rng.random(len(x))
 picks=[]
 for i in np.flatnonzero(prob<grove):
  u,v=x[i],y[i]
  if k in ('V','W') and u> -105 and v> -31:continue
  if u> -65 and v> -95 or u> -83 and v> -22 or u>-99 and v>31 or u>-112 and v>64:continue
  if u< -146 and v< -27 or u<-157 and 33<v<84 or not space(u,v):continue
  z,n=top(u,v)
  if z<.98 or z>40 or n<.66 or hit(s.objects[rock],u,v)[0]>z+.1:continue
  if z<2 and prob[i]>.42:continue
  ht=(4.7+4.3*rng.random())*(.53+.47*ramp(.9,5,z))*(1+.19*grove[i])
  if u< -138:ht*=.79
  occ.add(key(u,v));picks.append([u,v,z,ht])
 if k in ('V','W'):
  # Short wind-exposed front stands, taller groups back from ledges.
  # Use the same mixed crown model. Clear the return on the east side for L3.
  rng2=np.random.default_rng(1845)
  for side in [-1,1]:
   yy=rng2.uniform(87,478,14500)
   yy[:900]=rng2.uniform(-44,-23,900)
   west,east=channel(yy,'P')
   dist=rng2.uniform(0,30,len(yy))
   xx=np.where(yy<0,rng2.uniform(-175,-146,len(yy)),np.where(side<0,west-dist,east+dist))
   mask=.53+.73*wave(xx*.18,yy*.078,7)+.36*wave(xx*.26,yy*.21,2)
   for i in np.flatnonzero(rng2.random(len(yy))<mask):
    u,v=xx[i],yy[i]
    if not space(u,v) or v<0 and side<0 or u>-128 or v<0 and u<-169:continue
    z,n=top(u,v)
    if z<1.18 or z>10.5 or n<.71 or hit(s.objects[rock],u,v)[0]>z+.04:continue
    ht=rng2.uniform(3.8,8.8)*(.62+.38*ramp(1,5,z))*(1+.24*mask[i])
    if v<0:ht*=.54
    occ.add(key(u,v));picks.append([u,v,z,ht])
 pos=np.array(picks)[:,:3];ht=np.array(picks)[:,3];n=len(pos)
 col=bpy.data.collections.new('L2e • Lower slopes');s.collection.children.link(col)
 mats={1:bpy.data.materials['STUDY_Foliage_Evergreen_Spray'],4:bpy.data.materials['STUDY_Foliage_Hornbeam_Spray']}
 plant=_Plant(col,'L2e',5017,mats,[],twigs=True)
 pine=rng.random(n)<.33+.27*wave(.084*pos[:,0],.096*pos[:,1],7)
 for p0,h in zip(pos,ht):plant.branch(p0-[0,0,.78],p0+[0,0,h*.86],h*.022,h*.005,5)
 az=rng.uniform(0,6.283,n)
 for j in range(52):
  t=(j+rng.uniform(.1,.9,n))/52;ang=az+j*2.399+rng.uniform(-.23,.23,n)
  reach=np.where(pine,.39-.335*t,.43*np.sqrt(1-(2*t-1)**2))
  dc=np.c_[reach*np.cos(ang),reach*np.sin(ang),np.where(pine,.04+.15*t,.08+.165*t)]
  origin=pos.copy();origin[:,2]+=ht*(.12+.70*t)
  plant.spray(origin,ht*np.linalg.norm(dc,axis=1),np.where(pine,1,4),width=1.12,direction=dc)
 plant.finish();bpy.context.view_layer.update()
 bases=world(s.objects['STUDY_Foliage_Wood_L2e']).reshape(n,10,3)[:,:5].mean(1)
 cover=pos[:,2]-bases[:,2]
 assert np.max(abs(bases[:,:2]-pos[:,:2]))<.001 and min(cover)>.77 and min(bases[:,2])>Z
 table(M/f'{k}-stands.csv','x,y,surface z,height,root cover',np.c_[pos,ht,cover].round(4))
 rec['trees'].update(new=n,min_embed=min(cover),min_base=min(bases[:,2]),heights=np.percentile(ht,[10,50,90]))
