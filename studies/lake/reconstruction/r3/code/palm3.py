"""Two levels of glass and masonry on the field bank, inferred from 36, 37 and the low-angle action view."""
from basin3 import *
from mason3 import plane,unit,arch,towerwall,portal
from math import atan2
lower=(np.array([-43.04,182.77]),radians(33.),14.72,7.36,46.33,4.56,4.11,7)
upper=(np.array([-27.03,189.29]),radians(-3.2),10.75,7.15,54.40,4.26,2.88,4)
wing=(np.array([-18.35,190.17]),radians(86.8),6.32,5.18,54.40,4.32,2.66,3)
orb=np.array([-55.14,174.95])
GLASS='paleGlass'
def greenhouse(b,unit_spec,base=18.82,tag='Glass',slopeface=True):
 c,a,L,W,Z,H,V,N=unit_spec
 b.select(tag);u,t=plane(a);g=Z+H;l=L/2;h=W/2
 # The upper landing carries the glass roof. There are no hidden solids through the bay windows.
 def pt(x,y):return c+x*u+y*t
 def block(n,m,x,y,z,f,w,d,decor=False,top=(1,1)):
  b.block(n,m,pt(x,y),z,f,w,d,a,decor,top)
 fl=base
 block('Podium','dark',0,0,fl,Z-.77,L+.30,W+.32)
 if slopeface:
  # Downhill retaining buttresses on both sides. The upper courses do not cut the interior.
  for side in [-1,1]:
   for j in range(N+1):
    x=-l+L*j/N;hh=Z-1.63
    block('PlinthPier','wall',x,side*(h+.292),fl+.30,hh,.71,.73,False,(.74,.78))
    block('PlinthHood','trim',x,side*(h+.35),hh,hh+.29,.64,.67,True,(.77,.77))
    block('Corbel','trim',x,side*(h+.197),hh+.29,Z-.72,.47,.43,True,(1.41,1.34))
   block('BasementString','trim',0,side*(h+.144),Z-3.54,Z-3.31,L+.43,.216,True)
   for j in range(N):
    x=-l+(j+.5)*L/N
    block('BasementRecess','recess',x,side*(h+.168),Z-3.06,Z-1.35,.41,.062,True)
    block('BasementRecess','trim',x,side*(h+.212),Z-3.16,Z-3.02,.63,.129,True)
 block('Rim','trim',0,0,Z-.77,Z-.57,L+.68,W+.71)
 block('Bed','wall',0,0,Z-.57,Z-.13,L+.43,W+.46)
 block('Floor','stone',0,0,Z-.13,Z,L+.66,W+.68)
 def face(theta,span,d,nn,trim=.0):
  v,r=plane(theta);sw=span/nn
  for j in range(nn+1):
   x=(j-.5*nn)*sw
   if (j==0 or j==nn)and trim:continue
   pt0=c+v*(d-.193)+x*r
   for low,high,wd,dp,mat in [(0,.28,.55,.54,'trim'),(.28,.58,.46,.47,'wall'),(.58,.72,.51,.54,'trim'),(.72,H-.71,.365,.409,'wall'),(H-.71,H-.48,.51,.58,'trim'),(H-.48,H-.28,.545,.615,'trim')]:
    b.block('Columns',mat,pt0,low+Z,high+Z,dp,wd,theta)
   # Secondary fillets along the pier and sill.
   b.block('Pilaster','coping',pt0+v*.22,Z+.72,g-.695,.11,.18,theta,True)
  for j in range(nn):
   x=(j+.5-.5*nn)*sw
   pt0=c+v*(d-.226)+x*r
   b.block('Sills','wall',pt0,Z,Z+.45,.342,sw-.31,theta)
   b.block('Sills','trim',pt0,Z+.45,Z+.535,.391,sw-.30,theta,True)
   b.block('Glazing',GLASS,pt0,Z+.51,g-.279,.070,sw-.34,theta,True)
   for q in np.linspace(-.5,.5,5)[1:-1]:
    b.block('Stiles','iron',pt0+r*q*(sw-.36)+v*.043,Z+.51,g-.27,.072,.044,theta,True)
   for i in range(1,6):
    z=Z+.54+(H-.89)*(i/6.)
    b.block('Rails','iron',pt0+v*.05,z,z+.037,.052,sw-.35,theta,True)
  b.block('Lintel','trim',c+v*(d-.158),g-.28,g+.07,.63,span+.50-trim,theta)
  b.block('Entablature','wall',c+v*(d-.168),g+.07,g+.37,.554,span+.43-trim,theta)
  b.block('Eave','trim',c+v*(d-.107),g+.37,g+.53,.81,span+.71-trim,theta)
 for s in [0,pi]:
  face(a+pi/2+s,L,h,N)
  face(a+s,W,l,max(2,round(W/2.32)),.86)
 # Barrel-vaulted greenhouse. The ribs, purlins, fanlights and panes share spring lines.
 e=g+.51;rad=h-.063
 def shell(x,theta,offset=0.):
  return np.r_[pt(x,(rad+offset)*cos(theta)),e+(V+offset)*sin(theta)]
 ticks=np.linspace(0,pi,17)
 for j in range(len(ticks)-1):
  aa,bb=ticks[j:j+2]
  b.layers('Lantern',GLASS,[[shell(x,t,r)for t,r in [(aa,-.049),(bb,-.049),(bb,.004),(aa,.004)]]for x in [-l,l]])
 for x in np.linspace(-l,l,N*2+1):
  w=.115 if abs(x)>.98*l else .076
  for aa,bb in zip(ticks,ticks[1:]):
   b.layers('Ribs','iron',[[shell(xx,t,r)for t,r in [(aa,-w),(bb,-w),(bb,w),(aa,w)]]for xx in [x-w*.50,x+w*.50]],decor=True)
 for t0 in ticks[1:-1]:
  b.rod('Runners','iron',shell(-l,t0,.036),shell(l,t0,.036),.041,n=6)
 for s in [-1,1]:
  for aa,bb in zip(ticks,ticks[1:]):
   b.layers('Fanlight',GLASS,[[np.r_[pt(x,0.),e],shell(x,aa),shell(x,bb)]for x in [s*l,s*(l+.065)]],decor=True)
   b.rod('Radials','iron',np.r_[pt(s*(l+.079),0),e],shell(s*(l+.079),aa),.041,n=5)
  x=s*l
  b.rod('Spindle','metal',np.r_[pt(x,0),e+V],np.r_[pt(x,0),e+V+.69],.107,.025,n=8)
 block('Ridge','iron',0.,0.,e+V-.043,e+V+.116,L+.26,.17,True)
def pavilion(b):
 b.select('Orangery')
 p=orb;z=46.33;r=5.93;e=z+4.08;ang=pi/2+.11
 b.cyl('Base','dark',p,19.2,z-1.39,r+.67,r,16,ang)
 for j in range(16):
  a=ang+j*pi/8;u,t=plane(a)
  b.block('Buttresses','wall',p+u*r,20.,z-1.46,1.38,.65,a,False,(.71,.8))
  b.block('Cap','trim',p+u*r,z-1.46,z-1.16,1.1,.72,a,True)
 b.cyl('Plinth','wall',p,z-1.39,z-.29,r+.32,r+.22,16,ang)
 b.cyl('Course','trim',p,z-.29,z,r+.36,r+.48,16,ang)
 towerwall(b,p,r,r-.51,16,ang+pi/16,z,e,[(z,e,1.65,z+.52,e-1.08,.69,0,3,dict(glass=GLASS,ns=8))])
 b.cyl('Cornice','trim',p,e,e+.32,r,r+.37,16,ang)
 b.axial('Hips','lead',p,[(e+.32,r+.21),(e+.47,r+.22),(e+1.94,3.52),(e+2.13,3.37)],16,ang)
 e+=2.13;b.band('Frame','trim',p,e,e+.38,2.94,3.50,16,ang)
 th=np.linspace(0,pi*.5-.053,9);e+=.38
 profile=[(e+2.39*sin(t),3.21*cos(t)) for t in th]
 b.axial('Cupola',GLASS,p,profile,24,ang)
 for j in range(16):
  u,t=plane(ang+j*pi/8)
  for (za,ra),(zb,rb)in zip(profile,profile[1:]):
   b.rod('Bars','iron',np.r_[p+u*ra,za],np.r_[p+u*rb,zb],.063,n=5)
 b.cyl('Finial','metal',p,e+2.36,e+3.15,.257,.042,12,ang,True)
def hothouse(grey):
 b=Store(grey)
 greenhouse(b,lower,19.2,'WinterGarden')
 greenhouse(b,upper,39.85,'PalmHouse')
 greenhouse(b,wing,40.32,'FernHouse')
 pavilion(b)
 return b
def ext(x,y,spec):
 c,a,L,W,*_=spec;dx=x-c[0];dy=y-c[1]
 u,t=plane(a)
 return np.maximum(abs(dx*u[0]+dy*u[1])-L*.5,abs(dx*t[0]+dy*t[1])-W*.5)
def hotsite(v):
 q=v.copy();x,y,z=q.T
 m=(x>-69)&(x<-8)&(y>160)&(y<214)&(z>19.)
 x,y,z=v[m].T;limit=z.copy()
 for dist,h in [(np.minimum(ext(x,y,lower),np.hypot(x-orb[0],y-orb[1])-5.93),46.33),(np.minimum(ext(x,y,upper),ext(x,y,wing)),54.40)]:
  s=ease(4.51,1.15,dist)
  limit-=s*np.maximum(0.,limit-(h-1.48+.24*irregular(x,y)))
 # Keep the three short flights and both grassy margins. Ease the brow beyond them downhill.
 clear=ease(-41.,-34.,x)*ease(-7.,-12.,x)*ease(190.,195.,y)*ease(212.,201.,y)
 limit-=clear*np.maximum(0.,limit-(52.14-.064*(y-194.)+.24*irregular(x,y)))
 limit+=lowerpath(x,y)*(z-limit)*ease(197.5,199.5,y)
 q[m,2]=limit
 return q
def works(k,v,grey,mode,add=0):
 w,mask,name=dock(k,v,grey,mode,add)
 if k in ('P3_RockHill','TER_DistantValley'):
  w=hotsite(w)
 if k=='P3_RockCrags':
  tag=groups(k);move=w[:,2]-hotsite(w)[:,2]
  h=np.zeros(tag.max()+1);np.maximum.at(h,tag,move)
  w[:,2]-=h[tag]
 return w,mask,name
def whole(mode='arcade',grey=False):
 return combine(newbank(mode,grey,works),hothouse(grey).model())
def test():
 g=whole();soil=Field(g,bed)
 for name,arr in hothouse(False).arrays():
  if name.endswith(('Base','Podium','PlinthPier','Buttresses','Floor')):
   v=arr['v'];z=soil(v);sel=v[:,2]==v[:,2].min()
   print(name,'min contact',(z-v[:,2])[sel].min().round(3),'high',z.max().round(2))
 for n in ['36','37','up','wide','low','high']:
  box={'low':[2340,700,3850,2300],'high':[2500,220,3820,1730]}.get(n)
  diag(g,'garden2',n,field_cam[n] if n in field_cam else cam[n],w=1120 if not box else 580,box=box)
 topmap(g,'conservatory2',[-76,-10,154,210],12.)
if __name__=='__main__':test()
