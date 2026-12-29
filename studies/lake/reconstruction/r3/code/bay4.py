"""Southern conservatories and the autumn inlet. Two connected raised winter pavilions face SW."""
from steeple4 import *
from geom3 import *
ANGLE=radians(-52.55)
U,T=plane(ANGLE)
GL=np.array([-78.90,-102.64])
def site(x,y):return GL+x*U+y*T
def bay(v,k,glass=True):
 w=v.copy();x,y,z=w.T
 if k=='L2_Water':
  target=np.interp(y,[-482,-420,-383,-339,-280,-251,-241,-217,-198,-188,-175,-164],[-228.,-79.,-52.,-12.,106.,143.,153.,151.,128.,76.,-17.,-79.])
  edge=(x>-238)&(y<-160)&(y>-488)
  x[edge]=np.maximum(x[edge],target[edge])
  return w
 # Cove shore beyond the school meadow. Keep the lawn and its grass walls above water.
 if k=='TER_DistantValley':
  m=(y<-171.)&(y>-439.)&(x>-195.)&(x<150.)&(z>-33.)
  if m.any():
   q,r,s=v[m].T
   seas=np.interp(q,[-205,-184,-152,-141,-113,-87,-71,-28,21,43,66,89,110,145],[-120,-139,-162,-177,-191,-182,-187,-194,-196,-191,-193,-205,-225,-259])
   seas+=.78*irregular(q,r)
   shore=np.interp(r,[-477,-420,-392,-371,-349,-316,-291,-275,-250,-221,-204,-166],[-181,-134,-117,-94,-71,-39,18,71,104,116,126,151])
   shore+=1.67*irregular(q,r)
   depth=np.minimum(seas-r,shore-q)
   level=np.maximum(-8.7,.81-.295*depth+.27*irregular(q,r))
   blend=ease(-173.,-186.,r)*ease(-438.,-396.,r)*ease(-181.,-156.,q)*ease(144.,121.,q)*ease(-31.,-22.,s)
   sub=s+ease(-20.,9.,depth)*(np.minimum(level,s)-s)
   # A low rising reed shelf, closing the cove well before the bottom of the lawn.
   lip=np.clip(.65-.16*depth,0.,3.1)+.17*irregular(q,r)
   sub+=ease(8.,-1.3,depth)*ease(-34.,-12.,depth)*np.maximum(0.,lip-sub)
   w[m,2]=s+(sub-s)*blend
 # The closed campus patch overlaps the valley on land; lower its lake edge into the water.
 if k=='TER_MainCliffCampus':
  a=(y<-172.8)&(x>-142)&(x<131.)&(z>-9.5)
  q,r,s=v[a].T
  level=(r+191.)*.33+.39*irregular(q,r)
  w[a,2]=s+ease(-172.9,-191.,r)*ease(-139.,-102.,q)*ease(130.,104.,q)*(np.minimum(level,s)-s)
 if glass:
  m=(x>-137)&(x<-46)&(y>-155)&(y<-57)&(z>-7.5)
  q,r,s=w[m].T
  xy=w[m,:2]-GL;u=xy@U;t=xy@T
  # Earth bank backs two shallow terraces. Keep rock low around real screened openings.
  dist=np.minimum((np.hypot(np.maximum(abs(u)-11.68,0.),(t+2.01)*.85)-5.82),
    np.hypot(u-25.90,t-.88)-5.20)
  slab=13.35-.20*ease(18.,26.,u)
  wave=irregular(q,r)
  limit=slab-.51-.46*np.maximum(dist-2.,0.)+.42*wave+np.sin(.95*u+.20*t)*.27
  roll=ease(27.,2.,dist)*ease(-46.,-60.,q)*ease(-133.,-109.,q)*ease(-155.,-143.,r)*ease(-6.,-1.0,s)
  z0=np.maximum(s,limit+1.1*ease(-9.,-33.,t))
  w[m,2]=s+roll*(z0-s)
  w[m,2]=np.minimum(w[m,2],s+np.maximum(0.,(13.34-np.minimum(1.,np.maximum(0,-dist))*.23)-s)+np.maximum(0.,dist)*.76)
 return w
def winterhall(b,x,y,level,cap,r,tag,plain=False):
 p0=site(x,y);a=ANGLE;q=a+pi/8
 b.select(tag)
 n=8
 # Two-tier ventilated hip, glazing on a hollow masonry base. Entrance porch on the downhill side.
 b.cyl('Foot','dark',p0,5.28,level-1.04,r+.69,r+.116,n,q)
 for j in range(8):
  phi=q+j*pi/4;u,t=plane(phi);c=p0+u*(r+.22)
  b.block('Piers','wall',c,6.83,level-.97,.63,.89,phi,False,(1.02,.81))
 b.cyl('String','trim',p0,level-1.04,level-.72,r+.275,r+.424,n,q)
 b.cyl('Seat','wall',p0,level-.72,level-.22,r+.217,N=n,phi=q)
 b.cyl('Floor','stone',p0,level-.22,level,r+.50,N=n,phi=q)
 spring=level+(2.07 if plain else 3.1)
 N=16
 for i in range(n):
  angle=a+i*pi/4
  u,t=plane(angle)
  d=r*cos(pi/n);h=r*sin(pi/n);point=p0+u*d
  beam=point-t*(h-.038)
  b.block('Posts','trim',beam,level,spring,.37,.318,angle)
  b.block('Posts','lead',beam,level+.23,spring-.15,.41,.177,angle,True)
  b.block('Frames','iron',point,spring-.10,spring+.095,.299,2*h+.11,angle)
  if i==6:
   # arched vestibule entrance
   portal(b,'Entry',p0,angle,d-.52,d,h,h,level-.015,spring+.19,level+.085,spring-.71,.67,1.94,mat='trim',glass=None,ns=8)
   b.block('Sill','stone',point+.11*u,level-.19,level+.04,.44,h,angle)
   continue
  if (x<0 and i==0)or (x>0 and i==4 and not plain):
   continue
  b.block('Sill','trim',point,level,level+.32,.253,2*h+.028,angle)
  b.block('Lights',GLASS,point-.04*u,level+.29,spring,.047,2*h,angle,True)
  for j in range(1,6):
   b.block('Stiles','iron',point+t*h*((j-3)/3.),level+.29,spring,.118,.073,angle,True)
  for j in [.37,.73]:
   z=level+(spring-level)*j
   b.block('Stiles','iron',point,z,z+.052,.112,h*2,angle,True)
 def slates(lo,hi,r1,r2,n=8):
  # Rolled zinc rafters over polygonal panes. Closed, thin roof shells.
  b.axial('Glass',GLASS,p0,[(lo,r1),(hi,r2),(hi-.11,r2),(lo-.11,r1)],n,q,True)
  for j in range(n):
   t0=ringpoints(n,1.,q)[j];t1=ringpoints(n,1.,q)[(j+1)%n]
   for k in range(5):
    v=t0+(t1-t0)*k/5
    b.rod('Ribs','iron',xyz(p0+v*r1,lo+.016),xyz(p0+v*r2,hi+.016),.057 if k else .113,.042 if k else .085,6,True)
  for t in [.25,.57,.79]:
   z=lo+t*(hi-lo);r=r1+t*(r2-r1)
   b.band('Ribs','lead',p0,z,z+.047,r-.06,r+.14,n,q,True)
 if plain:
  slates(spring+.12,cap-.28,r+.22,.231,n)
 else:
  slates(spring+.12,spring+1.17,r+.24,r*.842,n)
  b.band('Ring','iron',p0,spring+1.12,spring+1.28,r*.842-.23,r*.842+.12,n,q)
  h=cap-1.56
  b.band('Lantern','warm',p0,spring+1.28,h,r*.842-.2,r*.842-.085,n,q)
  for j in range(n):
   dir=plane(a+j*pi/4)[0];t=plane(a+j*pi/4)[1];span=r*.842*sin(pi/n);base=p0+r*.842*cos(pi/n)*dir
   for k in range(-3,3):
    b.block('Stiles','iron',base+t*k*span/3.,spring+1.22,h,.264,.084,a+j*pi/4,True)
  b.band('Eave','iron',p0,h,h+.135,r*.842-.25,r*.842+.375,n,q)
  slates(h+.16,cap-.28,r*.842+.38,.233,n)
 b.cyl('Boss','lead',p0,cap-.36,cap-.164,.28,.216,n,q)
 b.rod('Finial','metal',xyz(p0,cap-.164),xyz(p0,cap+.46),.089,.037,8,False)
def poolhouse(grey=False):
 b=Store(grey)
 for i,x in enumerate([-10.24,10.24]):
  winterhall(b,x,.73,13.64,21.32,4.63,'Suns'+str(i))
  winterhall(b,x,-6.37,13.64,17.72,3.32,'Porch'+str(i),True)
 winterhall(b,25.86,.89,13.53,17.49,4.37,'Propagation',True)
 greenhouse(b,(GL+T*.73,ANGLE,12.07,4.66,13.64,3.05,1.59,6),5.49,'GlassWalk',True)
 b.select('SunTerrace')
 b.block('Plinth','wall',site(18.13,.78),6.28,13.29,8.26,2.81,ANGLE)
 b.block('Promenade','stone',site(18.13,.78),13.29,13.58,8.26,2.84,ANGLE)
 for s in [-1,1]:
  b.block('LowWall','wall',site(18.13,.78+s*1.28),13.58,14.18,8.04,.29,ANGLE)
  b.block('LowCoping','trim',site(18.13,.78+s*1.28),14.18,14.33,8.1,.36,ANGLE,True)
 return b
def effect4(mode):
 d=H3 if mode=='arcade' else H2
 change=relocate4(d)
 def f(k,v,grey,m):
  w,mask,name=change(k,v,grey,m)
  if k in ('TER_DistantValley','TER_MainCliffCampus','L2_Water'):
   w=bay(w,k,mode=='arcade')
  return w,mask,name
 return f
def full4(mode='arcade',grey=False):
 d=H3 if mode=='arcade' else H2
 arch=[add_model(mode,grey),field(grey),hothouse(grey),eastern(d,grey)]
 if mode=='arcade':arch.append(poolhouse(grey))
 return combine(updated(context(grey),mode,grey,effect4(mode)),*[b.model()for b in arch])
if __name__=='__main__':
 g=full4()
 c={k:np.array(v)for k,v in read(A/'steeple-arcade.json')['cameras'].items()}
 for n,box in [('autumn',None),('low',[5480,460,7420,2587]),('high',[5160,1320,7000,1990]),('below',None)]:
  ids,dep=diag(g,'bay4',n,c[n],w=990,box=box)
  print(n,[(x,np.count_nonzero(ids==i))for i,x in enumerate(g['names'])if x.startswith(('R3_Suns','R3_Porch','R3_Propagation'))and (ids==i).sum()>200])
 soil=Field(g,bed)
 for n,a in poolhouse().arrays():
  if n.endswith(('Foot','Podium','Plinth')):
   v=a['v'];z=soil(v);flag=v[:,2]==v[:,2].min()
   print(n,'contact',(z-v[:,2])[flag].min().round(2),'max',z.max().round(2))
