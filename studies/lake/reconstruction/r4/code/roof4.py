"""North-east return. A shared slate roof across the existing masonry, behind the oriel.
Parameters are metres in the Q coordinate frame. Never change either plate transform."""
from site4 import *
from mason3 import Store,pi,plane,xyz,portal,cos,sin
from roof11 import cladding,flue
from middle4 import slices
import math
P=np.array(read(M/'roof-fit.json')['graded']['params'])
ang=math.radians(-11.80);u,t=plane(ang);centre=np.array([31.33,93.98])
crest=85.15;slope=-.0408;run=7.348;rise=5.478;outer=crest-rise;hi=8.978;lo=-13.15
def pt(x,y=0):return centre+u*x+t*y
def pos(x,y,z):return xyz(pt(x,y),z)
def shiftz(v,dz):
 out=v.copy();out[:,2]-=dz*np.clip((v[:,2]-52.)/18.,0.,1.);return out
def family(k):
 return k.removeprefix('STUDY_Slate_').removeprefix('Lead_').split('.')[0]
def edit(k,v,grey=False,opt=None):
 n=family(k)
 opt=opt or {}
 if n.startswith('R3_Clerestory_'):return None,None,None
 dz=opt.get('drop',[5.35,5.0,3.25])
 if n=='STR_RearMiddleEastReturn':
  w=v.copy()
  for tag,s in slices(n,v,True):
   w[s]=shiftz(v[s],dz[1] if tag.startswith('RightLink')else dz[2])
  return w,None,k
 if n.startswith(('P4_Cross','STR_RearMiddleCross')):return shiftz(v,dz[0]),None,k
 if n.startswith('P4_RightLink'):return shiftz(v,dz[1]),None,k
 if n.startswith('P4_EndGable'):return shiftz(v,dz[2]),None,k
 return v,None,k
class Roof(Store):
 def select(self,k):self.tag='R4_Clerestory';return self
 def add(self,l,m,v,f,decor=False):
  if self.grey and decor:return
  v=np.array(v,float).reshape(-1,3)
  local=(v[:,:2]-centre)@u
  if l in {'Slate','Slates','Trim','Gutter','Ridge','Join','Cross','Gable','Verge','Valley','WallHead','Cheek','Head'}:
   v[:,2]+=slope*local
  super().add(l,m,v,f,decor)
def bay(b,j,x0,x1):
 # Through arches carry a long room over the lower courtyard.
 di=1 if j>0 else -1
 ln=(x1-x0);mid=(x0+x1)/2;th=ang+di*pi/2
 for i in range(4):
  x=mid+(i-1.5)*ln/4
  portal(b,'Window',pt(x,0),th,abs(j)-.68,abs(j),ln/8,ln/8,74.04,78.99,74.83,77.19,1.03,1.45,shape=.12,glass='leaded',windows=2,deco=1)
 for lo1,hi1 in [(x0,x0+1.18),(x1-1.18,x1)]:
  c=pt((lo1+hi1)/2,j-.74*di)
  b.block('Pier','wall',c,47.4,73.8,hi1-lo1,1.28,ang)
  b.block('PierTrim','trim',c,72.63,72.91,hi1-lo1+.19,1.43,ang,True)
 b.block('Bearing','trim',pt(mid,j-di*.74),73.79,74.09,ln,1.38,ang)
 # A masonry relieving arch over the clear span, concentric rings.
 rad=ln/2-1.18;arc=np.linspace(-1.,1.,21)
 def path(t,r):
  x=mid+rad*t
  z=69.135+3.59*np.sqrt(max(0,1-t*t))
  return x,z
 def course(h0,h1,label,material,zoff=0.):
  rings=[]
  for i,d in enumerate(arc):
   x,z=path(d,rad)
   rings.append([pos(x,j+di*v,y)for v,y in [(h0,z+zoff),(h0,z+zoff+.485 if zoff else 73.79),(h1,z+zoff+.485 if zoff else 73.79),(h1,z+zoff)]])
  b.layers(label,material,rings,False,zoff!=0.)
 course(-1.33,-.13,'Arch','wall')
 if not b.grey:course(-.24,-.032,'ArchRing','trim',-.034)
def shell(b,detail=True):
 b.select('Clerestory')
 # Paired walls over an open substructure. The return sits on existing rear beds at each end.
 bay(b,6.98,-7.02,5.58);bay(b,-5.04,-10.38,1.43)
 for x,y,w,d in [(-5.87,.91,1.1,10.92),(.021,.91,1.15,10.92)]:
  b.block('Spine','wall',pt(x,y),73.74,74.05,w,d,ang)
 for p,q,y in [(-12.91,-7.02,6.61),(5.58,8.88,6.61),(-12.91,-10.38,-4.68),(1.43,8.88,-4.68)]:
  b.block('Return','wall',pt((p+q)*.5,y),72.,79.,q-p,.726,ang)
 b.block('Deck','wall',pt((lo+hi)/2,.925),78.78,79.044,hi-lo-.54,11.97,ang)
 for side,y in [(1,6.67),(-1,-4.73)]:
  b.block('Head','wall',pt((lo+hi)/2,y),78.38,outer,.74+hi-lo,.738,ang)
  b.block('Trim','trim',pt((lo+hi)/2,y+.15*side),outer-.29,outer-.09,hi-lo-.15,.925,ang,True)
 # Frost-proof slate underlay along the full ridge. The short eastern cross gable faces the viewer.
 back=5.37
 b.frieze('Slate','slate',[(-back,outer),(-back,outer+.065),(0,crest-.04),(run,outer+.065),(run,outer),(0,crest-.204)],centre,ang,lo,hi)
 for x,s in [(lo+.34,-1),(hi-.34,1)]:
  b.frieze('Gable','wall',[(-back+.29,78.285),(-back+.29,outer),(0,crest-.187),(run-.33,outer),(run-.33,78.285)],centre,ang,x-.23,x+.23)
  b.rod('Verge','lead',pos(x+s*.28,-back,outer+.07),pos(x+s*.28,0,crest-.016),.057)
 def slates(ro,sg,seed):
  if b.grey or not detail:return
  # Weathered tiles at small course spacing. One rake only.
  rng=np.random.default_rng(seed);k0=hi;span=hi-lo
  count=round(math.hypot(ro,rise)/.134)
  for j in range(count):
   t0=(j-.04)/count;t1=min((j+1.16)/count,1.)
   n=round(span/.242);k=.5*(j%2)
   for i in range(n+int(k>0)):
    x0=lo+max(0,i-k)*span/n+.003;x1=lo+min(n,i+1-k)*span/n-.003
    if sg>0 and x0>hi-3.66*min(1,(1.-t0)*2.43):continue
    za=outer+.071+(rise-.108)*t0+rng.uniform(.001,.012)
    zb=outer+.071+(rise-.108)*t1+rng.uniform(-.006,.003)
    a0=sg*ro*(1-t0);a1=sg*ro*(1-t1)
    b.frieze('Slates',rng.choice(['slateTawny','slatePale','slateTawny','slateDark']),[(a0,za+.011),(a0,za+.037),(a1,zb+.024),(a1,zb)],centre,ang,x0,x1,True)
 slates(run,1,2133);slates(back,-1,2831)
 for k in range(53):
  x=lo+k*(hi-lo)/53
  b.frieze('Ridge','lead',[(-.175,crest-.155),(-.162,crest+.018),(0,crest+.072),(.147,crest+.006),(.18,crest-.138),(0,crest-.038)],centre,ang,x,x+(hi-lo)/53-.003,True)
 for y in [-back,run]:
  b.rod('Gutter','lead',pos(lo,y,outer+.01),pos(hi,y,outer+.01),.108,n=10)
 # Roofed gable of the older cross range. Its ridge terminates in the main roof.
 ext=3.098;wc=3.978
 b.frieze('Cross','slate',[(-wc,outer),(-wc,outer+.08),(0,crest-.069),(wc,outer+.08),(wc,outer),(0,crest-.229)],pt(hi),ang+pi/2,-.145,ext)
 b.frieze('Gable','wall',[(-wc+.15,78.37),(-wc+.15,outer),(0,crest-.221),(wc-.15,outer),(wc-.15,78.37)],pt(hi),ang+pi/2,ext-.55,ext-.085)
 b.block('Cheek','wall',pt(hi,ext-.364),72.52,78.57,wc*2-.3,.552,ang)
 b.block('Cheek','wall',pt(hi+wc-.44,ext*.5),73.5,outer,.52,ext,ang)
 if detail and not b.grey:
  cladding(b,pt(hi,ext*.5),ang+pi/2,ext*.5+.04,wc,rise-.149,outer+.081,np.random.default_rng(212),label='Slates')
 for sg in [-1,1]:
  b.rod('Verge','lead',pos(hi,ext,crest-.047),pos(hi+sg*wc,ext,outer+.112),.101,n=10)
 b.rod('Ridge','lead',pos(hi,0,crest-.018),pos(hi,ext,crest-.018),.088,n=10)
 # Three alternating spiral pots, sized from the second image.
 flue(b,pt(0,.095),crest+.227,2.141,3,ang)
 return b
def build(grey=False,detail=True):
 b=Roof(grey);shell(b,detail);return b
if __name__=='__main__':
 for grey in (True,False):
  b=build(grey);g=b.model();print('roof',grey,len(g['v']),len(g['f']),g['v'].min(0),g['v'].max(0))
