from inspect_l2 import *
import relief,outcrops,wood
from survey import *
from basin import *
def redo(soil,k,grey,rec):
 a,n,drop,seam,pp=relief.build_patch(k)
 old=soil.data
 g=relief.q;count=g['z'].size;orig=coords(soil)
 assert np.array_equal(g['z'],orig[:count,2].reshape(g['z'].shape))
 assert n.max()-count+1>0
 n[n>=count]+=len(orig)-count
 seam[seam>=count]+=len(orig)-count
 v=np.vstack([orig,np.zeros((n.max()+1-len(orig),3),np.float32)])
 v[n]=a
 ng=(len(g['xs'])-1)*(len(g['ys'])-1)
 keep=np.ones(len(old.polygons),bool);keep[drop]=False
 mats=np.empty(len(keep),np.int32);old.polygons.foreach_get('material_index',mats)
 indices=np.r_[mats[keep],mats[pp]]
 top=faces(grid(g['xs'],g['ys'],g['z']))[keep[:ng]].tolist()
 top.extend([list(old.polygons[i].vertices) for i in range(ng,len(keep))])
 top.extend(seam.tolist())
 quads=n.ravel()[faces(a)]
 top.extend(quads.tolist())
 if not grey:
  # Retain slot assignments away from the bank. Use the existing upland terrain
  # material on the continuous new bank surface through the old apron seam.
  mid=v[quads].mean(1)
  mask=(mid[:,1]>-65)&(mid[:,1]<570)&(mid[:,0]>-359)&(mid[:,0]<-123)
  indices[-len(mid):][mask]=1
 mesh=bpy.data.meshes.new('Bank grid '+k);mesh.from_pydata(v.tolist(),[],top)
 for mat in old.materials:mesh.materials.append(mat)
 mesh.polygons.foreach_set('material_index',indices)
 if not grey:
  smooth=np.empty(len(keep),bool);old.polygons.foreach_get('use_smooth',smooth)
  mesh.polygons.foreach_set('use_smooth',np.r_[smooth[keep],smooth[pp]])
 mesh.update();assert not mesh.validate()
 soil.data=mesh;bpy.context.view_layer.update()
 rec['bank_grid']=[*a.shape[:2],len(drop),len(seam)]
 rec['grid changes']=int((abs(a[:,:,2]-relief.oldz(a[:,:,0],a[:,:,1]))>.001).sum())
 np.savez(M/f'{k}-indices.npz',n=n,quads=quads)
def stone(s,k,grey,rec):
 # Use the same detailed D surface for the base anchors in the layout.
 def top(x,y):
  h=wood.ground(s.objects[valley],x,y)
  if x>=-148 and y<=105:h=max(h,float(relief.slab(relief.main,np.array(x),np.array(y))))
  return h
 v,f,r=outcrops.sheets(k,top)
 m=bpy.data.meshes.new(outcrops.rock);m.from_pydata(v.tolist(),[],f.tolist());m.update()
 assert not m.validate()
 m.materials.append(bpy.data.materials['MAT_GB_TerrainRock'])
 obj=bpy.data.objects.new(outcrops.rock,m);s.collection.objects.link(obj)
 bpy.context.view_layer.update()
 rec['sheets']=len(r)
 table(M/f'{k}-sheets.csv','group,x,y,foot z,rise',r)
