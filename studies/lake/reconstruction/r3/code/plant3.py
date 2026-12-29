from green3 import *
from scipy.spatial import cKDTree
def clearance(n,k='low'):
 if k=='low':
  x=[2190,2310,2470,2620,2750,2840,2945,3012,3077,3150,3225,3310,3370,3422,3520,3615,3710,3800,3920]
  y=[2160,2175,2190,2140,2150,2110,2094,1998,1773,1670,1585,1450,1370,1285,1190,1114,1089,1011,932]
 else:
  x=[2520,2770,2940,3030,3123,3182,3240,3280,3340,3380,3460,3515,3610,3675,3760]
  y=[1480,1475,1465,1443,1457,1430,1293,1227,1011,906,837,774,737,714,689]
 return np.array(x),np.array(y)
def headroom(n,q,back=False):
 # Minimum clearance between a surveyed profile and conservative planted envelope.
 u,y=pixel(n,cam[n],q).T
 a,b=clearance(None,n);e=np.interp(u,a,b)
 if n=='high':
  # Allow woodland under the distant horizontal ridge and behind the first tower,
  # retaining the shoulder in front of the mountains.
  rear=ease(170.,217.,q[...,1])
  e=e-rear*(142.+61.*ease(3100.,3290.,u))
  e=e-104*ease(3260.,3120.,u)*ease(153.,171.,q[...,1])
 return np.where((u>a[0])&(u<a[-1]),y-e,400.)
def sky(x):
 return np.minimum(headroom('low',x),headroom('high',x))
def treeLimits(a,g):
 r,n,l,idx,leaf,wood=g
 top=np.zeros(len(r));rad=np.zeros(len(r))
 for key,i in idx.items():
  q=leaf[key];d=a[TL+key]-r[q]
  np.maximum.at(top,q,d[:,2]);np.maximum.at(rad,q,np.linalg.norm(d[:,:2],axis=1))
 return top,rad
def wholechanges(a,g,new,factor):
 r,n,l,idx,leaf,wood=g;change={}
 for k,i in idx.items():
  for tag,ix in [(TW+k,wood[k]),(TL+k,leaf[k])]:
   if not np.any(np.abs(new[i]-r[i])>.0002)and np.all(factor[i]==1):continue
   v=a[tag];q=v-r[ix];u=factor[ix]
   fixed=q*u[:,None]+new[ix];change[tag]=fixed
 return change
def rangeTop(pos,radius,height):
 centre=pos.copy();centre[:,2]+=height
 pts=[centre]
 for dx,dy in ringpoints(6,1):
  q=centre.copy()
  q[:,0]+=dx*radius*.72;q[:,1]+=dy*radius*.72;q[:,2]-=height*.20
  pts.append(q)
 return np.min(sky(np.vstack(pts)).reshape(len(pts),-1),axis=0)
def suit(t,mode,verbose=False):
 from crown3 import exclusions,forestbeds
 field=any(k.startswith('R3_Field') for k in t['names'])
 a=originalplants();g=groups3()
 r,n,l,idx,leaf,wood=g
 b=Field(detail(),bed);af=Field(t,bed)
 legacy=b(r)-r[:,2];levels,obj,steep=af(r,True)
 # Respect original root embedment. Shift whole trunks and all their leaves together.
 add=levels-b(r);how=np.full(len(n),'retain',dtype=object)
 new=r.copy();new[:,2]+=add;how[abs(add)>.0001]='reseat'
 sc=np.ones(len(r))
 height,radius=treeLimits(a,g)
 room=Field(t,lambda s:not bed(s) and not s.startswith(('L2_Water','STUDY_Ground_','STUDY_Court_','STUDY_Foliage_')))
 walls=Field(t,lambda s:s.startswith(('West_','R3_','P3_HighRange','P3_HighLantern','P3_HighBlock','P3_RetainingWalls','P4_MiddleSpire')))
 actual=walls(r)>levels+.1
 if field:actual|=exclusions(new,radius,height)
 for dx,dy in ringpoints(6,1):
  xy=r[:,:2]+np.c_[radius*dx,radius*dy]*.73
  actual|=walls(xy)>levels+height*.29
 inside=(abs(add)>.001)|(r[:,0]<-30)&(r[:,0]>-160)&(r[:,1]>-69)&(r[:,1]<412)
 # Respect the entire native card envelope in both proposed shots and all site constraints.
 fail=np.full(len(r),500.)
 for k,q in idx.items():
  if not inside[q].any():continue
  v=a[TL+k].copy();v[:,2]+=add[leaf[k]]
  np.minimum.at(fail,leaf[k],sky(v))
 bad=(actual|((levels<.71)&(abs(add)>.05))|((fail< -8.)&inside)) & (r[:,1]<440)
 for k in ['Canopy_112','Canopy_113','Canopy_114','Canopy_115','Canopy_116','Canopy_117']:bad[idx[k]]=True
 # Seek nearby open ground first, preserving trunk age and tree height.
 ids=np.where(bad)[0]
 rng=np.random.default_rng(4001);N=240
 order=np.argsort(-radius[ids]);ids=ids[order]
 rs=radius[ids];hs=height[ids];old=r[ids];cnt=len(ids)
 disp=rng.uniform(0,1,(cnt,N))**1.4*np.clip(rs[:,None]*6.,11.,24.)
 submerged=(levels[ids]<.71)|(abs(add[ids])>5)
 disp[submerged,100:]=rng.uniform(14.,64.,(submerged.sum(),N-100))
 ang=rng.uniform(-np.pi,np.pi,disp.shape)
 dx=disp*np.cos(ang);dy=disp*np.sin(ang)
 dx[:,:7]=0;dy[:,:7]=0
 # avoid the campus itself, favour outside of partially excavated cuts
 cand=(old[:,None,:2]+np.stack([dx,dy],axis=-1))
 scale=np.clip(rng.normal(.88,.17,(cnt,N)),.49,1.)
 scale[:,::4]=1.;scale[:,:7]=np.array([1.,.90,.80,.72,.63,.55,.47])
 small=(old[:,0]<-112)&(old[:,1]<50);scale[small,7:16]*=.67
 # On the windy garden edge, plant younger exposed crowns around the end of the wall.
 for i,j in enumerate(ids):
  if n[j].startswith('Canopy_'):
   scale[i,7:100]=np.linspace(.315,.707,93);dx[i,7:100]-=4.
   cand[i,7:100,0]-=4.
 if field:cand[:,108:]=forestbeds(old,af,room,rng,N-108)
 flat=cand.reshape(-1,2)
 alt,at,sgrad=af(flat,True)
 cover=np.clip(legacy[ids,None],.5,1.11)*(.58+.42*scale)
 ht=np.c_[flat,alt-cover.ravel()]
 size=rs[:,None]*scale;h=hs[:,None]*scale
 head=rangeTop(ht,size.ravel(),h.ravel()).reshape(cnt,N)
 # Narrow near-field shadows have a separate distance to the 2m terrain.
 dist=np.linalg.norm(cand-old[:,None,:2],axis=-1)
 strike=room(ht)>alt+.12
 for off in ringpoints(5,1):
  cc=flat+off*size.ravel()[:,None]*.83
  strike|=room(cc)>(alt+.33*h.ravel())
 score=dist/np.maximum(1.,rs[:,None]*.86)+7.9*(1-scale)+np.maximum(0.,sgrad.reshape(cnt,N)-.84)*.65
 score+=np.maximum(-head-8,0)*.21
 if field:
  strike|=exclusions(ht,size.ravel(),h.ravel())|(alt<.775)|(sgrad>2.85)
  score+=np.maximum(dist-34.,0.)*-.24/np.maximum(1.,rs[:,None]*.86)
  score+=np.maximum(-head-19.,0)*1.4
 score+=strike.reshape(cnt,N)*23000.
 score+=np.maximum(.62-alt.reshape(cnt,N),0)*130.
 # Preserve minimum crown and stem spacing. Never change camera visibility flags.
 keep=np.flatnonzero(~bad)
 other=cKDTree(new[keep,:2]);dd,ii=other.query(flat,k=4)
 density=((size.ravel()[:,None]+radius[keep[ii]])*.66-dd)
 score+=np.maximum(density,0).sum(1).reshape(cnt,N)*2.45+(dd[:,0]<.95).reshape(cnt,N)*11.
 HT=ht.reshape(cnt,N,3);placements=[];actualPenalty=[]
 for i,j in enumerate(ids):
  if i and i%64==0:earlier=cKDTree(new[ids[:i],:2])
  if i>=64:
   e,qq=earlier.query(cand[i],k=8)
   den=.68*(size[i,:,None]+radius[ids[qq]]*sc[ids[qq]])-e
   score[i]+=np.maximum(den,0).sum(1)*3.4+28.*(e[:,0]<1.12)
  if i%64:
   ix=ids[i-i%64:i]
   distances=np.linalg.norm(cand[i,:,None,:]-new[ix,:2][None,:,:],axis=2)
   den=.67*(size[i,:,None]+radius[ix]*sc[ix])-distances
   score[i]+=2.9*np.maximum(den,0).sum(1)+11*(distances.min(1)<.95)
  opt=score[i].argmin();new[j]=HT[i,opt];sc[j]=scale[i,opt]
  how[j]='relocate' if dist[i,opt]>.05 else 'understory'
  actualPenalty.append((str(n[j]),l[j],round(float(score[i,opt]),1),int(strike.reshape(cnt,N)[i,opt]),round(float(head[i,opt]),1)))
 if verbose:
  print('initial',len(ids),'collisions',sum(actual),'choices',Counter(how.tolist()),'worst',sorted(actualPenalty,key=lambda z:z[2])[-6:])
  for k in idx:
   if k.startswith('Canopy_11')and bad[idx[k]].any():
    j=idx[k][0];print(k,old[np.where(ids==j)[0][0]].round(1),new[j].round(1),sc[j].round(2))
 result=dict(name=n,root=r,slot=l,pos=new,how=how.astype(str),scale=sc,cover=af(new)-new[:,2],height=height,radius=radius,initial=legacy,obstacle=actual)
 return wholechanges(a,g,new,sc),result
def follow_cards(t,changes,mode):
 # Re-bed small disconnected foliage fans and intact outcrops to the displaced soil.
 a=originalplants();J=detail()
 old=Field(J,bed);soil=Field(t,bed);embeds={}
 for key,v in a.items():
  if key.endswith('_f') or key in changes:continue
  if key.startswith('STUDY_Foliage_Rear'):
   cnt=parts(a,key)
   assert len(set(cnt))==1
   block=cnt[0]
  elif key.startswith(('STUDY_Foliage_Leaves_RearScree','STUDY_Foliage_Leaves_RearBank','STUDY_Foliage_Leaves_RearBridgeGrass','STUDY_Foliage_Leaves_RearDaisies','STUDY_Foliage_Leaves_RearShrubLitter','STUDY_Foliage_Leaves_RearVerges','STUDY_Foliage_Leaves_Scree','STUDY_Foliage_Leaves_Meadow')):
   block=4
  elif key=='STUDY_Ground_ValleyCanopy':block=24
  else:continue
  q=v.reshape(-1,block,3);centre=q.mean(1)
  near=(centre[:,0]>-200)&(centre[:,0]<87)&(centre[:,1]>-385)&(centre[:,1]<416)
  if not near.any():continue
  dz=np.zeros(len(centre))
  pts=centre[near];before=old(pts);after=soil(pts);dz[near]=after-before
  if abs(dz).max()<.0004:continue
  w=q.copy();w[:,:,2]+=dz[:,None];changes[key]=w.reshape(-1,3)
  embeds[key]=[int((abs(dz)>.0003).sum()),float(dz.min()),float(dz.max())]
 return embeds
def run(mode='arcade',tag='flora'):
 t=model3(mode)
 v,rec=suit(t,mode,True)
 print('changed',len(v))
 q=follow_cards(t,v,mode);print('adjusted',len(q),sum(z[0]for z in q.values()))
 print('root cover',rec['cover'].min(),rec['cover'][rec['how']!='retain'].min())
 np.savez(M/(tag+'-forest.npz'),**v);np.savez(M/(tag+'-trees.npz'),**rec)
 f=small_forest(v);g=combine(t,f,mountains())
 for n in ['low','high','wide']:
  d=report(g,n,label=tag,show=True,verbose=n!='wide')
if __name__=='__main__':run(*sys.argv[1:])
