"""A continuous closed roof shell and built-in five dormers. Clip on the
original dodecagonal slate planes, retain common ridges and the finial."""
from fit18 import *
from mason3 import Store,portal,xyz
import shapely
from shapely.geometry import Polygon,LineString
from collections import Counter
from math import pi,cos,sin
holerad=.735
shoe=118.482
slope=.912
def proposal18():
 # Round to builders' dimensions, taking the median position over the alternative cameras.
 return 5,18.8,4.79,121.335
def polygon18(q,fn):
 # Sutherland-Hodgman halfspace clip for a convex roof-plane fragment
 if len(q)==0:return q
 h=fn(q)
 out=[]
 for i,t in enumerate(q):
  if h[i-1]*h[i]<0:out.append((h[i-1]*t-h[i]*q[i-1])/(h[i-1]-h[i]))
  if h[i]>=0:out.append(t)
 return np.array(out)
def panes18(pattern):
 n,angle,rho,peak=pattern
 normals=np.deg2rad(angle+np.arange(n)*360/n)
 rr=np.array([r18,.09])
 for k in range(12):
  ang=(k+.25)*pi/6
  u,t=plane(ang)
  def frame(pp):
   y,z=pp.T
   dist=r18+(.09-r18)*(z-bottom)/(top-bottom)
   return u[None,:]*(dist[:,None]*cos(pi/12))+t[None,:]*y[:,None]
  def pos(pp):return np.c_[center18+frame(pp),pp[:,1]]
  boundary=np.array([(-r18*sin(pi/12),bottom),(r18*sin(pi/12),bottom),(.09*sin(pi/12),top),(-.09*sin(pi/12),top)])
  domain=Polygon(boundary)
  for j,a in enumerate(normals):
   e,w=plane(a)
   cut=polygon18(np.array([[-4.,110.],[4.,110.],[4.,132.],[-4.,132.]]),lambda q:frame(q)@e-2.651)
   cut=polygon18(cut,lambda q:q[:,1]-shoe)
   for sign in (-1.,1.):
    cut=polygon18(cut,lambda q:holerad-sign*(frame(q)@w))
    cut=polygon18(cut,lambda q:peak-.126-q[:,1]-slope*sign*(frame(q)@w))
   if len(cut)>2:
    # Cut on a larger blank to avoid a sliver at the meeting edge.
    domain=domain.difference(Polygon(cut))
  yield k,domain,pos,u,t
def envelope18(b,pattern):
 points=[];index={};outer=[];edges=Counter();rims=[]
 def number(v):
  k=tuple(np.round(v,5))
  if k not in index:index[k]=len(points);points.append(v)
  return index[k]
 for k,domain,pos,u,t in panes18(pattern):
  for triangle in shapely.get_parts(shapely.constrained_delaunay_triangles(domain)):
   if triangle.area<1.e-9:continue
   local=np.array(triangle.exterior.coords)[:3]
   pts=pos(local)
   a,c,d=pts
   assert np.linalg.norm(np.cross(c-a,d-a))>1.e-8
   if np.cross(c-a,d-a)[:2]@u<0:pts=pts[::-1]
   tris=[number(q)for q in pts]
   assert len(set(tris))==3
   outer.append(tris)
   for x,y in zip(tris,tris[1:]+tris[:1]):edges[x,y]+=1
  # Original vertical seams break at the dormer flashings. Shallow slate lips throw water
  # over the joints. Both are detailing and are absent from the structural export.
  if b.grey:continue
  start=np.array([r18*sin(pi/12),bottom]);stop=np.array([.09*sin(pi/12),top])
  for line in shapely.get_parts(domain.intersection(LineString([start-[.00001,0],stop-[.00001,0]]))):
   if line.length<.075:continue
   a,c=pos(np.array(line.coords)[[0,-1]])
   b.rod('Ridges','lead',a,c,.048,.035,7)
  for z in np.arange(bottom+.331,top-.664,.326):
   for line in shapely.get_parts(domain.intersection(LineString([(-3.,z),(3.,z)]))):
    if line.length<.085:continue
    a,c=pos(np.array(line.coords)[[0,-1]])
    b.rod('SlateCourses','slate',a,c,.024,None,5)
 assert all(y==1 for y in edges.values())
 m=len(points);vertices=np.array(points)
 inner=vertices.copy();inner[:,:2]=center18+(inner[:,:2]-center18)*.978
 faces=[*outer,*[[a+m,c+m,d+m]for a,d,c in outer]]
 for a,c in edges:
  if (c,a)not in edges:
   rims.append((a,c));faces.extend([[a,c+m,c],[a,a+m,c+m]])
 vv=np.vstack([vertices,inner])
 counts=Counter((a,c)for f in faces for a,c in zip(f,f[1:]+f[:1]))
 assert all(i==1 and counts[c,a]==1 for (a,c),i in counts.items())
 euler=len(vv)-len(counts)//2+len(faces)
 assert euler==-2*pattern[0],(euler,pattern,len(vv),len(faces))
 b.add('Roof','slate',vv,faces)
 return dict(euler=euler,count=len(faces),rim=len(rims))
def louvre18(b,pattern):
 n,rot,r,peak=pattern
 # Align the timber sill with the slot. The seat returns from the projecting slate to the mullion.
 z=peak-1.03
 for i in range(n):
  ang=np.deg2rad(rot+i*360/n);u,t=plane(ang);p=center18
  face=r-.139
  def pt(v,x,h):return xyz(p+u*v+t*x,h)
  portal(b,'Dormer',p,ang,face-.578,face,.848,.848,shoe-.168,z+.04,shoe+.329,z-.796,.721,.966,'trim',.69,'recess',1,ns=10,relief=.113,trim='metal',splay=.042)
  b.frieze('Gable','trim',[(-.876,z-.053),(.876,z-.053),(0.,peak-.112)],p,ang,face-.732,face+.044)
  for sign in (-1.,1.):
   # Side walls return into the cone, not through the clear window.
   b.layers('Cheeks','dark',[[pt(d,sign*y,h)for d,h in [(face-1.155,shoe-.076),(face+.489,shoe-.076),(face-.006,z+.035),(face-1.155,z+.035)]]for y in [.721,.893]])
   maxrun=1.122;fall=maxrun*slope
   b.frieze('DormerRoof','slate',[(0,peak-.142),(sign*maxrun,peak-.142-fall),(sign*maxrun,peak-fall),(0,peak)],p,ang,3.588,r)
   b.rod('Flashings','lead',pt(r,.0,peak-.113),pt(r,sign*maxrun,peak-.134-fall),.049,n=7)
   b.rod('Flashings','lead',pt(r,sign*maxrun,peak-.142-fall),pt(3.934,sign*maxrun,peak-.142-fall),.056,n=7)
   # Cheek roof is intentionally pitched; a broad drip conceals exposed masonry.
   for j in range(4):
    f=(j+.5)*.24
    b.rod('SlateRibs','slate',pt(r-.01,sign*f,peak-slope*f),pt(3.667,sign*f,peak-slope*f),.028,n=5)
  b.rod('Flashings','lead',pt(r,0,peak),pt(3.598,0,peak),.058,n=7)
  b.layers('Saddle','lead',[[pt(s,x,h)for s,h in [(face-.189,shoe-.182),(5.282,shoe-.262),(5.282,shoe-.099),(face-.189,shoe+.224)]]for x in (-.946,.946)])
  b.block('Sills','trim',p+u*(face-.055),shoe+.129,shoe+.297,.526,1.423,ang,True)
  b.block('Mullions','iron',p+u*(face-.169),shoe+.312,z-.236,.072,.047,ang,True)
  for h in [shoe+.584,shoe+1.051]:
   b.block('Bars','iron',p+u*(face-.154),h,h+.029,.052,1.018,ang,True)
def patch18(b,pattern=None):
 if pattern is None:pattern=proposal18()
 b.select('S04')
 for key in ['Gable','DormerRoof','Ridges','Dormer','Roof']:
  b.data.pop('R3_S04_'+key,None)
 for key in ['Finial','Lights','Hoods','Keys','Sills']:
  name='R3_S04_'+key
  if name not in b.data:continue
  rows=[it for it in b.data[name]if it[0][:,2].max()>127. or it[0][:,2].max()<116.]
  if rows:b.data[name]=rows
  else:b.data.pop(name,None)
 env=envelope18(b,pattern)
 louvre18(b,pattern)
 return env
if __name__=='__main__':
 for grey in [True,False]:
  b=Store(grey)
  print('roof',patch18(b),len(b.data))
  g=b.model()
  if grey:continue
  for k,box in [('N',[1485,4,1980,486]),('C',[1482,1,2048,477]),('L',[3268,630,3869,1115]),('H',[3312,219,3803,626])]:
   n=orig13[k];diag(g,'eaves18',n,pairs15()['core'][n],717,box)
