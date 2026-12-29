"""Relocate by original planting groups only. Additional trees are distant stand proxies."""
import bpy,bmesh
import numpy as np
from inspect_l2 import coords,world
from survey import I,load,save,eye,high,M
from basin import wave,ramp
def remove_groups(o,a,mask):
 o.data.vertices.foreach_set('co',np.ascontiguousarray(a,np.float32).ravel())
 if mask.any():
  bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
  bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.flatnonzero(mask)],context='VERTS')
  bm.to_mesh(o.data);bm.free()
 o.data.update()
def ground(o,x,y):
 hit,p,n,face=o.ray_cast((float(x),float(y),5000),(0,0,-1))
 assert hit
 return p.z
def seat(s,k,soil,rec):
 # D's log identifies original indices deleted by L1. Vertex paths were compacted in order.
 changes={(g,j):(z,act) for g,j,x,y,b,z,act in load(I/'D-edits.json')['woodland']}
 rows=[]
 for f in sorted(I.glob('RearValley?.json')):
  tag=f.stem;g=load(f);pairs=[]
  wood=s.objects['STUDY_Foliage_Wood_'+tag];crown=s.objects['STUDY_Foliage_Leaves_'+tag]
  pos=world(wood);wa=ca=0
  for j,(i,x,y,z,cend) in enumerate(g):
   old,op=changes.get((tag,j),(z+.95,''))
   if op=='omit':continue
   wb=wa+((g[j+1][0]-i) if j+1<len(g) else len(pos)-wa)
   cb=ca+cend-(g[j-1][4] if j else 0)
   # Root ring has five vertices with barycentre at branch start.
   m=pos[wa:wa+5].mean(0)
   assert np.linalg.norm(m[:2]-[x,y])<.13,(tag,j,m,x,y)
   new=ground(soil,x,y);delta=new-old
   action='stay' if abs(delta)<.004 else ('omit' if new<1.2 else 'seat')
   if action!='stay':pairs.append((wa,wb,ca,cb,delta,action))
   rows.append((tag,j,x,y,old,new,action))
   wa=wb;ca=cb
  assert wa==len(pos) and ca==len(crown.data.vertices),(tag,wa,ca)
  if not pairs:continue
  for no,o in enumerate((wood,crown)):
   a=coords(o);mask=np.zeros(len(a),bool)
   for i,j,p,q,dz,op in pairs:
    sl=slice(p,q) if no else slice(i,j)
    if op=='omit':mask[sl]=True
    else:a[sl,2]+=dz
   remove_groups(o,a,mask)
 rec['trees']={n:sum(r[-1]==n for r in rows) for n in ('stay','seat','omit')}
 save(M/f'{k}-trees.json',rows)
 o=s.objects['STUDY_Ground_ValleyCanopy']
 a=coords(o).reshape(-1,24,3);v=world(o).reshape(-1,24,3);c=v[:,:12].mean(1);mask=np.zeros(len(c),bool)
 dz=[]
 for i,(x,y,h) in enumerate(c):
  z=ground(soil,x,y)
  # Respect the previous embedding for identical terrain. Replant only over changed cells.
  if x>-100 or y<15:continue
  if z<2:mask[i]=True
  else:
   offset=z+.25-v[i,:12,2].min()
   if offset<-.01 or offset>4.0:
    a[i,:,2]+=offset;dz.append(offset)
 remove_groups(o,a,mask.repeat(24))
 rec['canopy']=dict(old=len(a),omit=int(mask.sum()),seat=len(dz))
def material(name,wood=False):
 from study.surfaces import Graph
 mat=bpy.data.materials.new(name)
 mat.diffuse_color=(.075,.15,.092,1) if wood else (.12,.19,.136,1)
 g=Graph(mat);geo=g.node('NewGeometry',-6);pos=geo.outputs['Position']
 def split(src,axis):
  n=g.node('SeparateXYZ',-5);g.link(n,0,src);return n.outputs[axis]
 def add(a,b):return g.scalar('ADD',a,b)
 def mul(a,b):return g.scalar('MULTIPLY',a,b)
 n=g.noise(pos,.046,5)
 if wood:
  tint=g.mix(g.spread(g.noise(pos,.014),.26,.72),(.011,.037,.025,1),(.084,.145,.061,1))
  tint=g.mix(.6,tint,g.noise(pos,.37,3),mode='MULTIPLY')
  g.bump(g.noise(pos,.61,2),.51)
 else:
  stand=g.noise(pos,.0047,5)
  moss=g.mix(g.spread(stand,.30,.68),(.023,.056,.043,1),(.142,.197,.102,1))
  moss=g.mix(.54,moss,n,mode='MULTIPLY')
  shale=g.mix(g.spread(g.noise(pos,.0027,7),.27,.74),(.086,.108,.118,1),(.323,.307,.264,1))
  shale=g.mix(.45,shale,n,mode='MULTIPLY')
  bare=g.spread(add(split(pos,2),mul(620,stand)),585,1100)
  steep=g.spread(add(split(geo.outputs['Normal'],2),mul(.19,n)),.982,.825)
  tint=g.mix(g.scalar('MAXIMUM',bare,steep),moss,shale)
  g.bump(add(mul(.3,g.noise(pos,.24,4)),n),1.65,.53)
 g.finish(tint,.92)
 return mat
def grow(s,k,soil,col,rec):
 rng=np.random.default_rng(71227)
 # Identical candidate XY points and stand seeds. Dense headlands, thinning woods upslope.
 xy=[];ranges=[]
 for i,(n,x0,x1,y0,y1) in enumerate(((8500,-450,-125,78,550),(23400,-724,460,425,1340),(40000,-1070,1560,1260,3170),(18000,610,3340,390,2400))):
  x=rng.uniform(x0,x1,n);y=rng.uniform(y0,y1,n)
  keep=(x< -148)|(y>428)
  keep&=(x>-320-.54*y)&(x<280+1.47*y)
  stand=.49+.83*wave(x*.019,y*.016,1)+.38*wave(x*.063,y*.041,2)
  keep&=rng.random(n)<stand
  xy.extend(zip(x[keep],y[keep]));ranges.extend([i]*int(keep.sum()))
 xy=np.asarray(xy);i=np.array(ranges);x,y=xy.T
 z=np.array([ground(soil,u,v) for u,v in xy])
 height=rng.uniform(5.6,16,len(z))*(.59+.41*ramp(75,670,y))*(.48+.52*ramp(1,6,z))
 height*=1.-.5*ramp(190,324,z)
 keep=(z>1.45)&(z<270+wave(x*.006,y*.008,2)*64)
 # Trees here are closed masses to give the planted skyline a physical grain.
 sides=5;az=rng.random(len(z))*np.pi;fir=rng.random(len(z))<.6
 radius=height*np.where(fir,.251,.39)
 rings=[]
 for t,r in [(.17,.76),(.51,1.),(.76,.57)]:
  a=az[:,None]+np.arange(sides)*2*np.pi/sides+t*.8
  size=(radius*r*rng.uniform(.73,1.19,a.shape).T).T
  size*=np.where(fir,.99-.49*t,.72+.66*t)[:,None]
  h=z[:,None]+height[:,None]*(t+rng.uniform(-.083,.083,a.shape))
  rings.append(np.stack([x[:,None]+np.cos(a)*size,y[:,None]+np.sin(a)*size,h],axis=-1))
 start=np.c_[x,y,z-.64][:,None,:];end=np.c_[x+.14*radius,y-.1*radius,z+height][:,None,:]
 v=np.concatenate([start,*rings,end],axis=1)[keep]
 f=[]
 for j in range(sides):
  u=1+j;w=1+(j+1)%sides
  f.append([0,w,u])
  for a in (0,sides):f.extend([[u+a,w+a,w+a+sides],[u+a,w+a+sides,u+a+sides]])
  f.append([u+2*sides,w+2*sides,3*sides+1])
 faces=(np.array(f)[None]+np.arange(len(v))[:,None,None]*v.shape[1]).reshape(-1,3)
 mesh=bpy.data.meshes.new('L2 • Wooded headlands');mesh.from_pydata(v.reshape(-1,3).tolist(),[],faces.tolist())
 mesh.materials.append(material('L2 • Mixed distant woods',True))
 mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool));mesh.update()
 o=bpy.data.objects.new('STUDY_Foliage_L2_Woodland',mesh);col.objects.link(o)
 rec['stands']={'rooted':len(v),'min ground':z[keep].min().item(),'max ground':z[keep].max().item()}
 np.savez_compressed(M/f'{k}-wood.npz',roots=v[:,0],height=height[keep])
