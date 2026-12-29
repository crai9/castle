import numpy as np
import bpy,bmesh,json
from inspect_scene import coords,P
def replant(s,rec):
 # Remove only the complete trees with submerged roots. Re-seat by rigid Z translation.
 # Start/end indices are from replay of the accepted seed, checked vertex-for-vertex.
 s.view_layers[0].update();zobj=s.objects['TER_DistantValley']
 rows=[]
 for f in sorted((P/'measure').glob('RearValley?.json')):
  g=json.loads(f.read_text())
  wood=s.objects['STUDY_Foliage_Wood_'+f.stem];leaves=s.objects['STUDY_Foliage_Leaves_'+f.stem]
  groups=[]
  for j,(ix,x,y,z,end) in enumerate(g):
   hit,p,_,_=zobj.ray_cast((x,y,180),(0,0,-1));assert hit
   dz=p.z-(z+.95)
   if abs(dz)<.002:continue
   remove=p.z<1.15
   rows.append([f.stem,j,x,y,z+.95,float(p.z),'omit' if remove else 'seat'])
   groups.append((ix,g[j+1][0] if j+1<len(g) else len(wood.data.vertices),g[j-1][4] if j else 0,end,dz,remove))
  if not groups:continue
  for typ,o in enumerate([wood,leaves]):
   v=coords(o);mask=np.zeros(len(v),bool)
   for a,b,c,d,dz,remove in groups:
    sl=slice(c,d) if typ else slice(a,b)
    if remove:mask[sl]=True
    else:v[sl,2]+=dz
   o.data.vertices.foreach_set('co',v.ravel())
   if mask.any():
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.flatnonzero(mask)],context='VERTS')
    bm.to_mesh(o.data);bm.free()
   o.data.update()
 rec['woodland']=rows
 print('Woodland',len(rows),'omitted',sum(r[-1]=='omit' for r in rows),flush=True)


def legacy(s,rec):
 from inspect_scene import world
 from land import ramp
 valley=s.objects['TER_DistantValley'];slab=s.objects['TER_MainCliffCampus']
 s.view_layers[0].update()
 def ground(x,y):
  hit,p,_,_=valley.ray_cast((float(x),float(y),180.),(0,0,-1))
  assert hit
  return p.z
 # Return the outer edge of the fine mesh under the coarse valley, avoiding a visible skirt.
 u=coords(slab);t=u[:193*181];x,y,z=t.T
 border=ramp(-135,-148,x)*ramp(-107,-68,y)*ramp(105,91,y)
 ix=np.where(border>0)[0]
 targets=np.array([ground(x[i],y[i])-.45 for i in ix])
 z[ix]+=border[ix]*(targets-z[ix])
 slab.data.vertices.foreach_set('co',u.ravel());slab.data.update()
 rec['seam_vertices']=len(ix)
 if 'STUDY_Ground_ValleyCanopy' not in s.objects:return
 # Legacy campus lobes are pairs of twelve-vertex icospheres with no trunks.
 obj=s.objects['STUDY_Ground_ValleyCanopy'];v=world(obj).reshape(-1,24,3);a=coords(obj).reshape(-1,24,3)
 centres=v[:,:12].mean(1);keep=np.ones(len(v),bool);moves=[]
 for j,(cx,cy,cz) in enumerate(centres):
  if cx< -366 or cy>174:continue
  h=ground(cx,cy)
  if h<2.0:
   keep[j]=False
  else:
   delta=h+.45-v[j,:12,2].min()
   if delta<0:
    a[j,:,2]+=delta;moves.append([j,delta])
 obj.data.vertices.foreach_set('co',a.ravel())
 bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
 bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.flatnonzero(~keep.repeat(24))],context='VERTS')
 bm.to_mesh(obj.data);bm.free();obj.data.update()
 rec['legacy_crowns']={'omitted':int((~keep).sum()),'seated':len(moves),'total':len(v),'max_drop_m':float(max(-m[1] for m in moves))}
 print('Legacy',rec['legacy_crowns'],flush=True)
