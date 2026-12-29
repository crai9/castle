"""Inlaid bank grid. The outer dry seams follow the parent triangles exactly."""
from sample import *
from functools import lru_cache
q=dict(np.load(M/'P-grid.npz'));a=dict(np.load(M/'P-axis.npz'))
def oldz(x,y):return at(q['xs'],q['ys'],q['z'],x,y,q['diag'])
def form(k,x,y,z):
 # The jointed west ridges run SE to their noses. Shorter east ribs fall to the SW.
 # Heights in metres above P. Widths measure across strike, with a steeper lee face.
 if k in ('V','W'):k="U"
 power={'S':.56,'T':1.12,'U':.87}[k]
 w,e=[np.interp(y,a['y'],a[t]) for t in ['west','east']]
 west=x<(w+e)*.5;d=np.where(west,w-x,x-e)
 u=np.where(west,-x,x)
 def bell(t):return np.exp(-np.minimum(t*t,45))
 def cuts(items):
  r=0.
  for yy,scale,amplitude in items:r+=amplitude*bell((y-yy)/scale)
  return r
 # A scallop in the first spur, a re-entrant behind the blunt second toe,
 # then a divided ridge with a quiet northern lee. No reach is stretched.
 shift=np.where(west,cuts([(99,11,-4),(123,7,3),(139,5,-4),(154,11,2.5),(171,4,-1),(183,10,-6),(204,15,2),(226,9,-3.7),(238,6,2.6),(248,5,-1.3),(264,8,2.5),(279,7,-5.6),(314,15,2),(329,6,-3),(344,9,1.5),(358,6,-1.8),(382,8,-2),(399,10,3),(454,20,-5),(493,12,3),(515,7,-3),(550,8,2.4)]),
 cuts([(101,11,2),(134,7,-3),(164,17,4.7),(198,6,-4),(213,9,3.7),(246,8,-2.5),(280,6,-3),(294,8,3.7),(324,12,-4),(381,10,3),(406,6,-1.1),(453,8,-4),(500,12,2)]))
 # At profile breaks, quieter shoreline recesses alternate with fractured scarps.
 ridge=np.zeros_like(z);glen=ridge.copy()
 for sign,tx,ty,skew,width,length,amp in [
 (1,-266,155,.43,14,68,10),(1,-272,125,.35,7,37,3.8),(1,-268,183,.26,11,53,-3.2),
 (1,-247,239,.24,9,46,5.4),(1,-247,250,.37,4,44,2.8),(1,-255,276,.15,12,52,-3),
 (1,-237,314,.62,15,102,6),(1,-221,365,.31,20,94,8),(1,-225,342,.4,8,78,-3.5),
 (1,-222,390,.15,9,55,2.1),(1,-207,530,.15,13,94,5.1),(1,-230,488,.23,24,77,-3.2),
 (0,-179,116,.5,18,46,6.8),(0,-183,171,.74,13,56,7.4),(0,-185,194,.54,7,57,-3.1),
 (0,-190,220,.27,10,45,4),(0,-195,268,.28,15,67,5.4),(0,-180,295,.42,12,63,-3.8),
 (0,-167,377,.28,19,47,3.7),(0,-192,428,.11,10,40,1.75),(0,-155,465,.45,20,46,-2.1)]:
  s=(tx-x if sign else x-tx)
  t=y-ty-skew*s-2.4*sin(.065*s+.04*ty)
  limb=amp*bell(t/(width*np.where(t<0,.62,1.21)))*bell((s-.34*length)/(.68*length))
  ridge+=limb*(west==sign)
  if amp<0:glen+=abs(limb)*(west==sign)
 # Smooth the long facets of the imported surface before adding local relief.
 soft=(4*z+oldz(x+3,y+1)+oldz(x-3,y-1)+oldz(x+1,y-4)+oldz(x-1,y+4))/8
 strike=y-.39*u
 joint=wave(u*.33,strike*.19,7)+.43*wave(u*.74,strike*.58,11)
 broken=ramp(.2,4.,ridge)
 t=d+power*(shift+joint*(.44+1.3*broken))
 bed=Z+np.interp(t,[-23,-11,-3,0,2,6,13,30,55],[-6,-3,-1,0,.65,1.41,2.88,5.7,8.2])
 ledge=ramp(1,4.5,t+1.9*joint)*.64+ramp(6,14,t+2*joint)*.36
 rise=power*(ridge*ledge+(broken*1.36+.19)*joint*ramp(0,7,t))
 bank=bed+(soft-bed)*ramp(10,31,d)+rise
 bank=np.where(t>0,np.maximum(bank,Z+.10*np.minimum(t,10)),bank)
 blend=ramp(49,105,y)*ramp(606,541,y)*ramp(-380,-341,x)*ramp(-86,-124,x)*ramp(-18,-8,d)*ramp(100,55,d)
 # Keep submerged ridges away from the centre in the narrowest reach.
 blend*=ramp(0,9,abs(x-(e+w)*.5))
 if k=='U':
  # The far inside return is particularly sensitive to screening. Keep a
  # softer neck and a low saddle between the two western ribs.
  blend*=1-.86*ramp(291,370,y)
  blend*=1-.46*bell((y-236)/30)
 result=z+blend*(bank-z)*ramp(26,14,z)
 # A low spur, projecting west from the foot of the castle. Breaks along
 # the same joints continue underwater. No change to the main cliff slab.
 sx,sy={'S':(-166,-32),'T':(-179,-42),'U':(-179,-41)}[k]
 v=y-sy-.23*(x-sx)
 lip=x-sx-abs(v)*np.where(v<0,1.04,.58)+1.1*joint
 if k=='U':
  lip+=1.5*bell((v+4)/3)-2.6*bell((v-5)/4)+.98*sin(.53*v+.29*x)
  lip-=.29*(x-sx)*ramp(0,11,x-sx)
 tongue=Z+np.interp(lip,[-70,-15,-6,0,3,7,17,25],[-20,-6,-2,0,.53,.94,1.7,1.85])
 tongue+=power*(.21*joint+.47*bell((v+3)/4))*ramp(-2,4,lip)
 # Leave the back cut open, keeping the facade site clear of high ground.
 m=ramp(-201,-181,x)*ramp(-137,-149,x)*ramp(-79,-58,y)*ramp(14,-12,y)
 result+=m*np.maximum(0,tongue-result)
 # Flank above the low shelf. A narrow diagonal cleft separates two crags.
 toe=ramp(-58,-24,y)*ramp(104,74,y)*ramp(-136,-150,x)*ramp(-187,-170,x)
 s=y-.45*(x+155)
 crag=4.5*bell((s+18)/9)+6.8*bell((s-12)/13)-1.6*bell((s-27)/7)+3*bell((s-46)/9)
 result+=power*toe*ramp(-1.,3.,result)*(crag+1.12*joint)
 return result
def axes_patch():
 def axis(v,start,end):
  i,j=np.searchsorted(v,[start,end])
  # Subdivide each original interval, preserving all old vertex stations.
  c=np.ceil(np.diff(v[i:j+1])/1.65).astype(int)
  return np.r_[np.concatenate([np.linspace(a,b,n,endpoint=False) for a,b,n in zip(v[i:j],v[i+1:j+1],c)]),v[j]].astype('f'),np.r_[0,c.cumsum()],i,j
 return axis(q['xs'],-400,-77),axis(q['ys'],-108,625)
def panel(k):
 (xs,*_),(ys,*_)=axes_patch()
 x,y=np.meshgrid(xs.astype(float),ys.astype(float));z=oldz(x,y)
 zz=form(k,x,y,z).astype('f')
 assert np.allclose(zz[[0,-1]],z[[0,-1]]) and np.allclose(zz[:,[0,-1]],z[:,[0,-1]])
 return grid(xs,ys,zz).astype('f')
@lru_cache(None)
def patch(k):return dict(np.load(M/f'{k}-grid.npz'))
def patch_at(k,x,y,z):
 b=patch(k);p,r=b['xs'],b['ys']
 mask=(x>=p[0])&(x<=p[-1])&(y>=r[0])&(y<=r[-1])
 z[mask]=at(p,r,b['z'],x[mask],y[mask],b['diag'])
 return z
def build_patch(k):
 # Retain every outside quad except the single collar of triangles adjoining split edges.
 a=panel(k);(xs,ii,l,r),(ys,jj,b,t)=axes_patch()
 h,w=q['z'].shape
 o=np.arange(w*h).reshape(h,w);n=np.full(a.shape[:2],-1,int)
 n[np.ix_(jj,ii)]=o[b:t+1,l:r+1]
 n[n<0]=w*h+np.arange((n<0).sum())
 nodes=a.reshape(-1,3)[np.argsort(n.ravel())]
 cells=np.arange((w-1)*(h-1)).reshape(h-1,w-1)
 seam=[];parent=[];drop=list(cells[b:t,l:r].ravel())
 for i,j,seq in ([(i,b-1,n[0,aa:bb+1]) for i,aa,bb in zip(range(l,r),ii,ii[1:])]+[(i,t,n[-1,aa:bb+1]) for i,aa,bb in zip(range(l,r),ii,ii[1:])]+[(l-1,j,n[aa:bb+1,0]) for j,aa,bb in zip(range(b,t),jj,jj[1:])]+[(r,j,n[aa:bb+1,-1]) for j,aa,bb in zip(range(b,t),jj,jj[1:])]):
  A,B,C,D=o[j,i],o[j,i+1],o[j+1,i+1],o[j+1,i]
  par=cells[j,i];drop.append(par)
  for tri in ([(A,B,C),(A,C,D)] if q['diag'][j,i] else [(A,B,D),(B,C,D)]):
   if seq[0] in tri and seq[-1] in tri:
    if tri[(tri.index(seq[0])+1)%3]!=seq[-1]:seq=seq[::-1]
    apex=next(u for u in tri if u not in (seq[0],seq[-1]))
    seam.extend(zip(seq[:-1],seq[1:],np.full(len(seq)-1,apex)));parent.extend([par]*(len(seq)-1))
   else:seam.append(tri);parent.append(par)
 pp=cells[b:t,l:r].repeat(np.diff(ii),axis=1).repeat(np.diff(jj),axis=0)
 return a,n,drop,np.asarray(seam),np.r_[parent,pp.ravel()]
