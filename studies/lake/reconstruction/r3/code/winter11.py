"""Bound real step visibility over the winter A mask. Recover the foreground intersections."""
from rise11 import *
def treads(g,out=False,ww=1683):
 m,w,h=cam5('winter',ww)
 a,idx=counts(detail('J'),'winter',ww)
 f,depth=raster_faces(g,m,w,h);n=np.r_[g['names'],np.array(['Sky'])];k=np.r_[g['ids'],-1][f]
 result={}
 for key in ['P5_LowerSteps','P3_TerraceSteps']:
  j=(a==key)[idx];d=(n!=key)[k]&j
  result[key]=dict(old=int(j.sum()),lost=int(d.sum()),blockers=dict(Counter(n[k[d]].tolist())))
  if out:
   print(key,ww,result[key],flush=True)
   for b,cnt in Counter(n[k[d]].tolist()).items():
    if cnt==0 or b=='Sky':continue
    iy,ix=np.nonzero(d&(n==b)[k]);j1=f[iy,ix]
    tri=g['v'][g['f'][j1]]
    ids=np.unique(j1)
    print(b,'image',np.c_[ix,iy].min(0),np.c_[ix,iy].max(0),'world',tri.min((0,1)).round(2),tri.max((0,1)).round(2),'faces',len(ids))
    if b in ('TER_R3_Field','R3_Observatory_Foot'):
     ii=g['names'].tolist().index(b);allf=np.nonzero(g['ids']==ii)[0]
     if b.startswith('TER_'):
      # Each closed four-course spur in TER_R3_Field has 32 vertices.
      v=g['v'][np.unique(g['f'][allf])]
      print('blocks',len(v)/32)
      ids,s=np.unique((ids-allf.min())//60,return_counts=True)
      for kk in ids:
       y=v[kk*32:(kk+1)*32];print(kk,y.mean(0).round(3),y.min(0).round(2),y.max(0).round(2))
     else:
      v=g['v'][np.unique(g['f'][allf])]
      print('dome',v.mean(0),np.unique(v[:,2]).round(2)[:10],np.ptp(v,axis=0))
 return result
if __name__=='__main__':
 for tag in ['Ridge9','Quay9B','Gallery10']:
  t=detail(tag)
  for w in [1683,3366]:
   q=treads(t,True,w)
   if tag=='Gallery10':dump(study/(tag+'-steps'+str(w)+'.json'),q)
def frost11(g):
 t=select(g,lambda n:n.startswith(('R3_Observatory_','TER_R3_Field','P5_LowerSteps')))
 ix=indices(t,'TER_R3_Field')
 verts=t['v'][ix].reshape(-1,32,3)
 assert len(verts)==261
 v=verts[118].copy()
 assert np.linalg.norm(v.mean(0)-[-7.266,225.372,48.906])<.05
 full=detail('J')
 W=3366
 m,w,h=cam5('winter',W)
 a,j=counts(full,'winter',W)
 sel=(a=='P5_LowerSteps')[j]
 idx=t['names'].tolist().index
 def count(k):
  f,d=raster_faces(t,m,w,h);ids=np.r_[t['ids'],-1][f]
  return int(((ids==idx(k))&sel).sum())
 for dz in np.arange(0,2.11,.15):
  verts[118]=v-[0,0,dz]
  t['v'][ix]=verts.reshape(-1,3)
  n=count('TER_R3_Field')
  print('heel',round(dz,3),n)
  if n==0:break
 original=t['v'].copy();k='R3_Observatory_Foot'
 x=indices(t,k)
 point=score8.tip(t,'R3_Observatory_Finial');pose=TEST['up']
 print('original',point,pixel('up',pose,point))
 opt=[]
 for dy in np.arange(0,1.71,.1):
  for dx in [-.46,0.,.33,.57]:
   t['v'][x]=original[x]+[dx,-dy,0]
   n=count(k)
   if n>0:continue
   xyz0=point+[dx,-dy,0.]
   u=pixel('up',pose,xyz0)
   loss=np.linalg.norm(u-[535,1040])+math.hypot(dx,dy)*.81
   opt.append((loss,dx,-dy,*u))
 print(np.array(sorted(opt)[:10]).round(3))
