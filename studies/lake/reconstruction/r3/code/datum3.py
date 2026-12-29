"""Shared civil profiles in metres. Preserve the shoreline, ground floors, lower stair and upper landing."""
from shore3 import *
def ease(a,b,t):
 w=np.clip((t-a)/(b-a),0.,1.)
 return w*w*(3-2*w)
def smin(x,y,k=1.):
 return np.minimum(x,y)-.25*k*np.maximum(1-abs(x-y)/k,0.)**2
def irregular(x,y):
 return .51*np.sin(x*1.016+y*.34)+.43*np.sin(y*.56-x*.33)+.28*np.sin(y*1.29+x*.71)+.36*np.cos(.33*x-.21*y)
def verge(x,y,add=0):
 # Limit of exposed stone across measured cross-sections from the inlet to the saddle.
 # The cross sections interpolate in world coordinates. A single profile is evaluated for all views.
 bluffs=[-95.,-68,-48,-29,-8,15,38,56,68,86,105,125,141,155,163,174,187,199,215,232,252,275,300,327,370,412]
 bench=[-129.,-129,-126,-122,-116,-109,-101,-94,-91,-85,-78,-71,-65,-61,-59,-55,-51,-46,-42,-37,-31,-23,-17,-9,7,18]
 flat=[7.,8.1,9.2,10.7,12.6,14.,17.3,18.7,20.8,23.4,24.8,26.8,28.3,29.36,29.65,30.6,31.32,31.63,32.,32.91,33.8,35.1,36.3,37.7,39.,46.]
 # Shelves break towards the foot of the tower. The top of the front slope sits inside the lawn shoulder.
 b=np.interp(y,bluffs,bench)+.9*np.sin(.18*y)+.65*np.cos(.35*y)
 z=np.interp(y,bluffs,flat)
 dx=x-b
 tilt=np.interp(y,bluffs,[.86,1.,1.,1.06,1.26,1.61,1.72,1.66,1.52,1.45,1.11,.98,.94,1.04,1.04,1.01,.92,.84,.79,.74,.66,.61,.59,.56,.56,.56])
 relax=ease(109.,148.,y)
 z=z+tilt*(.19*np.minimum(dx,0.)+1.09*np.maximum(dx,0.)+.71*np.maximum(0.,dx-8.))+.82*np.sin(.22*dx-.23*y)+irregular(x,y)
 z+=.84*np.sin(.77*dx+.042*y)
 # a terraced rock lip near the front angle of the old wall
 z+=3.6*ease(-104,-97,x)*ease(-80,-93,x)*ease(3,17,y)*ease(43,24,y)
 # second apron down to the water, keep the original outer shore elevations
 z+=5.2*ease(-39,-60,y)
 # nested footing keys, flat central beds within a broken shoulder
 for k,H,R in [('S01',33.7,5.4),('S02',49.7,5.2)]:
  a,c=p[k][:2]
  d=np.hypot(x-a,y-c)
  t=ease(R+5,R-.3,d)
  z+=t*((H+.21*(x-a)+.18*irregular(x,y))-z)
 # a shallow cove at the former west shoulder, tapering to the bluff under the formal garden
 z-=4.8*ease(-142.,-121.,x)*ease(-76.,-94.,x)*ease(7.,22.,y)*ease(83.,50.,y)
 return z+add
def western(v,add=0):
 x,y,z=v.T
 mask=ease(-152,-138,x)*ease(-74,-45,y)*ease(436,344,y)*ease(4.,11.,z)
 # Unused shelf to just below the garden slab. Keep east side of terrace fixed.
 edge=np.interp(y,[-60,-40,-20,0,20,39,56,68,82,110,152,176,191,213,240,270,317,407],[-99,-97,-98.2,-98.,-88,-76.5,-73.2,-69.,-59.,-46,-31.5,-30.,-31.,-36.,-15.,-6.,10.,41.])
 mask*=ease(edge,edge-4.6,x)
 mask*=1-ease(14.,37.,y)*ease(92.,56.,y)*ease(-103.5,-114.,x)
 # lower route remains unchanged including both landings
 sel=mask>0
 d=np.zeros(len(v))
 if sel.any():
  A=verge(x[sel],y[sel],add)
  d[sel]=(z[sel]-smin(z[sel],A,3.0))*mask[sel]
 return d
def court(v):
 x,y,z=v.T
 # Open the north-facing arcade over the raised lower hall and behind the steps.
 # Do not remove the breast beneath the four drum foundations or fill the path.
 weight=ease(-23.,-11.,x)*ease(36.,24.,x)*ease(129.,145.,y)*ease(199.,179.,y)*ease(42.,58.,z)
 w=ease(152.,174.,y)
 limit=62.74-1.38*w-3.79*ease(172.,191.,y)+.21*irregular(x,y)+.68*np.sin(.28*x)
 # secondary turret sits in a socket
 x0,y0=p['small'][:2];d0=np.hypot(x-x0,y-y0)
 limit+=ease(8.,2.,d0)*1.7
 crest=(z-smin(limit,z,2.35))*weight
 # An independently walled stair to a postern with no lower link in J. Back the entire return, avoid squeezing the flight.
 toe=ease(-39.,-30.,x)*ease(16.,-2.,x)*ease(160.,169.,y)*ease(194.,182.,y)*ease(45.,54.,z)
 return np.maximum(crest,(z-smin(z,55.3+.282*(x+22.)-.21*(y-174.)+.49*irregular(x,y),2.))*toe)
def hardground(v,mode,add=0):
 d=western(v,add)
 if mode=='arcade':d=np.maximum(d,court(v))
 return d
def rigid(v,k,mode,add=0):
 if k=='TER_L2e_Bedding':tag=np.arange(len(v))//57
 else:tag=groups(k)
 c=v.copy();d=hardground(v,mode,add)
 # Move whole outcrops without pulling apart cleaved faces. Do not move the front toe or emerge below water.
 mx=np.zeros(tag.max()+1);np.maximum.at(mx,tag,d)
 minz=np.full(len(mx),np.inf);np.minimum.at(minz,tag,v[:,2])
 if k.startswith('TER_'):
  mx=np.where(minz<.2,np.minimum(mx,3.72),mx)
 c[:,2]-=mx[tag]
 return c
@lru_cache(None)
def groups(k):
 from scipy.sparse import csr_matrix
 from scipy.sparse.csgraph import connected_components
 raw=np.load(M/'J-candidate-raw.npz');f=raw[k+'_f'];n=len(raw[k]);a=f.ravel();b=f[:,[1,2,0]].ravel()
 return connected_components(csr_matrix((np.ones(len(a)),(a,b)),shape=(n,n)),directed=False)[1]
def slope(k,v,grey,mode,add=0):
 if k in ('TER_MainCliffCampus','TER_DistantValley','P3_RockHill'):
  a=v.copy();a[:,2]-=hardground(v,mode,add);return a,None,k
 if k in ('P3_RockCrags','TER_L2e_Bedding','P5_RockDescentCrags'):
  return rigid(v,k,mode,add),None,k
 if k=='STR_CampusPlateauSlabs':
  a=v.copy();a[a[:,0]<-80,0]=-73.7;return a,None,k
 if k.startswith('West_S03_'):
  # J has two separated segments. Preserve the lower section with its existing return exactly.
  return v,v[:,1]<40,k
 return relocation(k,v,grey,mode)
def bailey(b):
 # Small enclosed rampart with two actual open bays at its east end.
 b.select('S03')
 line=np.array([[-64.1,155.3],[-63.7,152.5],[-59.4,151.93],[-55.1,152.51],[-51.4,153.3],[-48.05,155.63],[-46.42,159.38],[-45.6,163.35],[-49.32,163.54]])
 zvals=[36.0,37.8,39.5,42.35,45.88,48.93,51.28,51.28]
 for j,(a,c,h)in enumerate(zip(line,line[1:],zvals)):
  u=unit(c-a);a=a-.19*u;c=c+.19*u;phi=math.atan2(u[1],u[0])
  spanwall(b,a,c,17.,h-2.16,1.72,'dark','Buttress')
  if j<=4:spanwall(b,a,c,h-2.16,h,1.72)
  else:covered(b,a,c,1.72,h-2.16,h,2,h-1.89,.91,.45,.47,.27)
  belt(b,a,c,h,h+.21,1.95)
  for i in range(3):
   centre=a+(c-a)*(i+.5)/3
   b.block('Merlon','wall',centre,h+.21,h+.88,.84,1.67,phi)
   b.block('MerlonCap','coping',centre,h+.88,h+1.,.92,1.79,phi,True)
  if j:
   x=a+u*.15
   b.block('Pier','dark',x,18.,h-2.16,1.12,2.53,phi,False,(.88,.86))
   b.block('Pier','trim',x,h-2.16,h-1.91,1.06,2.29,phi,True)
 # Small return into the base of the guardroom
 spanwall(b,line[-1],p['S02'][:2],17,51.19,1.71)
 belt(b,line[-1],p['S02'][:2],51.19,51.46,1.94)
def add_model(mode='west',grey=False):
 b=Store(grey);ward(p,b,mode);bailey(b)
 return merged(b,grey)
def model3(mode='west',grey=False,func=slope,add=0):
 b=add_model(mode,grey)
 return combine(updated(detail('J',grey),mode,grey,lambda *args:func(*args,add)),b.model())
def run():
 for label,add in [('grade',0.),('quiet',-3.),('open',-6.)]:
  g=model3('arcade',add=add)
  for n in ['low','high']:
   d=report(g,n,label=label,show=True,verbose=False)
   print(n,label,d['visibility'])
  if add==0:
   for n in ['up','wide','winter','above']:diag(g,label,n,cam[n],w=1030)
 dump(M/'datum0-report.json',d)
if __name__=='__main__':run()
