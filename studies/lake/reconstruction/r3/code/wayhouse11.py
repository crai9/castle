"""South gable from both lake plates. Close the gap west of the belfry with an inhabited range.
The through passage, stair and room above are open volumes in each construction."""
from mason3 import *
from roof10 import flue
X=45.61;L=40.86;E=50.36;S=-8.16;N=8.76;Y=-3.617
Z0=64.;floor=Z0+24*.18;spring=72.91;ridge=77.42
t=.618;run=.311;sy=4.99;ey=sy-24*run;tx=E-t-1.02
def routes():
 # Straight reaches ensure probe samples on real treads, not the noses between risers.
 p=lambda a,b,count=65:np.linspace(a,b,count)
 q=lambda pts,w:dict(points=pts,width=w)
 stair=np.array([[tx,sy+.13,64.]]+[[tx,sy-(i+.5)*run,Z0+(i+1)*.18]for i in range(24)]+[[tx,ey-.132,floor]])
 return dict(
  south_entry=q(p([X,10.61,64.],[X,-6.43,64.],121),1.126),
  watch_sill=q(p([35.67,Y,64.],[X,Y,64.],96),.874),
  side_hall=q(p([X,6.23,64.],[tx,6.23,64.]),.774),
  stair_foot=q(p([tx,6.23,64.],[tx,sy+.08,64.],23),.757),
  inside_stair=q(stair,.756),
  stair_head=q(p([tx,ey-.108,floor],[tx,-6.26,floor],41),.779),
  solar_entry=q(p([tx,-5.16,floor],[X,-5.16,floor],52),.77),
  solar=q(p([X,-6.24,floor],[X,7.144,floor],93),1.33))
def work(b):
 b.select('SouthRange')
 def plate(k,m,x0,x1,y0,y1,z,h,decor=False):
  b.block(k,m,[(x0+x1)/2,(y0+y1)/2],z,h,x1-x0,y1-y0,0,decor)
 # Steps on mass foundation. Solid shoulders meet the existing plateau without covering its upper surface.
 plate('Bearing','dark',L-.03,E+.03,S-.038,N-.02,35.01,62.74)
 plate('Scarp','wall',L-.09,E+.09,S-.105,N,62.74,63.63)
 plate('Course','trim',L-.162,E+.16,S-.209,N,63.63,64.)
 plate('Sill','stone',38.736,L-.16,Y-1.425,Y+1.425,63.584,64.)
 for y in [Y-1.366,Y+1.366]:
  plate('Sill','dark',38.87,L,y-.19,y+.19,50.,63.584)
  plate('Sill','trim',38.829,L,y-.15,y+.15,64.,64.981)
  plate('SillCap','coping',38.829,L,y-.18,y+.18,64.981,65.066,True)
 # Lower passage with a western door, an opening to the court and two tall facing windows.
 plate('Wall','wall',E-t,E,S+t,N-t,64.,floor)
 for low,high in [(S+t,Y-1.24),(Y+1.24,N-t)]:
  plate('Wall','wall',L,L+t,low,high,64.,floor)
 plate('Lintel','trim',L,L+t,Y-1.24,Y+1.24,67.073,floor)
 for k in [-1,1]:
  a,c=(L,X-1.386) if k==-1 else (X+1.386,E)
  plate('Wall','wall',a,c,N-t,N,64.,floor)
  i,j=(L,X)if k==-1 else(X,E)
  portal(b,'Wall',[(i+j)/2,S+t],-pi/2,0.,t,(j-i)/2,(j-i)/2,64.,floor,64.87,66.953,.87,2.1,shape=.495,glass='leaded',deco=2,ns=10,windows=2,splay=.081)
  plate('Jamb','trim',X+k*1.47-.129,X+k*1.47+.129,N-.369,N+.173,64.,67.23,True)
 plate('Lintel','trim',X-1.386,X+1.386,N-t,N,67.20,floor)
 plate('Lintel','coping',X-1.799,X+1.799,N-.1,N+.25,67.201,67.385,True)
 # A cut-out, stringers, treads, banisters, and a guard around the upper opening.
 xi=tx-1.017
 plate('SolarFloor','stone',L+t,xi,S+t,N-t,floor-.263,floor)
 for a,c in [(S+t,ey),(sy,N-t)]:
  plate('SolarFloor','stone',xi,E-t,a,c,floor-.263,floor)
 for i in range(24):
  a=sy-(i+1)*run;level=Z0+(i+1)*.18
  plate('Stair','stone',xi,E-t,a,a+run,max(64.,level-.529),level)
  plate('Nose','trim',xi,E-t,a+run-.025,a+run+.022,level-.048,level-.002,True)
  if i%2==1:b.block('Rail','iron',[xi+.047,a+.082],level-.026,level+.91,.061,.063,0,True)
 for xx in [xi+.066,E-t-.066]:
  b.frieze('Stringer','wood',[(ey,floor-.27),(sy,64.001),(sy,63.76),(ey,floor-.549)],[xx,0],0,-.07,.07)
 b.rod('Handrail','oak',[xi+.047,sy,64.91],[xi+.047,ey,floor+.91],.064,n=9)
 b.rod('Handrail','oak',[E-t-.067,sy,64.91],[E-t-.067,ey,floor+.91],.053,n=9)
 for xx in [xi-.059, E-t-.087]:
  for yy in [ey-.051,sy+.076]:
   b.block('Newel','wood',[xx,yy],floor-.089,floor+1.13,.147,.151)
 plate('Guard','trim',xi-.146,xi,ey,sy+.062,floor,floor+1.021)
 plate('Guard','trim',xi,E-t,sy,sy+.176,floor,floor+1.021)
 # Pairs of narrow lancets on the returns and a triple window facing the lower lake.
 for sign in (-1,1):
  a=-pi/2*sign;dy=S+t if sign>0 else N-t
  for j in [-1,0,1]:
   q=[X+j*(E-L)/3,dy]
   portal(b,'Solar',q,a,0,t,(E-L)/6,(E-L)/6,floor,spring,floor+.647,71.58,.73,1.706,shape=.31,glass='warm' if j!=0 and sign==1 else 'leaded',deco=2,ns=12,windows=2,splay=.104)
  dx=L+t if sign>0 else E-t;a=pi if sign>0 else 0
  for j in range(5):
   pitch=(N-S-2*t)/5
   q=[dx,S+t+(j+.5)*pitch]
   portal(b,'Solar',q,a,0.,t,pitch/2,pitch/2,floor,spring,floor+.422,71.19,1.17,1.591,shape=.398,glass='leaded' if (j==1 or sign==-1)else 'warm',deco=2,windows=2,ns=12,splay=.084)
   if b.grey:continue
   p=np.array(q)-sign*np.array([t+.16,0.])
   b.block('Console','trim',p,72.409,72.942,.413,.472,0,True,(1.325,1.32))
   b.cyl('Lantern','warm',p-[sign*.215,0],72.487,72.828,.117,N=8,decor=True)
   b.cyl('Lantern','lead',p-[sign*.215,0],72.828,72.928,.156,.057,N=8,decor=True)
  for z in [68.259,72.80]:
   plate('Course','trim',dx-sign*t-.144,dx-sign*t+.144,S-.15,N+.15,z-.162,z,True)
   plate('Course','trim',L-.15,E+.15,dy-sign*t-.144,dy-sign*t+.144,z-.162,z,True)
  # Gable coping and a small rose. The bosses are set into the gable, with radial joints.
  a=-pi/2*sign;mid=np.array([X,dy]);u,tan=plane(a)
  b.frieze('Gable','wall',[(-4.75,spring),(4.75,spring),(0,ridge-.148)],mid,a,0.,t)
  for side in [-1,1]:
   p=mid+u*(t+.107);d=p+tan*4.886*side
   b.rod('Verge','trim',xyz(p,ridge-.006),xyz(d,spring-.131),.151,n=8)
   b.block('Quoin','trim',mid+u*(t-.013)+tan*4.55*side,64.,spring,.431,.47,a,True)
  if b.grey:continue
  for j in range(20):
   th=np.linspace(j*pi/10,(j+1)*pi/10,2)
   def arc(s):return np.column_stack((s*np.cos(th),74.67+s*np.sin(th)))
   b.frieze('Rose','trim',np.vstack([arc(.67),arc(.908)[::-1]]),mid,a,t-.01,t+.122,True)
  b.rod('Rose','recess',xyz(mid+u*(t-.009),74.67),xyz(mid+u*(t+.039),74.67),.68,n=20)
  for j in range(6):
   aa=j*pi/3;pt=mid+u*(t+.063)
   b.rod('Rose','trim',xyz(pt,74.67),xyz(pt+tan*.679*cos(aa),74.67+.679*sin(aa)),.056,.084,n=7)
  b.rod('Rose','coping',xyz(mid+u*(t+.03),74.67),xyz(mid+u*(t+.207),74.67),.183,n=9)
 # The chimney is embedded in the roof on both sides of the ridge.
 m=np.array([X,(N+S)*.5]);h=(N-S)/2+.23
 for side in [-1.,1.]:
  b.frieze('Roof','slate',[(side*4.96,spring-.235),(side*4.96,spring-.059),(0,ridge),(0,ridge-.176)],m,pi/2,-h,h)
 b.rod('Ridge','lead',[X,S-.255,ridge],[X,N+.255,ridge],.108,n=9)
 flue(b,[X-.516,-3.154],ridge+.194,1.04,3,angle=0)
 b.rod('Spike','iron',[X,S-.113,ridge-.39],[X,S-.113,ridge+.559],.082,.048,n=8)
 b.cyl('Spike','coping',[X,S-.113],ridge+.247,ridge+.423,.145,N=8,decor=True)
 return b
