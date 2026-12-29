"""Private upper ward proposal. Metres, compass north = +Y. No visibility-specific geometry."""
from mason3 import *
from math import atan2,radians
def foot(b,p,r,z,h,n,phi,step=.36):
 b.axial('Foot','dark',p,[(z,r+step+.14),(h-1.15,r+step),(h-.36,r+.17),(h-.14,r+.17),(h,r)],n,phi)
 b.band('Skirt','trim',p,h-.39,h-.17,r+.13,r+.26,n,phi,True)
def dormers(b,p,e,peak,r,phi=pi/2,N=4,span=1.46):
 # Arched gabled vents with a dark reveal and two inclined slate cheeks
 rise=peak-e
 for i in range(N):
  a=phi+i*2*pi/N;u,t=plane(a);base=e+rise*.395
  df=r*.655;h=rise*.119
  centre=p+u*df
  portal(b,'Dormer',p,a,df-1.38,df,span/2,span/2,base-.28,base+h,base+.08,base+.54*h,.31*h,.65*span,shape=.69,glass='recess',deco=1,ns=6,relief=.12)
  b.frieze('Gable','trim',[(-span*.53,base+h),(span*.53,base+h),(0,base+h+span*.45)],p,a,df-1.54,df+.075)
  for sign in [-1,1]:
   b.frieze('DormerRoof','slate',[(0,base+h+span*.45),(.64*span*sign,base+h-.08),(.64*span*sign,base+h+.048),(0,base+h+span*.45+.128)],p,a,df-1.66,df+.167)
  if not b.grey:b.rod('Finial','metal',xyz(centre,base+h+.43*span),xyz(centre,base+h+.43*span+.47),.056,.019)
def head(b,q):
 # A full circular outer wall with a free centre above the rock. The western
 # and eastern attached stair drums meet blank bays, never glazing.
 x,y,T,rise,D=q;A=D/2;e=T-rise;r=.443*D;ri=r-1.58;p=np.array([x,y]);N=24;face=pi/2;phi=face-pi/N
 foot(b,p,r,53.0,77.,N,phi)
 row=[]
 for j,(lo,h,sz,jamb) in enumerate([(78.,84.8,.70,1.55),(85.,92.,.94,2.0),(92.2,99.,1.21,2.32),(99.2,e-6.9,1.31,2.40)]):
  z=lo+1.52
  row.append((lo,h,sz,z,z+jamb,.78,.48,2 if j>=2 else 1,dict(deco=2,ns=8,glass='mixed',splay=.075,use=lambda i:i%2==0)))
 def blank(a,z):
  u,t=plane(a)
  return abs(u[0])>.83 and z<104
 towerwall(b,p,r,ri,N,face,77.,e-6.62,row,back=blank)
 for z in [78.65,84.81,91.97,99.02,104.6]:
  b.band('Courses','trim',p,z-.10,z+.13,r-.02,r+.15,N,phi,True)
  b.band('Courses','coping',p,z+.13,z+.21,r-.02,r+.23,N,phi,True)
 # Three projecting battlement courses separated by a ring of small machicolations.
 b.axial('Haunch','wall',p,[(e-6.62,ri),(e-6.62,r),(e-5.89,r+.08),(e-5.27,A-.49),(e-4.32,A-.42),(e-4.32,ri)],N,phi,True)
 b.band('Moulding','trim',p,e-5.36,e-5.11,A-.67,A-.27,N,phi,True)
 brackets(b,p,r-.25,e-5.32,.79,24,face,1.04,.46)
 towerwall(b,p,A-.39,ri,48,face,e-4.32,e-2.49,[(e-4.32,e-2.49,.53,e-4.16,e-3.38,.46,.05,1,dict(deco=1,glass='recess',relief=.105,ns=6))])
 b.axial('Cornice','trim',p,[(e-2.49,ri),(e-2.49,A-.37),(e-2.28,A-.11),(e-2.07,A),(e-1.99,A),(e-1.99,ri)],48,phi,True)
 b.cyl('Deck','stone',p,e-1.99,e-1.58,A-.06,A-.06,48,phi)
 b.band('Parapet','wall',p,e-1.58,e-.79,A-.92,A-.19,48,phi)
 b.band('Parapet','trim',p,e-.79,e-.62,A-.94,A-.105,48,phi)
 tooth(b,p,A-.16,e-.62,e+.13,24,.69,1.39,face)
 polygon_roof(b,p,e-1.58,T,A*.868,12,phi,'straight',spike=1.10)
 dormers(b,p,e-1.58,T,A*.868,face,4,1.61)
 for i in range(16):
  a=face+2*pi*i/16;u,t=plane(a)
  b.block('Spandrel','trim',p+u*(A-.47),e-5.12,e-4.44,.25,.29,a,True)
  b.block('SpandrelLight','warm',p+u*(A-.325),e-5.,e-4.63,.052,.19,a,True)
def flank(b,q,is_east=False):
 x,y,T,h,D=q;p=np.array([x,y]);A=D/2;r=A-.39;N=16;face=pi*.5;ph=face-pi/N;e=T-h
 foot(b,p,r,53,76,N,ph)
 rows=[]
 for i,z in enumerate([77.4,84.85,92.1,99.55]):
  if z+3.15>=e-2.6:continue
  rows.append((z,z+3.10,.66,z+.42,z+1.95,.78,.58,1,dict(use=lambda j:j%4==0,glass='recess',ns=6,deco=1)))
 towerwall(b,p,r,r-1.15,N,face,76,e-2.48,rows,back=lambda a,z:sin(a)<.0 or (cos(a)<-.7 if is_east else cos(a)>.7))
 for z in [78,86,94]:b.band('Course','trim',p,z,z+.17,r-.016,r+.127,N,ph,True)
 brackets(b,p,r-.095,e-1.78,.41,24,face,.68,.29)
 b.axial('Crown','wall',p,[(e-2.48,r-1.15),(e-2.48,r),(e-1.84,A-.08),(e-1.65,A),(e-.68,A-.14),(e-.68,r-1.15)],N,ph,True)
 b.cyl('Cornice','trim',p,e-.68,e-.40,A-.03,A+.02,N=N,phi=ph)
 tooth(b,p,A-.13,e-.40,e+.23,N,.53,.83,face)
 if is_east:
  polygon_roof(b,p,e-.40,T,A-.63,8,ph,'hood',spike=.48)
 else:dome(b,p,e-.40,T,A-.61,24,ph,spike=.59)
def belvedere(b,q):
 x,y,T,h,D=q;p=np.array([x,y]);r=D/2-.46;N=16;ph=pi/2-pi/N;z=T-h
 foot(b,p,r,51,67,N,ph)
 towerwall(b,p,r,r-1.04,N,pi/2,67,z-1.27,[(69,73,.58,69.6,71,.51,.4,1,dict(use=lambda j:j%4==0)),
   (76,80,.65,76.7,78.4,.63,.42,1,dict(use=lambda j:j%3==2))])
 b.cyl('Table','trim',p,z-1.27,z-.39,r,r+.44,N=N,phi=ph)
 brackets(b,p,r-.08,z-.61,.46,20,h=1.0)
 parapet(b,p,r+.36,z-.39,z+.13,ph,N,.44)
 b.cyl('Deck','dark',p,z-.39,z+.05,2.46,2.46,16)
 towerwall(b,p,2.35,1.91,8,pi/2,z+.05,z+3.,[(z+.05,z+2.99,1.19,z+.18,z+1.96,.77,.14,1,dict(glass=None,relief=.099))])
 b.cyl('Cornice','trim',p,z+3.,z+3.23,2.37,2.55,16)
 dome(b,p,z+3.23,T,2.50,16,spike=.48)
def bell(b,q):
 x,y,T,h,D=q;p=np.array([x,y]);ang=radians(51.8);e=T-h
 # four slightly splayed planes around the central chamber.
 r=D*.5+.12;N=4;ph=ang-pi/4
 foot(b,p,r+1.23,39.,70.,N,ph)
 b.band('Shaft','wall',p,70.,78.56,r-.43,r+1.23,N,ph)
 b.cyl('Band','trim',p,78.56,79.02,r+1.37,r+1.42,N,ph)
 # clock and stone dial. Tread bridge reaches the masonry belt.
 for j in range(4):
  a=ang+j*pi/2;u,_=plane(a)
  k=p+(r+1.23)*cos(pi/4)*u
  def hub(d,e_):return xyz(k+u*d,74.56+e_)
  b.rod('DialStone','trim',hub(-.08,0),hub(.16,0),1.26,1.23,24)
  b.rod('DialStone','lead',hub(.16,0),hub(.21,0),1.064,1.064,24)
  for i in range(12):
   t=2*pi*i/12;l=plane(a)[1];b.rod('DialMarks','metal',hub(.225,.80*cos(t))+.8*sin(t)*xyz(l),hub(.225,.955*cos(t))+.955*sin(t)*xyz(l),.033)
  t=plane(a)[1]
  for xx,zz in [(.52,.41),(-.69,.53)]:b.rod('DialMarks','metal',hub(.247,0),hub(.247,zz)+xyz(t)*xx,.066,.041)
 # Narrower perforated upper belfry. Use an octagonal plan to match both profiles.
 nr=r+.03;inner=r-1.03;N=8;ph=ang-pi/N
 b.cyl('Balcony','wall',p,79.02,79.85,r+1.33,r+.48,8,ph)
 for z in [79.85,84.18,88.51]:
  high=min(z+4.33,e-1.74)
  towerwall(b,p,nr,inner,N,ang,z,high,[(z,high,1.175,z+.52,z+2.76,.90,.77,2,dict(glass='mixed',deco=2,splay=.068))])
  b.band('Courses','trim',p,z-.015,z+.24,nr-.025,nr+.16,8,ph,True)
 b.band('Shaft','wall',p,min(92.84,e-1.74),e-1.22,inner,nr,8,ph)
 b.cyl('Cornice','trim',p,e-1.22,e-.88,nr+.14,nr+.52,8,ph)
 parapet(b,p,nr+.39,e-.88,e-.63,ph,12,.38)
 polygon_roof(b,p,e-.88,T,r+.015,8,ph,'straight',spike=.65)
 if not b.grey:
  rr=r*cos(pi/8)
  for j in range(8):
   a=ang+j*pi/4;u,t=plane(a)
   for i in [1,2,3,4,5]:
    f=i*.145;rad=rr*(1-f)
    p1=xyz(p+u*rad+t*.27*rad,e-.88+(h+.23)*f)
    p2=xyz(p+u*rad-t*.23*rad,e-.88+(h+.23)*f)
    h1=xyz(p+u*(rad*.81),e-.88+(h+.23)*(f+.115))
    b.rod('DormerTrims','trim',p1,h1,.048);b.rod('DormerTrims','trim',p2,h1,.048)
def cupola(b,q,large=False):
 x,y,T,h,D=q;p=np.array([x,y]);r=D/2-.28;N=16 if large else 12;face=pi/2;ph=face-pi/N
 e=T-h;bottom=39 if large else 46;deck=53.3 if large else 61.62
 foot(b,p,r,bottom,deck,N,ph,.43)
 rows=[]
 if large:
  for z in [55,62.4,69.8,77.2,84.6]:
   rows.append((z,z+6.15,1.63,z+1.,z+4.41,1.05,.43,2,dict(deco=2,splay=.095,glass='mixed',use=lambda j,z=z:j%2==0 or z>81.)))
 else:
  for z in [61.76,66.46]:
   rows.append((z,z+4.38,1.56,z+.62,z+2.96,.99,.37,2,dict(deco=2,splay=.088,glass='mixed')))
 towerwall(b,p,r,r-1.34,N,face,deck,e-.49,rows)
 for lo,*_ in rows:b.band('Cords','trim',p,lo+.35,lo+.58,r-.02,r+.15,N,ph,True)
 b.cyl('Table','trim',p,e-.49,e-.17,r+.03,r+.27,N=N,phi=ph)
 b.cyl('Table','wall',p,e-.17,e,r+.18,r+.18,N=N,phi=ph)
 brackets(b,p,r-.11,e-.49,.33,32,face,.68,.31)
 dome(b,p,e,T,r+.081,N*2,ph,spike=1.11 if large else 1.27)
 for j in range(N):
  a=face+2*pi*j/N;u,t=plane(a);c=p+u*(r+.11)*cos(pi/N)
  b.block('CrownPosts','trim',c,e,e+.52,.28,.36,a,True)
  b.rod('CrownPosts','trim',xyz(c,e+.52),xyz(c,e+1.32),.22,.018,n=5)
def cone(b,q,tag):
 x,y,T,h,D=q;p=np.array([x,y]);A=D/2;r=A-.28
 N=12 if tag=='range' else 10 if tag=='mid' else 8;face=pi/2;ph=face-pi/N;e=T-h
 deck={'range':67.,'mid':71.75,'small':68.1}[tag]
 foot(b,p,r,{'range':54.,'mid':53.,'small':57.}[tag],deck,N,ph)
 rows=[]
 if tag!='small':
  for z in (np.arange(deck+1,e-4.6,6.15) if tag=='range' else [deck+1,deck+5.83]):
   rows.append((z,z+4.23,1.12,z+.44,z+2.87,.90,.70,2,dict(deco=2,glass='mixed',splay=.07)))
 towerwall(b,p,r,r-1.08,N,face,deck,e-.34,rows)
 if tag=='range':
  for z in [76.75,82.9,89.01,95.23]:b.band('Cords','trim',p,z,z+.19,r-.03,r+.17,N,ph,True)
 b.cyl('Table','trim',p,e-.34,e,r,A-.03,N,ph)
 brackets(b,p,r-.14,e-.32,.38,N*2,ph,.69,.30)
 polygon_roof(b,p,e,T,A,N if tag!='range' else 8,ph,'sweep' if tag!='mid' else 'straight',spike=.58)
def north(p,b,mode='full'):
 head(b.select('S04'),p['S04'])
 flank(b.select('S05'),p['S05'])
 flank(b.select('Flanker'),p['flanker'],True)
 belvedere(b.select('S06'),p['S06'])
 if mode=='west':return
 bell(b.select('Chimes'),p['left'])
 for name in ['mid','range','small']:cone(b.select(name.capitalize()),p[name],name)
 cupola(b.select('Observatory'),p['eastDome'],True)
 cupola(b.select('Rotunda'),p['dome'])
