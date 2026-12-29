from inspect3 import *
def reseat(s,plan):
 o=s.objects
 def clear(v,pad):
  return plan.hit(v,pad)
 def ground(x,y):
  ok,p,_,_=o['TER_DistantValley'].ray_cast((x,y,300),(0,0,-1))
  return p.z if ok else -10
 def write(ob,v):
  assert np.allclose(np.asarray(ob.matrix_world)[:3,:3],np.eye(3))
  ob.data.vertices.foreach_set('co',np.ascontiguousarray(v.reshape(-1,3)-np.array(ob.location),np.float32).ravel());ob.data.update()
 rng=np.random.default_rng(31225);rows=[]
 centers=np.vstack([np.loadtxt(I/'l2e/measure/W-stands.csv',delimiter=',',skiprows=1)[:,:2],np.load(I/'l2e/measure/W-wood.npz')['roots'][:,:2]])
 used=[p for p in centers if -220<p[0]<-115 and 0<p[1]<221]
 for tag,t,m,ring,depth in [('L2e',52,10,5,.8),('L2Reach0',30,8,4,.64)]:
  w=o['STUDY_Foliage_Wood_'+tag];c=o['STUDY_Foliage_Leaves_'+tag]
  stem=world(w).reshape(-1,m,3);leaf=world(c).reshape(t,len(stem),4,3).transpose(1,0,2,3).copy()
  roots=stem[:,:ring].mean(1)
  near=np.where((roots[:,0]<-110)&(roots[:,0]>-205)&(roots[:,1]>19)&(roots[:,1]<170))[0]
  if tag=='L2Reach0':
   tree=o['STUDY_Foliage_L2_Woodland'];v=world(tree).reshape(-1,17,3)
   lookup={tuple(np.round(p[:2],2)):j for j,p in enumerate(v[:,0])}
  for j in near:
   x,y,z=roots[j];parts=[stem[j],leaf[j].reshape(-1,3)]
   if tag=='L2Reach0':
    idx=lookup.get(tuple(np.round([x,y],2)))
    if idx is None:idx=np.linalg.norm(v[:,0,:2]-[x,y],axis=1).argmin()
    assert np.linalg.norm(v[idx,0,:2]-[x,y])<.005
    parts.append(v[idx])
   if not clear(np.vstack(parts),0.85).any():continue
   occ=np.array(used);az=rng.random(5200)*np.pi*2;rr=np.linspace(1,113,len(az))
   for a,b in zip(x+rr*np.cos(az),y+rr*np.sin(az)):
    if a>-143 or b<12 or a<-187 or b>205 or np.min((occ[:,0]-a)**2+(occ[:,1]-b)**2)<1.58**2:continue
    if o['TER_L2e_Bedding'].ray_cast((a,b,300),(0,0,-1))[0]:continue
    h=ground(a,b)
    if h<1.35:continue
    d=np.array([a-x,b-y,h-depth-z])
    if clear(np.vstack(parts)+d,1.7).any():continue
    for part in parts:part+=d
    used.append([a,b]);rows.append([tag,int(j),x,y,z,a,b,h-depth,h,float(np.linalg.norm(d[:2]))]);break
   else:raise ValueError((tag,j,x,y))
  write(w,stem);write(c,leaf.transpose(1,0,2,3))
  if tag=='L2Reach0':write(tree,v)
  assert np.max(abs(world(c).reshape(t,len(stem),4,3).transpose(1,0,2,3)-leaf))<.003
 bpy.context.view_layer.update()
 tab(plan.k+'-trees.csv','group,index,old x,old y,old z,x,y,z,soil,plan move',rows)
 return dict(count=len(rows),maxMove=max([r[-1]for r in rows]+[0]))
def checktrees(s,p):
 from types import SimpleNamespace
 from greybox.plate_visibility import evaluated_triangles
 picked=[];contact={}
 for o in s.objects:
  if not plants(o) or o.type!='MESH' or o.hide_render:continue
  v=world(o);x,y,z=v.T
  if ((x<-120)&(x>-220)&(y>5)&(y<155)).any():picked.append(o)
  if (o.name.endswith(('L2Reach1','RearValley0','RearValley4')) and 'Foliage' in o.name) or o.name.endswith('ValleyCanopy'):
   if o not in picked:picked.append(o)
  near=(x<-110)&(x>-220)&(y>40)&(y<170)
  if near.any():
   hit=p.hit(v[near],0)
   if hit.any():contact[o.name]=int(hit.sum())
 a=evaluated_triangles(SimpleNamespace(objects=picked),bpy.context.evaluated_depsgraph_get())
 c=a['v'][a['f'][:,0]];keep=(c[:,0]<-44)&(c[:,0]>-442)&(c[:,1]<690)
 idx,fi=np.unique(a['f'][keep],return_inverse=True)
 np.savez(M/f'{p.k}-canopy.npz',v=a['v'][idx],f=fi.reshape(-1,3),ids=a['ids'][keep],names=a['names'])
 print('Plant contact',contact,flush=True);return contact
