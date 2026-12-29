from inspect3 import *
from rise import *
def hit(v,p=.0):
 x,y,z=v.T
 mask=(x>=-128-p)&(x<=-113.8+p)&(y>=41.86-p)&(y<=49.5+p)
 mask|=(x>=-97.8-p)&(x<=-79.95+p)&(y>=-19.1-p)&(y<=-6.5+p)
 mask|=(y>=10-p)&(y<=65.5+p)&(x>=np.interp(y,ys,xs)-2.06-p)&(x<=np.interp(y,ys,xs)+3.55+p)
 for X,Y,r,_,_,t in TOWERS.values():mask|=((x-X)**2+(y-Y)**2<(r+.55+p)**2)&(z<t)
 return mask
def soil(s,x,y):
 vals=[]
 for n in ['TER_MainCliffCampus','TER_DistantValley','TER_L2e_Bedding']:
  o=s.objects[n];assert np.allclose(np.asarray(o.matrix_world),np.eye(4))
  ok,loc,_,_=o.ray_cast((x,y,300),(0,0,-1))
  if ok:vals.append((loc.z,n))
 return max(vals)
def treeparts(s):
 w,c=[s.objects['STUDY_Foliage_'+k+'_L2e']for k in ['Wood','Leaves']]
 stem=world(w).reshape(-1,10,3);leaf=world(c).reshape(52,len(stem),4,3).transpose(1,0,2,3).copy()
 return w,c,stem,leaf,stem[:,:5].mean(1)
def reseat(s,k):
 w,c,stem,leaf,roots=treeparts(s);rows=[];rng=np.random.default_rng(309)
 for j,(x,y,z) in enumerate(roots.copy()):
  if not (-140<x<-74 and -28<y<85):continue
  v=np.vstack([stem[j],leaf[j].reshape(-1,3)])
  if not hit(v,.38).any():continue
  for t,r in zip(rng.random(4500)*2*pi,np.linspace(.75,42,4500)):
   a,b=x+cos(t)*r,y+sin(t)*r
   if a<-133 or a>-101 or np.min((roots[:,0]-a)**2+(roots[:,1]-b)**2)<1.65**2:continue
   h,n=soil(s,a,b)
   if n=='TER_L2e_Bedding' or h<3 or h>29:continue
   delta=np.array([a-x,b-y,h-.8-z])
   if hit(v+delta,.85).any():continue
   stem[j]+=delta;leaf[j]+=delta;roots[j]+=delta
   rows.append([j,x,y,z,a,b,h-.8,h,n,r]);break
  else:raise ValueError((j,x,y))
 for ob,v in [(w,stem),(c,leaf.transpose(1,0,2,3))]:
  assert np.allclose(np.asarray(ob.matrix_world)[:3,:3],np.eye(3))
  ob.data.vertices.foreach_set('co',np.ascontiguousarray(v.reshape(-1,3)-np.array(ob.location),np.float32).ravel());ob.data.update()
 bpy.context.view_layer.update()
 tab(k+'-trees.csv','index,oldX,oldY,oldZ,x,y,z,soil,mesh,planMove',rows)
 return dict(count=len(rows),maxMove=max(r[-1] for r in rows))
def checktrees(s,k):
 from types import SimpleNamespace
 from greybox.plate_visibility import evaluated_triangles
 w,c,stem,leaf,roots=treeparts(s)
 for row in list(csv.reader((M/(k+'-trees.csv')).open()))[1:]:
  x,y,z=roots[int(row[0])];assert abs(soil(s,x,y)[0]-z-.8)<.004
 picked=[];contacts={}
 for o in s.objects:
  if o.type!='MESH' or o.hide_render or not plants(o):continue
  v=world(o);x,y,z=v.T;near=(x>-145)&(x<-70)&(y>-40)&(y<90)
  if not near.any():continue
  picked.append(o);count=int(hit(v[near]).sum())
  if count:contacts[o.name]=count
 a=evaluated_triangles(SimpleNamespace(objects=picked),bpy.context.evaluated_depsgraph_get())
 x,y,z=a['v'].T;sel=((x>-167)&(x<-45)&(y>-115)&(y<190))[a['f']].any(1)
 ix,f=np.unique(a['f'][sel],return_inverse=True)
 np.savez(M/(k+'-leaves.npz'),v=a['v'][ix],f=f.reshape(-1,3),names=a['names'],ids=a['ids'][sel])
 return contacts
