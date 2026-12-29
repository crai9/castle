"""Rooted, branching Virginia creeper and evergreen ivy against the curved oriel reveal,
the adjacent blind arcading, and the piers. Leaf blades are individual folded surfaces."""
from mason3 import *
import spire10 as s
from math import pi
# leaf, early and late-season linear colours
palette={'stem':(.092,.048,.021),'tendril':(.138,.078,.043),'currant':(.166,.024,.009),
 'ember':(.342,.065,.018),'oldGold':(.39,.143,.036),'brick':(.253,.036,.007),
 'russet':(.134,.041,.011),'chestnut':(.216,.075,.024),'twig':(.178,.108,.055),
 'vine':(.035,.093,.036),'cress':(.062,.145,.036),'moss':(.11,.177,.053),
 'deep':(.013,.045,.028),'bud':(.42,.414,.221)}
# Arc length relative to central window. Facade coordinates relative to the landing.
def roundface(p):
 q,z=p.T
 a=s.phi+q/s.r
 # Stem and sucker contact is just proud of the jamb or the belt.
 r=np.interp(z,[53.,67.,83.,88.10,88.64,88.89,89.17,89.58,91.48,91.71,91.92,92.3,96.0,96.22,96.39,96.87,99.35,99.84,100.28,106.],[4.51,4.412,4.413,4.42,4.73,4.98,4.968,4.828,4.828,4.93,4.929,4.833,4.833,4.934,4.937,4.828,4.82,5.097,5.151,2.85])
 xy=np.c_[np.cos(a),np.sin(a)]
 return np.c_[s.O+r[:,None]*xy,z],np.c_[xy,np.zeros(len(z))],np.c_[-xy[:,1],xy[:,0],np.zeros(len(z))]
def straightface(p):
 q,z=p.T
 r=np.interp(z,[55.,73.,75.5,79.,79.95,80.3,84.52,84.7,84.96,85.29,89.45,89.65,89.96,90.38,94.15,94.51,95.7,96.7,97.1,98.,98.87],[1.987,2.082,2.182,2.074,2.215,2.09,2.088,2.219,2.202,2.086,2.091,2.209,2.204,2.087,2.086,2.236,2.236,2.243,2.135,2.226,2.196])
 xy=s.O+q[:,None]*s.along+r[:,None]*s.out
 return np.c_[xy,z],np.tile(xyz(s.out),(len(z),1)),np.tile(xyz(s.along),(len(z),1))
def spiral(p):
 q,z=p.T;a=1.89+q/3.19
 r=np.interp(z,[56.,75.,101.,106.,106.6,107.5],[3.32,3.19,3.25,3.296,3.67,3.73])
 xy=np.c_[np.cos(a),np.sin(a)]
 return np.c_[np.array([41.55,43.99])+r[:,None]*xy,z],np.c_[xy,np.zeros(len(z))],np.c_[-xy[:,1],xy[:,0],np.zeros(len(z))]
def batches(b,key,verts,face,materials):
 if not len(verts):return
 for m in sorted(set(materials)):
  v=verts[np.array(materials)==m]
  f=(np.arange(len(v),dtype=np.int32)[:,None,None]*v.shape[1]+face[None]).reshape(-1,3)
  b.add(key,m,v.reshape(-1,3),f,True)
def normalized(x):
 return x/np.maximum(1.e-8,np.linalg.norm(x,axis=1,keepdims=True))
def stems(b,p,q,r,s,mat,n=5):
 keep=np.linalg.norm(p-q,axis=1)>.0008
 p,q,r,s,mat=[np.asarray(e)[keep]for e in (p,q,r,s,mat)]
 d=normalized(q-p)
 u=normalized(np.cross(d,np.where((np.abs(d[:,2])<.9)[:,None],[0.,0.,1.],[1.,0.,0.])))
 v=normalized(np.cross(d,u))
 a=ringpoints(n,1.)
 h=u[:,None,:]*a[None,:,0,None]+v[:,None,:]*a[None,:,1,None]
 vertices=np.concatenate([p[:,None]+h*r[:,None,None],q[:,None]+h*s[:,None,None]],axis=1)
 batches(b,'Stems',vertices,skinfaces(n,2),mat)
def blades(b,rng,p,axis,tint,radii,bud=False):
 n=len(p)
 rad=radii
 base=np.c_[np.zeros(n),np.zeros(n),-np.ones(n)]
 rough=rng.normal(size=(n,3))
 tangent=normalized(np.cross(base,axis))
 a=rng.normal(0,1.29,n)
 l=normalized(base*np.cos(a[:,None])+tangent*np.sin(a[:,None])+axis*rng.uniform(.025,.95,n)[:,None])
 m=normalized(np.cross(l,axis)+.175*rough)
 k=normalized(np.cross(m,l))
 coeff=rad[:,None];m=m*coeff*rng.uniform(.70,1.09,n)[:,None];l=l*coeff
 k*=coeff*rng.uniform(.77,1.25,n)[:,None]
 xy=np.array([[0.,.04],[.22,-.032],[.44,.097],[.342,.30],[.599,.477],[.258,.541],[.035,1.08],[-.246,.552],[-.576,.41],[-.322,.296],[-.457,.071],[-.203,-.051]])
 z=np.array([.0,-.042,.062,.005,-.075,-.012,-.117,.057,.052,.017,-.078,-.013])
 sides=len(xy)
 # The small offset at the midrib gives actual thickness at close range.
 vertices=p[:,None,:]+m[:,None,:]*xy[None,:,0,None]+l[:,None,:]*xy[None,:,1,None]+k[:,None,:]*z[None,:,None]
 c=p+.402*l+.151*k
 v=np.concatenate([vertices,c[:,None],(c-.026*k)[:,None]],axis=1)
 j=np.arange(sides);f=np.vstack([np.c_[j,(j+1)%sides,np.full(sides,sides)],np.c_[(j+1)%sides,j,np.full(sides,sides+1)]])
 batches(b,'Buds' if bud else 'Blades',v,f,tint)
def vine(b,mapper,lines,seed,kind='red',density=1.0):
 rng=np.random.default_rng(seed)
 stems0=[];leaf=[];sucker=[]
 for key,weight,radius,band in lines:
  path=np.array(key,dtype=float)
  lengths=np.linalg.norm(np.diff(path,axis=0),axis=1);length=lengths.sum()
  t=np.r_[0.,np.cumsum(lengths)]
  stations=np.linspace(0.,length,max(4,round(length/.072)))
  q,z=np.array([np.interp(stations,t,y)for y in path.T])
  w=rng.uniform(-pi,pi)
  q+=np.sin(3.67*stations+w)*.058+np.sin(9.2*stations-w)*.021
  z+=np.sin(4.8*stations)*.032
  h=np.c_[q,z]
  xyz0,normal,tan=mapper(h);c0=xyz0+normal*.037
  if path[0,1]<76.:c0[0]-=normal[0]*.229
  rr=radius*(1.-.902*stations/length)
  for p1,p2,r1,r2 in zip(c0,c0[1:],rr,rr[1:]):stems0.append([p1,p2,r1,r2,'stem'])
  for i in range(0,len(c0),8):
   if h[i,1]<79.91:continue
   sucker.append([c0[i],xyz0[i]-normal[i]*.20,.009,.005,'stem'])
  for i,v in enumerate(h):
   if v[1]<band or rng.random()>.60*density:continue
   sign=(-1)**i
   reach=rng.uniform(.145,.705)*weight
   direction=unit(np.r_[sign*rng.uniform(.44,1),rng.normal(.06,.81)])
   steps=max(3,int(reach/.064));u=np.linspace(0,1,steps+1)
   lateral=v+reach*u[:,None]*direction+np.c_[.047*np.sin(u*pi*2.),-.13*u**2]
   a0,n0,ta=mapper(lateral)
   sprout=a0+n0*(.039+u[:,None]*rng.uniform(.079,.222))
   sprout[0]=c0[i]
   thick=rng.uniform(.008,.015)
   for k in range(1,len(sprout)):
    v0,v1=sprout[k-1:k+1]
    stems0.append([v0,v1,thick*(1-u[k-1]*.86),thick*(1-u[k]*.86),'tendril'])
    leaf.append([v1,n0[k],rng.uniform(.086,.19)*min(1.09,weight**.34)])
    if rng.random()<.85*density:leaf.append([.41*v0+.59*v1,n0[k],rng.uniform(.098,.194)*min(1.10,weight**.35)])
 if not leaf:return
 p,n=map(np.vstack,zip(*[(x,y)for x,y,_ in leaf]));rad=np.array([r for _,_,r in leaf])
 tints=rng.choice(['currant','ember','oldGold','brick','russet','chestnut','twig']if kind=='red'else['vine','cress','moss','deep','bud'],len(leaf),p=[.19,.16,.045,.265,.125,.162,.053]if kind=='red'else[.27,.24,.18,.286,.024])
 blades(b,rng,p,n,tints,rad)
 if kind=='green':
  use=rng.random(len(p))<.128
  for j in range(4):
   pp=p[use]+rng.normal(0,.022,(int(use.sum()),3))
   blades(b,rng,pp,n[use],['bud']*len(pp),rad[use]*.32,True)
 stems(b,*[np.array(l)for l in zip(*(stems0+sucker))])
def climb(b):
 if b.grey:return
 b.tag='STUDY_Foliage_IvyOriel'
 evergreen=[
  ([[-7.41,62.],[-7.43,83.14],[-6.975,86.54],[-6.73,88.62],[-6.34,89.52],[-6.53,90.88],[-6.454,91.72],[-5.992,92.52],[-5.415,94.17],[-5.662,95.07]],1.04,.079,85.7),
  ([[-7.433,78.],[-7.234,87.0],[-6.44,89.87],[-5.8,91.244],[-5.526,92.346],[-4.968,92.722],[-4.36,93.084],[-3.61,93.09]],.87,.049,85.6),
  ([[-7.045,84.53],[-6.51,89.89],[-5.29,90.594],[-5.698,92.56],[-5.81,93.91]],.86,.037,87.21),
  ([[-6.975,86.54],[-7.558,89.05],[-6.606,90.9],[-6.65,91.578],[-6.04,92.7],[-6.1,96.172]],.82,.033,87.53)]
 vine(b,roundface,evergreen,7645,'green',1.)
 maple=[
  ([[5.96,64.],[6.096,78.],[6.241,87.9],[6.43,91.],[5.811,93.18],[5.9,94.378],[5.19,95.034],[4.927,96.652],[4.383,97.55],[2.43,98.18],[.22,98.47],[-1.58,98.567],[-3.377,99.087]],1.21,.079,93.0),
  ([[5.94,88.3],[5.51,92.423],[5.01,94.204],[4.968,95.48],[4.132,97.33],[2.98,98.576],[1.43,98.944],[-.16,99.122]],1.386,.057,93.27),
  ([[4.33,97.59],[2.37,97.68],[1.79,97.21],[1.84,96.229],[2.396,95.452],[2.628,94.113],[2.25,93.347]],.983,.045,93.3),
  ([[4.351,97.516],[2.66,97.706],[1.45,97.59],[1.137,97.78],[.18,98.2],[-1.25,98.109],[-2.25,98.14]],.792,.038,96.15),
  ([[1.75,97.103],[2.16,95.489],[2.324,94.446],[1.501,93.50],[1.807,92.59]],.65,.029,91.65)]
 vine(b,roundface,maple,4093,'red',1.19)
 gar=[
  ([[6.51,68.],[6.58,81.],[6.69,85.86],[7.21,87.46],[7.13,89.668],[6.87,90.712],[7.251,92.541],[6.88,93.621],[5.443,94.558],[5.957,95.97],[5.612,97.69],[6.0,98.128]],1.44,.081,84.),
  ([[6.66,85.82],[7.332,86.752],[7.13,88.297],[7.754,89.423],[8.411,89.850],[10.062,90.423],[10.396,91.443],[10.276,92.103],[11.421,92.711]],1.049,.049,85.55),
  ([[7.413,89.74],[6.215,90.179],[5.122,90.451],[4.972,92.162],[4.701,93.114],[4.595,94.966],[5.31,96.163],[6.302,96.589],[7.688,97.064],[8.788,97.642],[10.89,97.713]],1.21,.044,87.5),
  ([[7.43,92.31],[6.332,94.348],[5.177,94.712],[4.83,95.674],[5.81,97.194],[8.16,97.331]],1.243,.041,91.2),
  ([[7.101,89.43],[6.62,90.44],[6.08,90.984],[5.498,90.778],[4.944,89.04],[4.279,87.8]],.964,.038,87.),
  ([[5.1,95.4],[4.52,95.989],[4.0,96.22]],.946,.021,92.),
  ([[7.193,88.61],[8.425,89.781],[9.876,89.902],[10.081,88.85],[9.654,87.28]],.92,.026,85.4)]
 vine(b,straightface,gar,40429,'red',1.14)
 b.tag='STUDY_Foliage_IvySpiral'
 vine(b,spiral,[([[1.1,63],[.711,80.],[.346,90.2],[.997,94.1],[.58,97.33],[.894,101.3]],1.496,.121,79.),([[1.18,82.3],[.44,89.851],[-.997,92.46],[-.616,93.38],[-1.567,94.52],[-1.119,99.886]],1.52,.071,86.)],171,'green',.845)
if __name__=='__main__':
 b=Store(False);climb(b)
 for name,g in b.arrays():print(name,len(g['v']),len(g['f']),g['min_area'])
