"""Keep the landing's own earthwork fixed. Move each bedding stone as one rock.
The river can widen behind the promontories without pushing the entire basin east."""
from narrows13 import *
from scipy.interpolate import CubicSpline
def way13(kind):
 f=np.array([[215,-262,-99],[259,-245,-98],[286,-246,-102],[324,-236,-115],[347,-230,-136],[381,-229,-151],[433,-247,-143],[482,-241,-148],[535,-220,-139],[568,-218,-137],[603,-211,-130],[622,-211,-127],[700,-234,-125],[783,-252,-124],[858,-230,-111],[915,-198,-107],[961,-194,-99],[1025,-180,-92],[1107,-215,-82],[1185,-214,-73],[1286,-155,-62],[1352,-144,-55],[1428,-237,-53],[1503,-371,-66],[1549,-403,-83],[1641,-462,-100],[1712,-499,-114],[1810,-601,-184],[1890,-634,-278]],float)
 if kind in ['M','R','S','U','V']:
  # A lower range of downstream displacement. Add a shallow elongated point around 1.2 km.
  f[[16,17,18,19,20,21,22,23,24],1]=[-194,-197,-246,-265,-151,-146,-242,-393,-447]
 if kind in ['K','V']:
  f[:14,1]=[-262,-249,-245,-234,-230,-227,-256,-238,-221,-214,-208,-210,-219,-237]
 if kind in ['L','U','R','S']:
  f[:14,1]=[-262,-243,-244,-236,-227,-232,-267,-246,-216,-210,-207,-211,-235,-253]
 if kind in ['R','S','U','V']:
  f[[7,8,9,10,11,12,13,14],2]=[-158,-144,-133,-132,-129,-112,-111,-110]if kind in ['R','U']else[-157,-153,-138,-130,-128,-114,-106,-112]
 if kind in ['S','V']:
  f[[15,16,17,18,19,20,21,22,23,24,25],1]=[-226,-233,-240,-244,-229,-205,-149,-261,-423,-482,-486]
 return f
def grid13(code,sub=tp):
 ctrl=way13(code) if isinstance(code,str)else code
 t=bend13(ctrl,1.,9.6,1930.,sub)
 Y,L,R,D,E=np.asarray(t['bend']['samples']).T
 E*=geo.ramp(326.,388.,Y)
 # At the neck the interpolating interval is narrow. Move the whole shore and taper away from structures.
 X=np.c_[Y,L,R,gaussian_filter1d(D,2.35),gaussian_filter1d(E,2.6)]
 X[:1,3:]=X[-1:,3:]=0
 t['bend']['samples']=X.tolist()
 return t
def deform13(v,k,p):
 if k=='TER_L2e_Bedding':
  old=v.reshape(-1,57,3)
  q=old.mean(1).astype(float);v1=deform13(q,'bedding',p)
  return (old+(v1-q)[:,None,:]).reshape(-1,3).astype(v.dtype)
 if k=='TER_DistantValley' and p.get('divide')=='split':
  from rim15 import proposed
  w=proposed.apply_valley(v,p)
 elif k=='TER_DistantValley':w=geo.apply_valley(v,p)
 else:w=np.array(v,dtype=np.float64,copy=True)
 if k=='L2_Water'and p.get('rim'):
  from rim15 import rim
  w= rim.seat_rim(w,[],k,p['rim'])[0]
 b=p['bend']
 if b['enabled']:
  # Geometry in front of the east landing and beneath the buildings is fully outside the blend support.
  yc,lc,rc,dc,ec=np.array(b['samples']).T
  x,y=w[:,:2].T;active=(y>yc[0])&(y<yc[-1])&(x>-1850.)&(x<1200.)
  x=x[active];y=y[active]
  l,r,dt,de=[np.interp(y,yc,v0)for v0 in (lc,rc,dc,ec)]
  u=np.clip((x-l)/(r-l),0,1);off=dt+(de-dt)*u
  mix=geo.ramp(362.,518.,y)
  weight=geo.ramp(-1710.,-697.,x)
  weight*=(1-mix)*geo.ramp(-66.,-158.,x)+mix*geo.ramp(1180.,56.,x)
  weight*=np.maximum(geo.ramp(-131.,-175.,x),geo.ramp(314.,352.,y))
  w[active,0]+=off*weight
 return w.astype(v.dtype)
def trial13(t,p):
 g={**t,'v':t['v'].copy()}
 for k in northern:
  ix=indices(t,k)
  g['v'][ix]=deform13(t['v'][ix],k,p)
 return g
def coarse13():
 c=pivot13();s=read(A13/'tandem.json');h=read(A13/'water-try.json')
 ca={k:v for k,v in c['high'].items()if k in ['H','D1','D4']}
 ca.update({k:np.array(f[k]['study']['high'])for f,k in [(s,'main'),(h,'T0-4.7'),(h,'T7-4.7')]})
 t=combine(shoregeom(detail('Court12B')),mountains());samples={}
 for k in ['G','K','M','R','S','U','V']:
  par=grid13(k);t1=trial13(t,par);r=check13(t,t1);wet={}
  for cid,p in ca.items():
   out,hi,_=shorecast(t1,'high',p,div=3.01)
   wet[cid]=dict(shore=out,crest=hi)
   print(k,cid,round(out['mean'],2),round(hi['mean'],2),string(out['delta'][:18]),flush=True)
  samples[k]=dict(controls=par['bend'],squeeze=r,water=wet)
  dump(A13/'inlets.json',samples)
if __name__=='__main__':coarse13()
