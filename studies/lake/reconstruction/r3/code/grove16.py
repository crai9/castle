from land16 import *
from bracken16 import fronds16
from green3 import groups3,TW,TL,originalplants
from screen4 import alltrees
from scipy.spatial import cKDTree
from safety5 import protected5
def shiftmain16(t,v,r,target=(-10.952,-5.344)):
 g=Field(t,bed)
 x=np.flatnonzero(r['name']=='Tree_T16_00')
 assert len(x)==1
 i=x[0];p=pos16(*target,0.)
 p[2]=g(p[None,:])[0]-r['cover'][i]
 shift=p-r['pos'][i]
 name=str(r['name'][i])
 arr=groups3()
 for key,a in [(TW+name,arr[-1]),(TL+name,arr[-2])]:
  assert np.all(a[name]==i)
  if key not in v:v[key]=originalplants()[key].copy()
  v[key]+=shift
 r['pos'][i]=p;r['how'][i]='newbank'
 print('frame tree',int(i),p.round(3),shift.round(3),r['cover'][i])
 return v,r
def forest16(t,mode,tag):
 v,r=model15.forest13(t,mode,tag,settings=model15.plan15()[0])
 shiftmain16(t,v,r)
 fronds16(t,v,tag)
 np.savez(M/(tag+'-trees.npz'),**r)
 return v,r
def verge16(p,r):
 x,y=local16(p).T
 # Elliptic clearance for the guard room and both sides of the projecting ledge.
 a=np.maximum.reduce([side16-.235-x,x-east16-.283,np.zeros_like(x)])
 b=np.maximum.reduce([-2.266-y,y-4.843,np.zeros_like(y)])
 return np.hypot(a,b)-(r+.183)
def understory16(t,tag,d=None,sites=None):
 r=dict(np.load(R/'Cloister15/packet/grove.npz')) if sites is None else sites
 pos=r['pos'];q=local16(pos)
 h=r['h'];g=Field(t,bed)
 old=pos.copy()
 # Relocate trees caught in masonry to the flanks rather than repeating the crown cards.
 rad=h*.39+.221
 keep=verge16(pos,rad)>.0
 ii=np.flatnonzero(~keep)
 top=np.flatnonzero((np.abs(q[:,0]+2.)<25)&(np.abs(q[:,1])<21))
 print('shifting',len(ii),list(map(int,ii)))
 rng=np.random.default_rng(117401)
 points=rng.uniform([-17.637,-10.7],[10.64,13.63],(6500,2))
 candidates=np.c_[p16+points@B16,np.zeros(len(points))]
 z,n,s=g(candidates,True);candidates[:,2]=z
 path=protected5();walk=cKDTree(path[:,:2]).query(candidates[:,:2])[0]
 ok=(z>28.2)&(z<57.6)&(walk>6.3)&(s<1.07)&((points[:,1]>-2.68)|(points[:,0]<-7.7)|(points[:,0]>3.07))
 obstacles=Field(t,lambda n:not bed(n) and not n.startswith(('STUDY_','L2_')))
 ok&=obstacles(candidates)-z<.34
 assert ok.any()
 anchor=np.stack([np.clip(q[:,0],-9.,3.),np.clip(q[:,1],-4.,7.)],axis=-1)
 for i in ii[np.argsort(-h[ii])]:
  others=top[keep[top]]
  eg=cKDTree(pos[others,:2]).query(candidates[:,:2])[0]
  valid=ok&(verge16(candidates,rad[i])>0.)&(eg>min(.875+h[i]*.118,1.84))
  value=np.linalg.norm(points-anchor[i],axis=1)+np.abs(z-pos[i,2])*.55+2.1*s-2.18*eg.clip(max=4.1)
  j=np.argmin(np.where(valid,value,1.e9))
  assert valid[j]
  pos[i]=candidates[j];keep[i]=True
 z,n,s=g(pos,True)
 diff=z-pos[:,2];pos[:,2]=z
 use=np.flatnonzero(np.linalg.norm(pos-old,axis=1)>.0003)
 print('additional seating',len(use),np.round([diff.min(),diff.max()],3))
 r['slope'][use]=s[use]
 if d:
  np.savez(d/'packet/grove.npz',**r)
  table(d/'grove.csv','zone,x,y,ground,height,embed,tint,grade',([name,*pt,h,c,int(i),s]for name,pt,h,c,i,s in zip(r['label'],r['pos'].round(3),r['h'].round(3),r['cover'].round(3),r['tint'],r['slope'].round(3))))
  table(d/'postern-grove.csv','index,x0,y0,z0,x,y,z,old_h,cover,ground',([i,*old[i],*pos[i],h[i],r['cover'][i],n[i]]for i in use))
 return r
def canopy16(t,v,tag,d,mode):return understory16(t,tag,d)
def test16(t,tag):
 v=dict(np.load(M/'m15-forest.npz'));r=dict(np.load(M/'m15-trees.npz'))
 rec=understory16(t,tag)
 shiftmain16(t,v,r)
 fronds16(t,v)
 q=combine(alltrees(t,v,'arcade'),groveModel16(rec))
 for n,box in [('low',[4570,983,5540,1620]),('high',[4470,891,5180,1314]),('autumn',[84,646,314,868])]:
  p=pairs15()['core'][n]
  diag(q,tag+'-trees',n,p,803,box)
if __name__=='__main__':
 g=preview16()
 report16(g)
 test16(g,'room16')
def strays16(t,v,rec):
 plants=alltrees(t,v,'arcade');extra=groveModel16(rec);full=combine(plants,extra)
 n='low';p=pairs15()['core'][n]
 box=[4890,1186,5180,1413]
 m=frustum(n,p,box,485)
 f,d=raster_faces(full,*m);a=np.r_[full['ids'],-1][f]
 y,x=np.where(f>=0)
 b=np.r_[full['names'],np.array(['sky'])]
 print(Counter(b[a].ravel().tolist()).most_common(14))
 for k in np.unique(a):
  if b[k].startswith('R3_Postern_') or k==-1:continue
  v=full['v'][np.unique(full['f'][f[a==k]])]
  q=local16(v)
  print(k,b[k],len(v),np.r_[q.min(0),q.max(0),v[:,2].min(),v[:,2].max()].round(2))
 return full
