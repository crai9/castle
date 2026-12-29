"""Diagnostic placements. Each trial starts from independent D ground."""
import bpy
import numpy as np
from placements import WEST,rotation,move_drums,heights,gate
from inspect_scene import world,coords
from study.masonry import Block as SourceBlock,TRIM,WALL,SLATE
class Block(SourceBlock):
 def finish(self,col):
  # Preserve every shared material node. Resolve by role without resetting the shader.
  mesh=bpy.data.meshes.new(self.name);self.bm.to_mesh(mesh);self.bm.free();mesh.update()
  for name in self.materials:
   mat=bpy.data.materials.get(name)
   if not mat:mat=bpy.data.materials.new(name)
   mesh.materials.append(mat)
  o=bpy.data.objects.new(self.name,mesh);col.objects.link(o);return o
def change(o,v):
 m=np.array(o.matrix_world)
 a=(v-m[:3,3])@np.linalg.inv(m[:3,:3]).T
 o.data.vertices.foreach_set('co',np.ascontiguousarray(a,dtype=np.float32).ravel());o.data.update()
def terrace(s,col,key,x,y,z,r):
 # Closed, battered rock seat. Size comes from the proposed drum footprint.
 b=Block('L1_Seat_'+key)
 b.add_cylinder(x,y,-4.5,z-.35,r+2.4,r+.38,24,mat='MAT_GB_TerrainRock')
 b.add_cylinder(x,y,z-.42,z,r+.45,r+.45,24,mat=TRIM)
 b.place(col)
def tower(col,key,x,y,tip,r,deck,pitch):
 b=Block('L1_'+key);cap=tip-pitch
 b.add_cylinder(x,y,deck-.22,cap,r,r*.96,32,mat=WALL)
 for h,f in [(deck+.51,1.05),(cap-4.2,1.015),(cap-1.3,1.06),(cap-.39,1.108)]:
  b.add_cylinder(x,y,h,h+.32,r*f,r*f,32,mat=TRIM)
 b.add_cylinder(x,y,cap-.09,cap+.64,1.12*r,r,32,mat=SLATE)
 b.add_cylinder(x,y,cap+.57,tip,r*1.01,0.,32,mat=SLATE)
 if key=='S04':
  for j in range(4):
   a=np.pi*(j+.5)/2;cx=x+.66*r*np.cos(a);cy=y+.66*r*np.sin(a)
   b.add_cylinder(cx,cy,cap-4.,cap+.85,1.5,1.5,12,mat=WALL)
   b.add_cylinder(cx,cy,cap+.8,cap+7,1.65,0.,12,mat=SLATE)
 b.place(col)
def western(s,col,rec):
 for n,(x,y,tip,r,deck,pitch) in WEST.items():
  terrace(s,col,n,x,y,deck,r+.84)
  tower(col,n,x,y,tip,r,deck,pitch)
 rec['stations']=WEST
def gate_trial(s,col,grey,rec):
 for o in list(s.objects):
  n=o.name
  if n.startswith('STR_HillsideDrumBastion'):
   v=world(o);change(o,move_drums(v))
  elif n=='STUDY_Ascent_WatchAndGate':
   v=world(o)
   assert np.allclose(v[12656],[33.739,-68.976,32.954],atol=.01)
   v[:12656]=move_drums(v[:12656])
   mask=(np.arange(len(v))>=12656)&(v[:,0]>26)
   v[mask,2]=gate(v[mask,2]);change(o,v)
  elif 'STR_HillsideGatehouse_Roof' in n or n=='STR_HillsideGatehouse':
   v=world(o)
   if n=='STR_HillsideGatehouse':
    # Last five sections are the independent gate-to-drum curtain. Retain the west spring.
    wall=v[-25:].copy();assert np.allclose(wall[1,:2],[39.8,-73.5],atol=.001)
    old=np.array([4.2,8.5]);new=np.array([10.2,-6.5])
    def basis(a):return np.array([a,[-a[1],a[0]]])/np.linalg.norm(a)
    u=(wall[:,:2]-[39.8,-73.5])@basis(old).T
    u[:,0]*=np.linalg.norm(new)/np.linalg.norm(old)
    wall[:,:2]=u@basis(new)+[39.8,-73.5]
    wall[:,2]-=np.repeat(np.linspace(2,5,5),5)
    v[:-25,2]=gate(v[:-25,2]);v[-25:]=wall
   else:v[:,2]=gate(v[:,2])
   change(o,v)
 xy=move_drums(np.array([[42.6,-62,57.5],[50.5,-59,60.]]))
 for j,(x,y,z) in enumerate(xy):terrace(s,col,'G'+str(j),x,y,24.1-j*3.,5.7 if j==0 else 4.2)
 tower(col,'N17',54.5,-81.4,53.5,1.1,38.,6.2)
 rec['drum crowns']=xy.tolist()
def summit(s,rec):
 for o in list(s.objects):
  n=o.name
  if o.type!='MESH' or o.hide_render:continue
  group=None
  for g,terms in [('hall',['STR_GreatHall','STUDY_Hall_']),('keep',['MachicolatedKeep']),
   ('round',['STR_RoundGrandTower','STUDY_Skyline_RoundTower']),('tall',['STR_TallGrandTower','STUDY_Skyline_ButtressedTower']),
   ('clock',['STR_ClockBellTower','Rear_Belfry','Rear_Bell','STUDY_Skyline_ClockAndLanterns']),
   ('east',['STR_EastConicalTower']),('spire',['STR_EastSpireTower'])]:
   if any(t in n for t in terms):group=g;break
  if group is None and n!='STUDY_Skyline_EastLanterns':continue
  v=world(o)
  if group is None:
   for x,g in [(72.63,'east'),(98.82,'spire')]:
    m=(np.abs(v[:,0]-x)<5)&(v[:,1]<-15)
    v[m,2]=heights(v[m,2],g)
  else:v[:,2]=heights(v[:,2],group)
  if np.max(np.abs(v-world(o)))>.0001:change(o,v)
def modify(k,s,col,isgrey,rec):
 if k=='W':western(s,col,rec)
 elif k=='G':gate_trial(s,col,isgrey,rec)
 elif k=='S':summit(s,rec)
 else:raise ValueError(k)
