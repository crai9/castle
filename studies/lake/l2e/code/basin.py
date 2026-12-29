"""L2 landforms. X east, Y north, metres. All stations and relief are hypotheses."""
import numpy as np
from numpy import sin,cos
from survey import M,Z,eye,high
valley='TER_DistantValley';rear='Rear mountain ranges';water='L2_Water'
V=np.load(M/'D-grids.npz')
old=V[valley][:73*91].reshape(73,91,3).astype(float)
# Station Y, west and east limits. Limits south of +90 follow the edge of D.
common=[(-520,-256,-256),(-505,-282,-226),(-457,-312,-189),(-381,-331,-147),(-322,-355,-111),(-273,-367,-92),(-228,-350,-81),(-196,-322,-76),(-161,-318,-85),(-125,-317,-111),(-80,-304,-124),(-38,-297,-152),(0,-312,-159),(42,-296,-166),(72,-301,-175)]
banks={
'E':[(116,-249,-182),(177,-238,-192),(221,-225,-197),(264,-210,-170),(310,-205,-154),(348,-214,-173),(474,-384,-246),(535,-415,-282),(630,-418,-247),(855,-395,-133),(1080,-487,-224),(1290,-609,-305),(1490,-538,-296),(1750,-376,-107),(1980,-364,-102),(2330,-589,-283),(2740,-541,-375),(2910,-350,-266),(2940,-293,-293)],
'F':[(116,-276,-185),(148,-269,-179),(166,-263,-185),(196,-273,-178),(222,-262,-189),(245,-246,-188),(270,-258,-196),(302,-247,-175),(334,-229,-153),(355,-226,-156),(374,-218,-166),(397,-231,-205),(442,-300,-237),(525,-343,-246),(670,-344,-164),(780,-308,-161),(900,-397,-212),(1090,-577,-305),(1200,-535,-301),(1420,-437,-192),(1600,-477,-145),(1810,-595,-224),(2010,-632,-306),(2200,-618,-210),(2660,-329,36),(2890,-305,132),(3300,-663,-89),(3860,-1170,-594),(4210,-1082,-530),(4740,-724,-132),(5140,-767,-297),(5630,-1185,-623),(6060,-954,-433),(6570,-490,-183),(6710,-444,-303),(6760,-374,-374)],
'G':[(117,-286,-174),(178,-279,-157),(235,-244,-170),(295,-280,-133),(373,-248,-124),(435,-256,-146),(535,-342,-92),(665,-311,-37),(850,-215,-44),(1040,-236,45),(1320,-165,108),(1630,-221,132),(1880,-282,92),(2160,-155,197),(2420,-93,382),(2660,-113,425),(2870,2,574),(3150,-255,464),(3510,-481,321),(3890,-438,376),(4390,-135,661),(5000,506,1368),(5570,934,1610),(6190,620,1382),(6920,103,944),(7540,383,1420),(8230,1361,2131),(9180,1482,2080),(10350,398,1190),(11100,586,984),(11450,1003,1257),(11500,1156,1156)]}
# Contrasting folds. Divide distance and summit relief vary independently.
divides={'E':(1180,2260,3560,5260),'F':(1850,4210,8090,12150),'G':(2430,5820,10240,15600)}
lift={'E':(.92,.76,.78,.70),'F':(1,1,1,1),'G':(1.38,1.6,1.6,1.75)}
# Asymmetric watersheds, broad low pass centred just west of the far shoulder.
bear=[-180,-90,-55,-31,-17,-9,-5,-1,1,4,5.6,7,8.8,11,14,16,18,21,24,28,32,37,42,46,49,51,54,57,60,64,70,79,90,180]
height=[
[36,36,160,183,154,104,69,35,25,9,19,19,30,32,62,63,55,88,74,92,98,116,97,121,162,172,147,126,97,104,99,86,40,36],
[54,54,350,369,225,160,110,35,31,10,33,27,38,111,142,153,191,177,163,312,345,434,458,429,486,553,567,606,542,463,395,268,119,54],
[72,72,479,703,526,323,169,60,43,12,51,37,43,112,234,301,236,279,457,571,633,736,835,1128,1322,1410,1575,1498,1464,1598,1355,930,285,72],
[90,90,724,690,713,498,274,92,64,9,38,37,83,264,338,322,466,483,688,741,1038,1478,1563,1591,1694,1851,2022,2168,2215,1748,1402,1004,358,90]]
def ramp(a,b,t):
 u=np.clip((t-a)/(b-a),0,1)
 return u*u*(3-2*u)
def curve(x,a,b):
 # Monotone cubic Hermite. Zero tangent at a return keeps narrow necks open.
 a=np.array(a,float);b=np.array(b,float);h=np.diff(a);d=np.diff(b)/h
 p,q=d[:-1],d[1:]
 mid=np.where(p*q>0,2*p*q/np.where(abs(p+q)<1.e-10,1.,p+q),0.)
 slope=np.r_[d[0],mid,d[-1]]
 j=(np.searchsorted(a,x)-1).clip(0,len(a)-2)
 t=np.clip((x-a[j])/h[j],0.,1.)
 return b[j]+(b[j+1]-b[j])*t*t*(3-2*t)+h[j]*t*(1-t)*((1-t)*slope[j]-t*slope[j+1])
def channel(y,k):
 a,b,c=np.array(common+banks[k],float).T
 return curve(y,a,b),curve(y,a,c)
def wave(x,y,i):
 return (.48*sin(x*.93+y*.34+i)*cos(.62*y-.42*x+i*.78)+.29*cos(1.75*x-.94*y+2*i)+.17*sin(2.6*y+2.32*x+i*2.7)+.09*cos(5.7*x-1.23*y+.84*i))
def ridges(x,y,k,scale=1.,relief=1.):
 dx=x-eye[high][0];dy=y-eye[high][1]
 r=np.hypot(dx,dy);angle=np.degrees(np.arctan2(dx,dy))
 for j,d in enumerate(divides[k]):
  d*=scale
  a=np.radians(angle)
  centre=d*(1+.074*sin(a*6.7+.7*j)+.043*cos(a*14.8+2.1*j)+.012*sin(a*39.1+2.3*j))
  w=d*(.165+.038*sin(a*8.5+1.8*j))
  t=(r-centre)/w
  # Oblique drainage ribs and broken, rounded divides across an asymmetric flank.
  ox=(dx+.19*dy)/d;oy=(dy-.36*dx)/d
  spur=wave(ox*29,oy*18,j+1)
  fold=wave(ox*71+2*spur,oy*36,j)
  small=wave(ox*178,oy*121,j+3)
  u=t+.18*spur+.058*fold
  crest=curve(angle,bear,height[j])*lift[k][j]*relief
  shape=np.maximum(0,1-(np.sqrt(.008+u*u)-.0894)*np.where(u<0,.78,1.24))
  h=crest*shape*(1+(.056+.18*np.minimum(abs(u),1))*spur+.044*fold+.017*small)
  yield h*ramp(-450,140,y)
def legacy(v):
 a=v.copy();x,y,z=a[:1351*105].T
 # Only the unplanted northern extension conflicts. Keep the full A/B sector and planted flanks.
 f=ramp(560,760,y)*ramp(-1080,-728,x)
 z+=(-52-z)*f
 return a
def axes(k):
 # Keep original sample positions on the whole campus grid. Add resolution at the new neck.
 xx=np.unique(np.r_[old[0,:,0],np.arange(-292,-171,3.)])
 yy=old[:,0,1]
 def grow(first,end,step,factor,cap):
  out=[]
  while first<end:
   first+=step;out.append(first);step=min(step*factor,cap)
  return np.array(out)
 r=divides[k][-1]*1.36
 return np.r_[-grow(520,4700,12,1.025,62)[::-1],xx,grow(560,r,12,1.013,64)],np.r_[-grow(380,666,11,1.05,60)[::-1],yy,grow(420,r,10,1.0125,61)]
def land(k,scale=1.,relief=1.,layers=False):
 xs,ys=axes(k);x,y=np.meshgrid(xs,ys)
 west,east=channel(ys[:,None],k)
 width=east-west;tip=banks[k][-1][0]
 d=np.maximum.reduce([west-x,x-east,0*x-y-520,0*x+y-tip])
 # Break the shoreline on scales smaller than a spur. Suppress meanders at the tips.
 w0=wave(x*.21,y*.13,5);w1=wave(x*.046,y*.031,7);w2=wave(x*.012,y*.009,3)
 w3=wave(x*.0024,y*.0029,6)
 d=d+(1.18*w0+1.62*w1+np.minimum(width*.032,24)*w2)*ramp(2,38,width)
 bed=Z+np.interp(d,[-800,-230,-110,-42,-18,-5,0,6,13,25,46,84,165,280,500,1700],[-44,-33,-22,-10,-6,-2.1,0,2.05,3.5,5.2,7.7,10.5,14,18,24,29])
 foot=bed+(1.4*w0+2.7*w1+4*w2+4*w3)*ramp(0,40,d)
 foot=np.maximum(foot,np.minimum(2,.12*d)+Z)
 foot=np.where(d<0,bed,foot)
 hills=[]
 for z in ridges(x,y,k,scale,relief):
  hills.append(z*ramp(3,65+np.maximum(0,y)*.022,d))
 rid=np.maximum.reduce(hills)
 # Height-limited apron at the first turn, layered terrain beyond.
 ground=foot+np.maximum(0,rid-np.maximum(0,foot)*.78)
 # Merge into D's valley only outside its castle-side shore and terrace contacts.
 ix=np.searchsorted(old[0,:,0],np.clip(xs,-520,560));ix=np.maximum(1,ix)
 iy=np.searchsorted(old[:,0,1],np.clip(ys,-380,420))
 a=old[iy[:,None],ix-1];b=old[iy[:,None],ix]
 prev=a[...,2]+((x-a[...,0])/(b[...,0]-a[...,0])).clip(0,1)*(b[...,2]-a[...,2])
 lateral=ramp(-176,-218,x)*ramp(-88,-28,y)
 bend=ramp(85,136,y)*ramp(-102,-168,x)
 outer=ramp(142,280,y)*ramp(-5,-112,x)
 north=ramp(295,535,y)*ramp(180,18,x)
 blend=np.maximum.reduce([lateral,bend,outer,north,ramp(420,605,y),ramp(-510,-648,x),ramp(560,750,x),ramp(-180,-224,y)*ramp(-306,-349,x),ramp(-214,-255,y)])
 # Carry the west spur outside the lake opening. Its section is tied to the lawn crest.
 rl=np.hypot(x-3.8844,y+202.425)
 al=np.degrees(np.arctan2(x-3.8844,y+202.425))
 ref=np.interp(al,[-65,-52,-43,-38,-36,-35.6,-35.18,-34.17,-32.64,-31.58,-30.5,-28.3,-26,-23],[.07,.094,.143,.16,.165,.185,.199,.188,.173,.162,.149,.124,.102,.061])
 r0=614+np.clip(al+35,-8,12)*6.0
 u=(rl-r0)/np.where(rl<r0,103,152)
 rise=(6.18+ref*rl)*(1-np.sqrt(.008+u*u)+.0894)
 west_guard=ramp(-280,-297,x)*ramp(4,46,d)*ramp(80,190,y)
 ground=np.maximum(ground,rise*west_guard-60*(1-west_guard))
 # Keep the southwest rim where it supports the two rear projections.
 blend*=1.-ramp(-385,-493,x)*ramp(203,118,y)*ramp(-215,-86,y)
 blend*=1.-ramp(-96,-28,x)*ramp(-176,-272,y)*ramp(-463,-380,y)
 # Seat the southern bank against the outer south apron. Bury all edges of the water.
 transition=ramp(-184,-206,y)*ramp(-140,-94,x)*ramp(16,-42,x)
 cap=(2.7+.83*w1)*ramp(-81,-70,x)
 ground=np.where((y<-184)&(x>-78),np.maximum(ground,cap),ground)
 blend=np.maximum(blend,transition)
 z=prev*(1-blend)+ground*blend
 z=np.where((x>-162)&(x<-68)&(y<-210)&(y>-224),np.maximum(z, Z+.55+np.minimum(0,(x+85)*.4)),z)
 # Tuck the extended southwest foot behind the accepted rear ranges.
 sw=np.maximum(ramp(-520,-815,x)*ramp(226,115,y),ramp(-380,-595,y)*ramp(-135,-74,x))
 # The south and southwest skirts blend back down off the old mesh.
 tail=np.minimum(0,y+380)*.39
 side=np.minimum(0,x+520)*.31
 sx=ramp(-53,-18,x)*ramp(-185,-242,y)
 z+=sx*(prev+np.maximum(-110,tail)-z)
 wx=ramp(210,110,y)*ramp(-470,-520,x)*ramp(-280,-130,y)
 z+=wx*(prev+np.maximum(-110,side)-z)
 z=np.where((x<-520)&(y<175),np.minimum(z,prev+np.maximum(-110,side)),z)
 z=np.where((x>-110)&(y<-380),np.minimum(z,prev+np.maximum(-110,tail)),z)
 z=np.minimum(z,z*(1-sw)+sw*(-104))
 z=np.where((x< -520)&(y<130),np.minimum(z,prev+np.maximum(-360,side)),z)
 if layers:return xs,ys,z,blend,hills,d
 return xs,ys,z
def ribbon(k):
 # A single closed, swept water solid. The outer rim belongs under dry banks.
 y=np.unique(np.r_[np.arange(-565,banks[k][-1][0]+50,5.),np.array(common+banks[k])[:,0]])
 w,e=channel(y,k)
 margin=np.interp(y,[-565,-380,-300,-233,-160,76,260,530,1050,3500,12000],[52,40,32,20,26,22,25,38,61,95,143])
 # No incursion through the protected campus slab.
 left=w-margin;right=np.where((y>=-221)&(y<=84),np.minimum(-59,e+margin),e+margin)
 return np.stack([np.c_[left,y,0*y+Z],np.c_[right,y,0*y+Z]],axis=1)
def grid(xs,ys,z):return np.dstack((*np.meshgrid(xs,ys),z))
def faces(a):
 i=np.arange(a.shape[0]*a.shape[1],dtype=np.int32).reshape(a.shape[:2])
 return np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
def triangles(a):
 q=faces(a)
 return np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]])
if __name__=='__main__':
 for k in banks:
  xs,ys,z=land(k)
  print(k,z.shape,np.min(z),np.max(z),len(ribbon(k)))
# L2 second pass. All stations through Y +4740 use F. Shared geometry for study and layout.
extension=[(5140,-767,-297),(5630,-1185,-623),(6120,-1092,-436),(6620,-1305,-557),
 (7270,-2100,-1270),(7790,-2275,-1430),(8530,-1980,-956),(9030,-1935,-1185),
 (9650,-2385,-1610),(10100,-2410,-1780),(10730,-2070,-1440),(11260,-1895,-1350),
 (11600,-1800,-1500),(11770,-1640,-1640)]
for option in ['H','I','J','K']:
 banks[option]=[b for b in banks['F'] if b[0]<5140]+extension
 divides[option]=divides['F'];lift[option]=lift['F']
land0=land
def land(k,scale=1.,relief=1.,layers=False):
 if k in 'EFG':return land0(k,scale,relief,layers)
 xs,ys,z,blend,hills,d=land0(k,scale,relief,True)
 x,y=np.meshgrid(xs,ys);dx=x-eye[high][0];dy=y-eye[high][1]
 t=np.degrees(np.arctan2(dx,dy));r=np.hypot(dx,dy)
 if k!='H':
  # A lower back pass with an eroded rim to the west. Keep the lake shore and wet bed.
  lowplain=4.5+1.7*wave(x*.007,y*.004,4)+2.3*wave(x*.001,y*.002,5)
  neck=curve(t,[-12,-4,0,1.6,3.2,4.3,5.3,7.5,8.7,9.6,11.5,13],[0,0,.72,.89,1,1,.75,.77,.72,.44,.08,0])
  floor=ramp(1750,3500,r)*ramp(2,18,d)
  z-=floor*neck*np.maximum(z-lowplain,0.)
  # Western flanks and the saddle behind the bend (folded ridgelines in metres).
  rough=wave(x*.005,y*.004,2)
  wave2=wave(x*.021,y*.014,3)
  spine=7860+320*rough+130*np.sin(.002*x)
  flank=curve(t,[-18,-10,-7,-4,-2.8,-1.9,-1.25,-.6,0,1.45,2.4,4.1,5.4,6.1,7.5,8.2,9.6,11.4,12.3],
                 [70,435,476,452,410,284,87,39,38,31,19,4,31,26,28,26,55,164,0])
  if k=='K':
   # Retain local saddle relief. Its absolute crest cannot fall below the geometric horizon.
   flank=curve(t,[-18,-10,-8.1,-5.8,-4.1,-2.5,-1.1,-.6,.45,1.5,2.7,3.55,4.1,4.48,5.35,5.98,7.15,8.1,9.65,11.45,12.9],
                [70,459,468,443,366,310,236,201,197,159,76,42,5,47,143,116,118,127,154,221,20])
   spine+=ramp(3.2,6.,t)*1200
  q=np.abs(r-spine)/(1140+125*rough)
  west=flank*np.maximum(0,1-q*.91)**1.4*(1+.055*wave2+.05*rough)
  z=z+np.maximum(0,west-z)*ramp(4,120,d)*ramp(5900,6350,r)*ramp(9900,9350,r)*ramp(-18,-12,t)*ramp(12,11.5,t)
  # Lower V on a second, much nearer wooded spur. All first returns are outside this envelope.
  tr=curve(t,[-4,-2,0,1.55,2.66,3.45,4.1,4.65,5.36,6.,7.18,8,9.7,11.4,12.6],
           [8,29,31,25,9,4,2.5,8,21,17,17,20,27,26,16])
  if k=='K':tr*=.73+.27*ramp(1.4,4,t)
  offset=r-(1425+24*wave2-12*rough)
  m=ramp(-5,-1,t)*ramp(13,10,t)*ramp(1.5,30,d)*ramp(1040,1280,r)*ramp(2290,1980,r)
  landform=1.9+(tr-1.9)*np.maximum(0,1-np.abs(offset)/360)**.93+0.8*wave2
  z+=m*(landform-z)
  # A broken eastern range behind the inherited near folds. Add depth via a trailing ridge.
  eform=curve(t,[38,42,45,47,48.5,50.5,52,53.6,54.3,55.5,56.9,57.45,58.7,59.6,60.8,62,68,73],
          [690,1300,1675,1873,1990,2155,2212,2354,2306,2341,2342,2392,2311,2326,2310,2315,1460,600])
  f=(r-12120-(115*rough+115*np.sin(.0014*y+.2)))/(1650+180*rough)
  east=eform*np.maximum(0,1-(np.sqrt(f*f+.004)-.063)*np.where(f<0,.95,1.16))*(1+.007*wave2+.016*rough)
  z+=np.maximum(0,east-z)*ramp(9000,9900,r)*ramp(38,45,t)*ramp(72,63,t)
  if k=='K':
   # Smaller broken shoulder, below the remote summit in the higher camera.
   s=curve(y,[-50,30,72,111,128,152,173,198,242,265,333,410],[18,54,108,139,156,167,164,146,118,90,71,37])
   q=(x-(341+.19*(y-157)+7*wave2))/np.where(x<340,158.,255.)
   near=s*np.maximum(0,1-(np.sqrt(.005+q*q)-.071)*1.02)*(1+.023*wave2+.012*wave(x*.074,y*.051,3)+.11*np.minimum(1,np.abs(q))*wave(x*.044,y*.039,1))
   z+=np.maximum(0,near-z)*ramp(261,326,x)*ramp(5,97,y)*ramp(380,269,y)
  if k=='J':
   # Parallax control. No adjustment of any camera or near castle hillside.
   s=curve(y,[-150,-20,65,120,157,185,206,220,240,268,300,340,385,445],[22,90,126,155,171,181,194,196,193,183,156,105,64,20])
   q=(x-(440+.044*(y-219)+2*wave2))/np.where(x<440,120.,336.)
   near=s*np.maximum(0,1-(np.sqrt(.009+q*q)-.095)*.85)*(1+.014*wave2+.014*wave(x*.083,y*.057,2)+.09*np.minimum(1,np.abs(q))*wave(x*.044,y*.039,1))
   z+=np.maximum(0,near-z)*ramp(270,408,x)*ramp(31,108,y)*ramp(420,348,y)
 if layers:return xs,ys,z,blend,hills,d
 return xs,ys,z

# L2 pass 3. Reuse K's lattice, envelope, joins and original water solid.
from survey import B
from functools import lru_cache
previous=land
for opt in 'LM':
 banks[opt]=banks['K'];divides[opt]=divides['K'];lift[opt]=lift['K']
@lru_cache(None)
def source():
 xs,ys,z,b,h,d=previous('K',layers=True)
 assert np.array_equal(z.astype('f'),np.load(B/'measure/K-grid.npz')['z'])
 old=np.load(B/'measure/I-grid.npz')['z']
 return xs,ys,z,b,h,d,old
def west(k,x,y,z,d):
 dx=x-eye[high][0];dy=y-eye[high][1];r=np.hypot(dx,dy)
 t=np.degrees(np.arctan2(dx,dy))
 n=wave(.008*x,.004*y,4)
 # L drops into an exterior valley beyond the 3.5 km return. Feather out well before
 # the adjoining summits. Keep every sample of both banks, the bed and exposed shoreline in K.
 mask=ramp(-5,-1.3,t)*ramp(11.8,8.25,t)*ramp(3650,4880,r)*ramp(110,320,d)
 if k=='L':
  # A declining floor with lateral slopes. A col in the original high divide sits
  # between it and the lake catchment. No active water in the exterior valley.
  drop=curve(t,[-3,-.6,.45,1.5,2.8,4.1,5.35,6.,7.2,8.4,10.],[.0055,.00615,.0064,.00517,.005,.0054,.00445,.0043,.00396,.0038,.004])*r+np.maximum(0,r-9750)*.008
  cut=drop*(1+.07*n)
  trough=ramp(4.2,1.2,np.abs(t-4.07+.2*n))
  lower=z-cut-trough*(4.0+np.maximum(0,7450-r)*.0048)
  # Retain the silhouette of K's two shoulders with a narrow notch between them.
  z=z+(lower-z)*mask
  return z
 # M retains the rear divide and lets the higher eye look down onto a lower
 # saddle above the next bend. The outer catchment stays above the lake.
 shoulder=ramp(-3,-.97,t)*ramp(10.8,8.1,t)
 z-=mask*np.maximum(0,np.minimum(z-1.25,.0011*r))
 rough=wave(.015*x,.009*y,4)
 # Asymmetric transverse folded spur above dry ground behind the next bend.
 crest=curve(t,[-2,-.7,.35,.95,1.56,2.2,2.64,3.45,4.12,4.6,5.35,5.98,7.18,8.1,9.7,12],
                [17,33.5,32.9,30.3,27.3,17.9,13.7,8.25,3.95,12.1,23.4,18.95,19.75,24.3,28,23])
 center=1423+16*rough-139*ramp(1.4,4.,t)+120*ramp(4.2,5.8,t)
 rel=(r-center)/np.where(r<center,232+26*n,110+14*n-59*ramp(1.14,0,abs(t-4.08)))
 spine=1.06+(crest-1.06)*np.maximum(0,1.-abs(rel)*.95)+.24*rough
 w=ramp(1070,1260,r)*ramp(2030,1620,r)*shoulder*ramp(2,16,d)
 wet=z<Z
 rim=np.maximum.reduce([np.roll(wet,(j,i),(0,1)) for i in [-1,0,1] for j in [-1,0,1]])
 z+=w*(~rim)*(spine-z)
 return z
def east(k,x,y,z,old):
 mask=(x>=260)&(x<=680)&(y>=0)&(y<=398)
 a,b=x[mask],y[mask]
 # Restore the common substrate under K's mound, then form a new escarpment.
 orig=old[mask]
 f=wave(a*.086,b*.054,4);g=wave(a*.041,b*.03,8)
 if k=='L':
  # One long tilted bench, a trough and lower foreground ribs.
  sy=[0,42,65,86.67,97.78,108.89,120,131.11,142.22,153.33,164.44,175.56,188,201,221,247,281,330,400]
  sx=[462,428,392,368,356,344,332,332,332,332,332,332,332,344,368,392,404,418,435]
  h=[84,135,157,160.5,153,150,161,162,163,162.5,161.4,158.7,148,151,142,95,76,58,18]
 else:
  # Offset, eroded noses rise to the right. The route between the two escarpments
  # is oblique, with a second outcrop in front and a shallow pass above it.
  sy=[0,42,65,86.67,97.78,108.89,120,131.11,142.22,153.33,164.44,175.56,188,201,221,247,281,330,400]
  sx=[428,416,392,368,356,320,320,320,320,320,320,320,344,356,368,392,404,418,435]
  h=[75,147,164,162,155.5,157,157.6,158.8,158.8,158.35,155.7,138,138,136,114,100,76,54,19]
 spine=curve(b,sy,sx)
 dz=curve(b,sy,h)
 t=a-spine
 width=np.where(t>0,243+21*f,104+15*g)
 q=np.abs(t)/width
 phase=b-.61*a+7*g
 # Gullies running off the face, stepped exposed rock benches and erosion.
 spur=f*13+g*11-11*np.sin(phase*.165)+6*np.cos(phase*.29+.06*a)
 shelf=8*np.sin((.11*a-.048*b)+.46*g)
 zz=dz*np.maximum(0,1-q*.82)+ramp(2,38,abs(t))*(spur+shelf)
 if k=='M':
  rid=curve(b,[0,60,107,132,164,180,211,232,261,297,380],[26,78,89,106,125,111,138,116,85,50,18])
  rr=a-(306+.25*(b-211)+5.9*g)
  nose=rid-.97*np.abs(rr)+4*f
  zz=np.maximum(zz-10*ramp(3,36,-t),nose)
 w=ramp(260,313,a)*ramp(680,510,a)*ramp(5,63,b)*ramp(380,290,b)
 z[mask]=orig+w*np.maximum(0,zz-orig)
 return z
def land(k,scale=1.,relief=1.,layers=False):
 if k not in 'LMN':return previous(k,scale,relief,layers)
 xs,ys,base,blend,hills,d,old=source()
 x,y=np.meshgrid(xs,ys)
 z=spurs(x,y,narrows(x,y,base.copy(),d),old) if k=='N' else east(k,x,y,west(k,x,y,base.copy(),d),old)
 assert np.all(z[d<=0]==base[d<=0])
 if layers:return xs,ys,z,blend,hills,d
 return xs,ys,z
# Third option. Keep the fall in the outer valley local to one river plain.
banks['N']=banks['K'];divides['N']=divides['K'];lift['N']=lift['K']
def narrows(x,y,z,d):
 lower=west('L',x,y,z,d)
 dx=x-eye[high][0];dy=y-eye[high][1]
 t=np.degrees(np.arctan2(dx,dy));r=np.hypot(dx,dy)
 q=wave(x*.007,y*.004,2)
 # An outlying shallow gully drops north on the dry side of the lake divide.
 limit=ramp(3.65,1.39,abs(t-4.05+.28*q+.18*sin(y*.0038)))
 cap=np.maximum(lower,np.minimum(z,2.5+1.5*q))
 lower=cap+limit*(lower-cap)
 # Two subsidiary spurs flank the outlet. These keep a distinct inflection
 # at the base of the V, reducing the flat line of the nearer shore beyond.
 a=curve(t,[2.55,3.12,3.48,3.78,3.96,4.1,4.28,4.55,4.95,5.35],[0,0,4,15,23,16,10,0,0,0])
 lower+=a*ramp(6940,7750,r)*ramp(9250,8390,r)
 return lower
def spurs(x,y,z,old):
 m=(x>=260)&(x<=680)&(y>=0)&(y<=398)
 a,b=x[m],y[m]
 base=old[m]
 # Three en echelon spurs. The foremost one carries the low outline. A
 # shallower, oblique rib runs north behind the bell tower.
 f=wave(a*.08,b*.05,3);g=wave(a*.14,b*.11,8)
 t=a-308
 band=curve(b,[0,64,86,98,109,120,131.11,142.22,153.33,164.44,175,191,235,253,267,300,343],
              [31,74,92,127,153.3,154.8,155,154.9,152.75,145,121,129,93,103,81,68,30])
 u=t/np.where(t<0,62.,115.)
 left=band-np.abs(u)*102+ramp(1.,22,abs(t))*(12*f+11*g+9*np.sin(.2*b-.112*a))
 # Gently descending crest to the north, separated from the face by the ravine.
 t=a-curve(b,[0,64,87,98,109,120,144,174,197.8,210,245,288,350],[412,365,345,320,320,344,380,393,392,380,392,425,455])
 band=curve(b,[0,53,65,75.6,86.7,97.78,109,119,144,173,198,220,246,265,297,350],
             [89,160,157,149,145,151,140,138,130,118,151,137,119,106,73,45])
 right=band-abs(t)*np.where(t<0,1.42,.65)+ramp(1.,23,abs(t))*(f*14+g*12+9*np.cos(.14*b-.09*a))
 t=a-curve(b,[0,40,75.56,97.78,108.89,120,159,180,230,275,315,380],[379,392,404,416,428,452,479,448,395,358,329,305])
 band=curve(b,[0,42,75.56,86.67,97.78,108.89,120,142,186,220,251,275,304,358],
              [51,110,150,158,170,175,170,144,131,142,105,111,66,38])
 tail=band-abs(t)*np.where(t<0,1.62,.83)+(8*f+13*g)*ramp(0,42,abs(t))
 side=curve(b,[0,42,65,83,101,116,138,142,167,189,207,235,258,277,300],
            [18,34,79,87,91,77,93,105,91,112,86,73,81,68,41])-1.34*abs(a-287-.086*(b-140))+8*g+3*f
 highland=np.maximum.reduce([left,right,tail,side])
 # Carve diagonal clefts and leave two short shelves on the west-facing wall.
 across=b-.55*(a-288)+.11*(a-288)*g
 step=curve(across,[41,74,86,100,110,123,137,151,159,182,201,215,230,264,314],
       [0,4,-9,12,16,-13,-7,11,9,-17,4,7,-9,2,0])
 highland+=ramp(308,296,a)*ramp(260,274,a)*(step+8*f)
 # Knuckles at the front release the sharp dip toward the trailing summit.
 shelf=curve(a,[304,320,332,344,356,368,380,392,404,416],[94,121,146,151,148,155,156,161,146,119])
 highland=np.maximum(highland,shelf-1.41*abs(b-88+.19*(a-345)))
 z[m]=base+ramp(260,305,a)*ramp(630,499,a)*ramp(5,51,b)*ramp(369,295,b)*np.maximum(0,highland-base)
 return z

# L2d • Conserve N's grid, western lobe, distal folds and water topology.
nland=land
nribbon=ribbon
knots={
 'P':[(397,-232,-178),(434,-270,-194),(476,-269,-167),(534,-202,-133),(600,-239,-115),(635,-214,-129),(680,-221,-145),(725,-284,-174),(780,-308,-185),(900,-397,-212)],
 'Q':[(397,-231,-170),(435,-282,-183),(535,-343,-137),(632,-260,-101),(694,-186,-119),(754,-215,-145),(815,-287,-133),(900,-347,-78),(990,-259,-61),(1075,-171,-85),(1145,-203,-80),(1222,-318,-124),(1330,-435,-159),(1420,-437,-192),(1600,-477,-145)],
 'R':[(397,-231,-171),(441,-278,-178),(535,-343,-122),(634,-257,-96),(714,-191,-119),(780,-244,-134),(864,-295,-108),(953,-273,-62),(1040,-212,-31),(1130,-212,-66),(1230,-315,-71),(1340,-321,-16),(1490,-242,39),(1560,-158,27),(1630,-187,-7),(1719,-360,-73),(1810,-595,-224),(2010,-632,-306)]}
for key,kk in knots.items():
 banks[key]=[v for v in banks['N'] if v[0]<=374]+kk+[v for v in banks['N'] if v[0]>kk[-1][0]]
 divides[key]=divides['N'];lift[key]=lift['N']
def ribbon(k):
 if k not in knots:return nribbon(k)
 a=nribbon('N');y=a[:,0,1]
 a[:,:,0]+=np.stack(channel(y,k),1)-np.stack(channel(y,'N'),1)
 return a
def land(k,*args,**kwargs):
 if k not in knots:return nland(k,*args,**kwargs)
 b=np.load(M/'N-grid.npz');xs,ys=axes(k);x,y=np.meshgrid(xs,ys)
 z=b['z'].astype(float)
 w,e=channel(y,k);w0,e0=channel(y,'N')
 # Recut only changed bank strips. Blend back into N on dry ground and in deeper water.
 mask=(y>348)&(y<knots[k][-1][0]+250)&(x<240)&(x>-740)&((abs(w-w0)+abs(e-e0))>1e-4)
 a=x[mask];b=y[mask];old=z[mask]
 west,east=w[mask],e[mask];wid=east-west
 wav=wave(a*.21,b*.13,5);rib=wave(a*.046,b*.031,7);hill=wave(a*.012,b*.009,3)
 d=np.maximum(west-a,a-east)+1.18*wav+1.62*rib+np.minimum(wid*.032,12)*hill
 bed=Z+np.interp(d,[-800,-230,-110,-42,-18,-5,0,6,13,25,46,84,165,280,500,1700],[-44,-33,-22,-10,-6,-2.1,0,2.05,3.5,5.2,7.7,10.5,14,18,24,29])
 bank=bed+ramp(0,44,d)*(1.4*wav+2.1*rib+4*hill+2.5*np.sin(.027*b+.016*a))
 bank=np.where(d>0,np.maximum(bank,Z+np.minimum(2,.12*d)),bed)
 def side(o,new,sign):
  diff=abs(o-new)
  return ramp(.02,4,diff)*ramp(95,18,np.maximum(np.minimum(o,new)-a,a-np.maximum(o,new)))*ramp(0,23,sign*(a-.5*(west+east))+wid*.48)
 wt=np.maximum(side(w0[mask],west,-1),side(e0[mask],east,1))
 # Fill abandoned bed even when the new opposing shore crosses the old bank.
 wt=np.maximum(wt,ramp(.15,5,abs(w0[mask]-west)+abs(e0[mask]-east))*((d>0)!=(old>Z)))
 z[mask]=old+(bank-old)*wt
 return xs,ys,z

# L2e uses P's swept water solid and axis for every test.
base_ribbon=ribbon
for name in 'STUVW':
 banks[name]=banks['P'];divides[name]=divides['P'];lift[name]=lift['P']
def ribbon(k):return base_ribbon('P' if k in 'STUVW' else k)
