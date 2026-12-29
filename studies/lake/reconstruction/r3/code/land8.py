from harbour8 import *
from geom3 import diag,topmap
import basin3
from balance8 import bundle8
def motion8(w,k):
 if k not in ('TER_DistantValley','TER_MainCliffCampus','TER_L2e_Bedding'):return w
 q=w.copy();x,y,z=q.T
 # grade low green tongue, a seam between the valley and the meadow
 if k=='TER_DistantValley':
  t=ease(-156,-132,x)*ease(-73,-92,x)*ease(-153,-179,y)*ease(-232,-208,y)*ease(-14,-6,z)
  q[:,2]-=t*np.maximum(0,z-(-2.03+.127*(y+185.)+.21*irregular(x,y)))
  q=grade8(q)
 # Tidal rocks in front of the near bay. The two low ridges keep the stair out of sight.
 x,y,z=q.T
 limit=np.interp(y,[-147.,-123.,-87.,-64.,-42.,-19.,5.,41.,81.,116.,169.,191.],[-151.,-149.,-145.,-143.,-139.,-136.,-133.,-130.,-126.,-123.,-117.,-115.])
 bd=limit+.94*irregular(x,y)+.62*np.sin(.29*y)
 t=ease(-165.,-119.,y)*ease(204.,158.,y)*ease(-201,-166.,x)*ease(bd+9.,bd-2.,x)*ease(-15.,-5.,z)
 drop=t*np.maximum(0,z-(-1.97+.36*irregular(x,y)+.46*(x-bd)))
 if k=='TER_L2e_Bedding':
  step=drop.reshape(-1,57).max(1)
  drop=np.repeat(step,57)
 q[:,2]-=drop
 return q
def route8(g):
 soil=Field(g,bed)
 for k,q in path8().items():
  v=unit(q[-1,:2]-q[0,:2]);t=np.array([-v[1],v[0]])
  pts=np.vstack([q+np.r_[t*h,0.]for h in [-1.12,0.,1.12]])
  z,hit,d=Field(g)(pts,True);z-=pts[:,2]
  j=np.abs(z)>.04
  print(k,round(z.min(),3),round(z.max(),3),int(j.sum()), Counter(hit[j]).most_common(4),pts[j][:1], 'soil',np.max(soil(pts)-pts[:,2]).round(3))
 q=lamps8()
 for n in ['low','high']:
  p=TEST[n];px=pixel(n,p,q);ids,dep=crop3(n,p,None,None,g)
  u,v=np.rint(px).astype(int).T
  print(n,[str(s) for s in g['names'][ids[v,u]]],np.round(1./dep[v,u],1))
def run8():
 t=detail('Lantern7')
 for k in ['TER_DistantValley','TER_MainCliffCampus','TER_L2e_Bedding']:
  j=indices(t,k);t['v'][j]=motion8(t['v'][j],k)
 g=combine(t,harbour(False).model())
 route8(g);basin3.wet(g)
 topmap(g,'land8',[-139,-61,270,340],9)
 for n,box in [('low',[1100,2030,2440,3030]),('high',[1370,1200,2750,2200])]:
  for t,p in [('old',TEST[n]),('w',bundle8(n,unit=True,stiff=1.17,show=False))]:
   diag(g,'landing8'+t,n,p,w=730,box=box)
if __name__=='__main__':run8()
