from stadium3 import *
from geom3 import topmap
from tess3 import finer,context
def footprint(a,r,margin=0.):
 # Signed approximate distance to each of the oval, seating banks, gate.
 # Positive outside. Inner bench stops before the toe of the public stair.
 apron=(np.hypot(a/61.7,r/np.where(r<0,31.83,29.74))-1.)*36.
 c=np.where(r<0,48.95,41.16)
 radius=np.where(r<0,78.85,70.94)
 wing=np.maximum(np.abs(a)-np.where(r<0,47.48,42.74),(np.hypot(a/radius,r/c)-1.)*42.)
 north=np.maximum(np.abs(r)-2.19,np.abs(a+61.96)-4.91)
 return np.minimum.reduce([apron,wing,north])-margin
def tidal(v,k):
 c=v.copy()
 x,y,z=c.T
 if k=='L2_Water':
  # Extend only the inside edge, under dry soil. Move bottom rim too to keep the skin closed.
  mask=(x>-223)&(y>-81)&(y<389)
  x[mask]=np.maximum(x[mask],np.interp(y[mask],[-81,-54,-19,39,91,126,155,193,230,287,320,357,389],[-156,-111,-114,-106,-91,-90,-90,-72,-69,-73,-94,-164,-238]))
  return c
 # Ease the near headland out of the sightline to the two tiers of open arches.
 s0=(x>-205)&(x<-91)&(y>-81)&(y<242)&(z>-7.)
 if s0.any():
  q,u,h=v[s0].T
  curve=np.interp(u,[-81,-60,-32,-12,11,37,59,76,94,110,139,158,172,194,224,242],[-168,-157,-144,-140,-137,-133,-131,-129,-128,-126,-123,-117,-111,-107,-116,-128])
  edge=curve+1.17*np.sin(.24*u)+.66*np.cos(.47*u)
  t=q-edge
  w=ease(-198.,-173.,q)*ease(22.,11.,t)*ease(-81.,-37.,u)*ease(242.,205.,u)
  h0=np.interp(u,[-81,-48,-8,27,63,89,112,145,160,183,204,242],[4.9,2.96,3.13,3.48,3.51,2.7,1.35,.91,.29,.14,.17,-1.])
  h0+=.55*irregular(q,u)+.53*np.sin(.24*q-.09*u)
  crown=h0+.83*np.maximum(t,0.)+.18*np.minimum(t,0.)
  crown-=5.5*ease(-2.,-10.,t)
  crown=np.maximum(-5.33,crown)
  c[s0,2]=h-w*(h-smin(h,crown,1.3))
 s=(x>-209)&(x<-15)&(y>93)&(y<364)&(z> -6.7)
 if not s.any():return c
 a,r=p3.local(v[s]).T
 d=footprint(a,r)
 X,Y,Z=c[s].T
 b=irregular(X,Y)
 # Grade the open end against the natural hillside and intercept the bench with an exposed rock face.
 extent=np.interp(a,[-104,-87,-70,-60,-46,-13,32,48,55,67,81,110],[-173,-89,-48,-37,-28,-34,-30,-23,-21,-39,-76,-170])
 # Bedrock passes under the retaining spine. Preserve undercroft free water through the whole outer arc.
 vlt=-42.99*np.sqrt(np.maximum(0.,1-(a/73.5)**2))
 duct=ease(65.,46.1,np.abs(a))
 bay=np.maximum(extent,(vlt+7.)*duct-110*(1.-duct))
 shore=ease(bay+7.6,bay-1.6,r)*ease(-138.,-116.,r)
 shore*=ease(112.,71.,a)*ease(-102.,-74.,a)
 # Sculpt a rounded sill under the access apron, out of the water.
 centre=ease(-71.,-65.,a)*ease(-52.,-58.,a)*ease(9.5,3.,np.abs(r))
 # Shift terrain under the upper flights so it stays below top of the north socket.
 deck=FF-1.37-1.21*ease(-57.5,-63.,a)
 tmin=deck-1.15+.31*b
 rock=ease(7.,2.12,d)
 lim=tmin+np.maximum(d-1.99,0.)*.43
 aim=Z+rock*(np.minimum(lim,Z)-Z)
 if k=='TER_DistantValley':
  # A short natural berm closes the silhouette of the two end walls.
  verge=(ease(-42.,-16.,r)*ease(38.,23.,r)*ease(90.,66.,abs(a))*ease(46.,62.,abs(a)))
  land=FF-2.31+.66*b+.74*np.sin(Y*.29+X*.15)-.121*np.maximum(0.,abs(a)-65)
  aim=aim+verge*(np.maximum(land,aim)-aim)
  aim+=centre*(FF-2.08-aim)
 bedz=-5.59+.49*b+.37*np.sin(.31*Y+.17*X)
 aim=aim+shore*(np.minimum(aim,bedz)-aim)
 c[s,2]=aim
 return c
def lowerpath(x,y):
 # Measured 3.4 m wide inclined landing, preserve all rocks supporting either side.
 along=(x+30.32)*.555+(y-201.34)*.832
 across=(x+30.32)*.832-(y-201.34)*.555
 return ease(6.2,3.37,np.hypot(np.maximum(-along,0.),across))*ease(27.,22.,along)
def dock(k,v,grey,mode,add=0):
 if k.startswith('L3_'):return None,None,None
 if k.startswith('West_N02_'):
  w=v.copy();w[:,2]-=3.72
  return w,None,k
 w,mask,name=slope(k,v,grey,mode,add)
 if k in ('TER_DistantValley','P3_RockHill','L2_Water','TER_MainCliffCampus'):
  w=tidal(w,k)
  if k!='L2_Water':
   f=lowerpath(v[:,0],v[:,1])
   w[:,2]+=f*(v[:,2]-w[:,2])
 if k in ('TER_L2e_Bedding','P3_RockCrags'):
  if k=='TER_L2e_Bedding':tag=np.arange(len(w))//57
  else:tag=groups(k)
  new=tidal(w,k);mx=np.zeros(tag.max()+1);np.maximum.at(mx,tag,w[:,2]-new[:,2])
  w[:,2]-=mx[tag]
 return w,mask,name
def newbank(mode='arcade',grey=False,func=dock):
 return combine(updated(context(grey),mode,grey,lambda *a:func(*a,0.)),add_model(mode,grey).model(),field(grey).model())
def wet(g):
 water=Field(g,lambda k:k=='L2_Water');soil=Field(g,bed)
 ticks=np.loadtxt(R/'field/E-water.csv',delimiter=',',skiprows=1)
 t=-Q+pitch*(ticks[:,0]-.5)+ticks[:,1]
 xy=np.array([p3.xy(u,r)for u,r in zip(t,ticks[:,2])]);z,n,s=soil(xy,True)
 w=water(xy);d=w-z
 check=np.c_[ticks[:,:3],xy,w,z,d]
 bad=np.where(d<.25)[0]
 print('water',len(d),len(bad),'miss depth',min(d).round(3),max(d).round(3),'near',check[np.argmin(d)].round(2),n[np.argmin(d)])
 print('north',p3.socket(),soil(p3.socket()),'lower steps soil',soil([[-31.7,202.23],[-25.,207.]]))
 for k in ['Apron','Core','Retaining','Foot','Access','HillBase','Cheek']:
  v=g['v'][indices(g,'R3_Field_'+k)];q=v[v[:,2]<-8.3];h=soil(q)-q[:,2]
  print(k,'min contact',h.min().round(2),'max',h.max().round(2))
 return check
def clearance(g):
 turf=select(g,lambda k:k.startswith('R3_Field_'))
 soil=Field(g,bed)
 for n in ['Turf','Walk','Deck','HillDeck','Access','Gallery']:
  q=turf['v'][indices(turf,'R3_Field_'+n)];q=q[q[:,2]>0]
  h=soil(q)-q[:,2]
  j=h.argmax();print(n,'occluded',sum(h>0.),'worst',h[j].round(2),q[j].round(2))
def views3(g,tag):
 for n in ['36','37','up','wide','high','low']:
  if n in ['low','high']:
   box=[1210,1870,2540,3050]if n=='low'else[1470,1180,2770,2180]
  else:box=None
  diag(g,tag,n,field_cam[n] if n in field_cam else cam[n],w=950,box=box)
if __name__=='__main__':
 g=newbank()
 c=wet(g);clearance(g)
 for n in ['34','36','37']:
  c=field_cam[n];print(n,c[:3],Field(g,bed)(c[:3]))
 views3(g,'field2')
 topmap(g,'field2-plan',[-168,8,120,342],4.)
