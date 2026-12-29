"""Rooted cover for the cut slopes, the inlet, and the lake-facing breaks. No visibility overrides."""
from metrics4 import *
from scipy.spatial import cKDTree
def prospects(soil,arch,tag,mode):
 rng=np.random.default_rng(74193)
 regions=[
 # name, extents, seed count, canopy heights, limiting grades, nominal coverage, max height of ground
 ('Autumn',46,165,-194,-69,6200,8.,23.1,1.32,.88,34.),
 ('Back',-69,-29,-189,-146,1700,5.6,15.12,1.31,.83,18.),
 ('Veil',-117,-95,-132,-100,1890,6.1,12.78,1.85,.86,12.),
 ('Cliff',-92,-53,-37,44,6508,3.41,11.41,3.97,.81,60.8),
 ('Face',-72,-38,-57,-10,2450,3.13,8.6,3.13,.69,56.),
 ('Brow',-101,-41,37,161,5328,3.01,8.68,3.46,.85,66.),
 ('Fir',-36,-9,204,317,2500,3.24,8.88,3.14,.72,61.),
 ('Rill',-55,-16,163,212,1412,3.62,7.43,2.78,.72,63.),
 ('Ditch',-116,-65,-92,-31,2182,1.97,6.92,2.18,.57,22.6),
 ('Heath',-98,-51,-33,41,2705,1.07,3.11,3.74,.46,60.),
 ('Rocks',-142,-109,-131,58,5540,1.34,4.06,2.31,.65,8.5),
 ('East',-141,-75,-161,-86,2740,1.91,4.82,2.41,.45,9.51),
 ('West',-114,-66,26,149,2810,1.68,4.38,3.37,.83,57.),
 ('Bush',-38,-14,207,313,3160,1.06,3.25,4.01,.71,58.),
 ('Water',-68,93,-197,-179,3210,1.07,2.41,1.91,.5,3.9)]
 pool=[];labels=[]
 for name,x0,x1,y0,y1,count,lo,hi,maxs,cut,maxz in regions:
  xy=rng.uniform([x0,y0],[x1,y1],(count,2));x,y=xy.T
  h=rng.uniform(lo,hi,count)
  z,s,slope=soil(xy,True);p0=np.c_[xy,z];r=.481*h;top=z+h
  valid=(z>.61)&(z<maxz)&(slope<maxs)
  # Never plant across the launch lawn or the protected P5 stair, including the outer stair stringer.
  valid&=((x<-48.-r)|(x>44.+r)|(y>4.5)|(y<-181.-r)) & (lowerpath(x,y)<.05)
  patch=.74+.279*irregular(x*1.46,y*1.46)+.178*np.cos(.51*x+.21*y)
  valid&=rng.random(count)<np.clip(patch*cut,.061,1.)
  if name in ['Back','Autumn','Water']:
   eye=TEST['below'];tow=(p0-eye[:3])@axes(eye)[2]
   center=p0.copy();center[:,2]+=h*.55
   u=pixel('below',eye,center)
   border=(abs(u[:,0]-size['below'][0]/2)-size['below'][0]/2)*tow/focal('below',eye)
   valid&=(border>h*.81+1.91)&(np.abs(x-4)>8.)
   # Model the reference mass of trees without filling the air between the bridge supports.
   u=pixel('autumn',TEST['autumn'],np.c_[x,y,z+h*1.08]);yline=np.interp(u[:,0],[-91.,10.,473.,739.,850.,1120.,1280.,1448.,1600.,1870.],[708.,705.,659.,675.,636.,598.,490.,505.,405.,372.])
   valid&=(u[:,1]>yline-35.)&(u[:,0]>-98.)&(u[:,0]<2120.)
  elif name=='Veil':
   # Maximum crest allows a small difference of parallax to reveal the conservatories in Higher.
   top=np.minimum(top,15.81+.74*np.sin(.91*x+.38*y))
   h=top-z;r=.495*h
   u=pixel('low',TEST['low'],np.c_[x,y,z+h])
   v=pixel('high',TEST['high'],np.c_[x,y,z+h])
   valid&=(u[:,0]>5670.)&(u[:,0]<7904.)&(u[:,1]>1314.)&(v[:,1]>1718.)&(h>4.91)
  elif name in ['Cliff','Brow','Face','Heath']:
   valid&=(top<65.65)&(z>12.46)
   valid&=(x<-51.)|(y>33.)|(y<-26.)
   if name=='Cliff':
    # Sunlit stepping stone through the middle of the bluff.
    valid&=(rng.random(count)>.88)|~((x>-82.)&(x<-64.)&(y<-3.)&(z<41.7)&(z>27.))
  elif name in ['Bush','Fir','Rill']:
   valid&=(z>16.)&(top<61.75)
  ii=np.flatnonzero(valid)
  for i in ii:labels.append(name)
  pool.append(np.c_[p0[ii],h[ii],r[ii],slope[ii]])
 q=np.vstack(pool);label=np.array(labels);pos=q[:,:3];ht=q[:,3];rad=q[:,4];x,y,z=pos.T
 ok=~crown3.exclusions(pos,rad,ht)
 ok|=label=='Veil'
 # Double-check all projected toes, new East bank and the clear edge of each built mass.
 ok&=arch(pos)<z-.21
 for uv in ringpoints(8,1.):
  loc=pos[:,:2]+uv*(rad*1.118+.47)[:,None]
  ok&=arch(loc)<z-.1
  ok&=np.where(ht>7.,soil(pos[:,:2]+uv*.21)>z-1.12,True)
 top=pos.copy();top[:,2]+=1.1*ht
 ok&=(np.minimum(shelter('low',top),shelter('high',top))>1.7)
 prior=np.load(M/(tag+'-trees.npz'));orig=prior['pos'];rr=prior['radius']*prior['scale']
 d,i=cKDTree(orig[:,:2]).query(pos[:,:2],k=3)
 ok&=np.all(d>.402*(rad[:,None]+rr[i])+.15,axis=1)
 # Variable-distance forest with ordered canopy succession. Permit overlapping branches, not clashing stems.
 q=q[ok];label=label[ok];root=q[:,:3];h=q[:,3];r=q[:,4]
 tree=cKDTree(root[:,:2]);keep=np.ones(len(q),bool)
 for i in range(len(q)):
  if not keep[i]:continue
  jj=np.array(tree.query_ball_point(root[i,:2],.603*(r[i]+np.max(r))+.4))
  jj=jj[jj>i]
  if not len(jj):continue
  dist=np.linalg.norm(root[i,:2]-root[jj,:2],axis=1)
  off=abs(root[i,2]-root[jj,2])
  ix=dist<(.46+(r[i]+r[jj])*.467)*np.clip(1.-off/(h[i]+h[jj]),.56,1.)
  keep[jj[ix]]=False
 pos=root[keep];h=h[keep];label=label[keep];s=q[keep,5];z=pos[:,2]
 strength=.36+.19*np.cos(.13*pos[:,0]+.15*pos[:,1])-.21*np.isin(label,['Back','Autumn','Water'])
 ispine=(rng.random(len(pos))<strength)&(h>3.)
 tints=rng.choice([0,2,3,4,5],[len(pos)],p=[.29,.11,.11,.34,.15]);tints[ispine]=1
 cover=np.minimum(z-.092,np.clip(.57+h*.044+.14*s,.6,1.43))
 assert cover.min()>.42
 return dict(pos=pos,h=h,tint=tints,cover=cover,label=label,slope=s)
def extras(t,plants,tag,d,mode):
 planted(mode)
 soil=Field(t,bed)
 arch=Field(t,lambda k:not bed(k)and k!='L2_Water')
 rec=prospects(soil,arch,tag,mode)
 dst=d/'packet';dst.mkdir(exist_ok=True,parents=True)
 np.savez(dst/'grove.npz',**rec)
 print(d,'grove',len(rec['pos']),np.percentile(rec['h'],[0,25,75,100]),Counter(rec['label'].tolist()),flush=True)
 table(d/'grove.csv','zone,x,y,ground,height,embed,tint,grade',([name,*pt,h,c,int(i),s]for name,pt,h,c,i,s in zip(rec['label'],rec['pos'].round(3),rec['h'].round(3),rec['cover'].round(3),rec['tint'],rec['slope'].round(3))))
 return rec
if __name__=='__main__':
 for mode,tag in [('arcade','estuary4'),('west','shore4')]:
  data=dict(np.load(M/(tag+'-raw.npz')))
  extras(data,None,tag,R/('Trial'+tag),mode)
