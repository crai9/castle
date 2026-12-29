"""A continuous, hollow, walkable gallery, driven by measured sockets and four independent views.
Components span arc length s and a signed distance y (+ toward the garden)."""
from path4 import sw,IV,NT
import numpy as np
import math
from mason3 import Store,portal,plane,xyz,pi,arch
from panes11 import pane
Z=79.989;D=2.57;I=D-.75;L=sw.L
# The hipped chimney roof is on the far side of the turret. No geometry there is moved with the sweep.
walls=('P3_HighBlock','P3_HighLantern','P3_HighRange')
layout=('STR_RearHighKeep','STR_RearHighLantern','STR_RearHighGallery')
def remove(k,v,grey=False):
 key=k.removeprefix('STUDY_Slate_').removeprefix('Lead_').removeprefix('Flash_')
 if key.startswith(walls+layout+('R3_IvyGallery_','R3_Landing_','R3_Arcade_')):return None,None,None
 return v,None,k
class Curved(Store):
 def __init__(self,grey,model=sw):
  super().__init__(grey);self.path=model
 def add(self,l,m,v,f,decor=False):
  if self.grey and decor:return
  x=np.asarray(v,float).reshape(-1,3)
  assert x[:,0].min()>-.001 and x[:,0].max()<L+.001,(self.tag,l,x[:,0].min(),x[:,0].max())
  super().add(l,m,self.path.bend(x),f,decor)
 def strip(self,l,m,a,c,y1,y2,lo,hi,decor=False):
  assert hi>lo and a<c and y2>y1
  if self.grey and decor:return
  self.layers(l,m,[[[x,y1,lo],[x,y2,lo],[x,y2,hi],[x,y1,hi]] for x in np.linspace(a,c,1+math.ceil((c-a)/.52))],decor=decor)
 def core(self,i):
  k=(layout if self.grey else walls)[1 if i==0 else 0 if i>=4 else 2]
  self.tag='R4_Bed'+str(i)
  return k
 def finish(self,k):self.data[k].extend(self.data.pop(self.tag+'_Bed'))
def barrel(b,l,r,low,peak,top,spring):
 # Extrude the real diminishing intrados between faces. The dressed voussoirs follow the same curve.
 th=np.linspace(-pi*.5,pi*.5,33)
 x=(l+r)/2+(r-l)/2*np.sin(th)
 zz=spring+(peak-spring)*np.cos(th)
 b.layers('Bed','wall',[[[s,y,h] for y,h in [(-D,z),(D,z),(D,top),(-D,top)]] for s,z in zip(x,zz)])
 if b.grey:return
 name=b.tag;b.tag='R4_Curve'
 for sign in (-1,1):
  for j in range(32):
   def band(i,t):
    a=th[i]+t;end=abs(np.sin(a))>.98
    st=(r-l)*.5*np.sin(a)+(l+r)*.5
    z=spring+(peak-spring)*np.cos(a)
    u=.333*np.sin(a);h=.325*np.cos(a)
    return [[st+u*k,sign*(D+dy),z+h*k]for dy,k in [(-.04,0),(.07,0),(.112,1),(-.04,1)]]
   b.layers('Voussoir','trim'if j%5 else 'coping',[band(j,.00135),band(j+1,-.00135)],decor=True)
  b.strip('Drip','coping',l,r,D-.02 if sign==1 else -D-.13,D+.13 if sign==1 else -D+.02,top-.11,top+.02,True)
 b.tag=name
# Upper chords follow the first two night arches. The lamp gallery and retaining stair pass UNDER separate spans.
piers=[10.05,19.84,29.04,36.93,46.07]
def feet(b):
 for i,s in enumerate(piers):
  k=b.core(i)
  z=54.80
  b.strip('Bed','dark',s-.84,s+.84,-D,D,z,65.44)
  b.strip('Bed','wall',s-.84,s+.84,-D,D,65.44,79.665)
  b.finish(k)
  b.tag='R4_Curve'
  for w,h,y,r in [(62.61,.27,.12,.11),(66.72,.17,.118,.113),(67.37,.195,.14,.123),(71.80,.22,.18,.15),(75.43,.12,.11,.09),(75.78,.25,.13,.10),(76.22,.21,.195,.175)]:
   b.strip('Course','coping' if h<.22 else 'trim',s-.84-r,s+.84+r,-D-y,D+y,w,w+h,True)
  for sign in (-1,1):
   for dx in [-.565,.565]:
    b.block('Pilaster','wall',[s+dx,sign*(D+.09)],62.05,75.4,.225,.3,0,True)
    b.block('Capital','trim',[s+dx,sign*(D+.09)],75.39,75.68,.39,.44,0,True,top=(1.1,1.1))
 for i,(l,r) in enumerate(zip([0]+[x+.829 for x in piers],[x-.829 for x in piers]+[L])):
  k=b.core(i)
  if i==5:
   # Tall north seat against an open, narrower socket.
   b.strip('Bed','wall',l,r,-D,D,77.24,79.655)
  else:
   if i==0:b.strip("Bed","wall",0,.351,-D,D,76.59,79.659)
   barrel(b,l+.35 if i==0 else l,r,0,79.532,79.656,[76.60,75.57,75.5,75.87,77.181][i])
  if i in (1,2,3):
   barrel(b,l,r,1,71.36,71.955,67.69)
   b.strip('Bed','stone',l,r,-D,D,71.94,72.16)
   for side in (-1.,1.):
    y=side*(D-.157)
    b.strip('Bed','wall',l,r,y-.16,y+.16,72.15,72.52)
    b.strip('Bed','coping',l,r,y-.197,y+.197,73.153,73.292)
    for x in np.linspace(l+.12,r-.12,1+math.ceil((r-l)/.37)):
     b.block('Bed','trim',[x,y],72.50,73.173,.137,.176)
  b.finish(k)
# Seventeen radial planes. Small bays diminish toward the turn because the end drum masks the last ones.
planes=np.array([.09,3.212,6.878,10.045,13.61,16.60,19.965,22.90,25.95,28.44,31.68,34.69,37.66,40.7,43.86,46.8,L-.19])
def lights(b,dress):
 for start,end,H in [(0,planes[3],True),(planes[3],L,False)]:
  bands=[(79.64,79.989),(85.824,86.145),(89.419,89.747),(94.49,94.837)]if H else [(79.64,79.989),(85.689,85.979),(90.244,90.533),(94.49,94.837)]
  b.tag='R4_IvyGallery' if H else 'R4_Curve'
  for ix,(z0,z1)in enumerate(bands):
   b.strip('Walk','stone',start,end,-I-.11,I+.11,z0,z1)
   for f in (-1,1):
    b.strip('Ribbon','trim',start,end,min(f*(D+.122),f*1.76),max(f*(D+.122),f*1.76),z0,z0+.188)
    b.strip('Drip','coping',start,end,min(f*(D+.16),f*2.51),max(f*(D+.16),f*2.51),z0+.045,z0+.094,True)
    x0,x1=(0,planes[0]) if H else (L-.19,L)
    b.block('Anta','wall',[(x0+x1)/2,f*(D+I)/2],z0+.173,bands[ix+1][0]+.007 if ix<3 else 94.838,x1-x0,D-I)
  for sign in [-1,1]:
   x=planes[3]+(.003 if H else 0.)
   if H:
    b.block('Buttress','wall',[x,sign*(D+.142)],79.651,94.625,.565,.334)
    for h in [79.94,85.931,89.532,94.56]:
     b.block('Offset','coping',[x,sign*(D+.176)],h-.076,h+.066,.635,.436,decor=True)
  # The second and third floors stop at the bay return. The ground floor passes through.
  if H:b.block('Party','wall',[planes[3],0],85.685,94.56,.31,2*I)
 for j,(x0,x1) in enumerate(zip(planes,planes[1:])):
  x=(x0+x1)*.5;w=x1-x0;ivy=j<=2
  b.tag='R4_IvyGallery'if ivy else ('R4_Curve' if j<12 else 'R4_Keep')
  # The first three bays close to the oriel use the measured blind–glass–blind rhythm.
  bands=([(79.828,85.836,81.486,85.588),(86.007,89.425,86.258,89.176),(89.594,94.507,89.822,94.096)] if ivy else
         [(79.828,85.698,81.286,85.410),(85.877,90.252,86.158,89.994)])
  if not ivy:
   for sign in [-1,1]:
    b.block('Attic','wall',[x,sign*(D+I)/2],90.431,94.501,w,D-I)
    b.block('Table','trim',[x,sign*(D+.055)],91.01,91.23,w,.233,decor=True)
    for xx in np.linspace(x0+w/8,x1-w/8,4):
     portal(b,'Arcade',[xx,0],sign*pi/2,D-.01,D+.106,w/8,w/8,91.54,93.518,91.71,92.78,.259,.413,shape=0.,glass=None,deco=0,ns=6) if not b.grey else None
  for level,(z,h,sill,crown) in enumerate(bands):
   for side in (-1,1):
    ang=side*pi/2;point=[x,0]
    width=min(2.52 if ivy else 2.165,w-.42)
    if j==3:width=2.35
    rise=width*.508;spring=crown-rise
    blind=side<0 and ((ivy and j!=1 and level>0)or (j>=3 and level==2) or (j in (5,9,13)and level<2))
    special=dress and ivy and side<0 and not blind
    tint='azure'if ivy else 'leaded'
    portal(b,'Wall',point,ang,I,D,w/2,w/2,z,h,sill,spring,rise,width,shape=.057,glass=None if special or blind else tint,windows=3,ns=14 if ivy else 10,deco=2,relief=.151,splay=.036)
    if special:pane(b,point,ang,I,D,width,sill,spring,rise,.057,18,tint,.036,.223,.159,4)
    if blind:
     b.block('Blind','wall',[x,side*(I+.17)],z+.025,h-.028,w-.092,.365)
     b.block('Spring','trim',[x,side*(I+.396)],spring-.077,spring+.061,width+.087,.16,0,True)
    if b.grey:continue
    for sign in (-1,1):
     cx=x+sign*(width/2+.106)
     b.cyl('Shaft','trim',[cx,side*(D+.045)],sill-.043,spring,.081,N=8,decor=True)
     b.block('Capital','coping',[cx,side*(D+.045)],spring-.069,spring+.071,.231,.238,0,True)
    if j%3==0 and j>0:
     b.block('Respond','trim',[x0,side*(D+.101)],z-.011,h+.026,.233,.238,0,True)
def crown(b):
 b.tag='R4_Curve'
 b.strip('Frieze','wall',0,L,-D,D,94.819,97.98)
 for h,t in [(94.529,.073),(95.2,.114),(95.439,.117),(96.857,.118),(97.76,.12)]:
  for side in (1,-1):b.strip('Orders','coping',0,L,side*D-.185,side*D+.185,h,h+t,True)
 for side in (-1,1):
  off=side*(D-.231)
  b.strip('Parapet','wall',0,L,off-.238,off+.238,97.974,98.383)
  b.strip('Courses','coping',0,L,off-.282,off+.282,98.38,98.499,True)
  for i in range(36):
   s=(i+.5)*L/36
   b.block('Merlon','wall',[s,off],98.38,98.984,.765,.47)
   b.block('Coping','coping',[s,off],98.98,99.099,.867,.517,decor=True,top=(.975,.943))
  if not b.grey:
   w=L/88
   for i in range(88):
    s=w*(i+.5)
    portal(b,'Arcading',[s,0],side*pi/2,D-.014,D+.178,w*.5,w*.5,95.57,96.867,95.749,96.227,.266,.35,shape=0,glass=None,deco=0,ns=7)
    b.block('Console','trim',[s+.174,side*(D+.167)],95.81,96.212,.113,.138,decor=True)
  rings=[]
  for x in np.linspace(0,L,97):
   rings.append([[x,0.,99.512],[x,0.,99.66],[x,side*2.162,98.182],[x,side*2.162,98.02]])
  b.layers('Pitch','slate',rings)
  for j in range(12 if not b.grey else 0):
   a=j/12;b1=(j+1)/12
   def tile(s,t,h):return [s,side*2.162*t,99.663-1.478*t+h]
   b.layers('Slate','slateDark' if j%4 else 'slateSmoked',[[tile(x,a,0),tile(x,a,.023),tile(x,b1,.055),tile(x,b1,.014)]for x in np.linspace(0,L,85)],decor=True)
 b.strip('Ridge','lead',0,L,-.108,.108,99.623,99.759,True)
 for x,y in [(0,.169),(L-.173,L)]:
  b.frieze('End','wall',[(-2.21,97.95),(2.21,97.95),(0.,99.616)],[0,0],0,x,y)
def build(grey=False,dress=True):
 b=Curved(grey)
 feet(b);lights(b,dress);crown(b)
 return b
if __name__=='__main__':
 for grey in (True,False):
  b=build(grey)
  print(grey,len(b.data),len(b.model()['f']))
