"""Long vaulted crossing from the oriel to the rotunda. The outer lights
come from the measured line of pairs, its direction fixes the run of the bridge."""
from court3 import *
from space3 import read,A
from mason3 import *
import numpy as np
calc=read(A/'tenth/night-link.json')['all']
x,dx,y,dy,L=calc['parameters'];u=unit([dx,dy]);t=np.array([u[1],-u[0]])
phi=atan2(t[1],t[0]);pitch=hypot(dx,dy);half=1.79;floor=70.49
def at(i,side=0):return np.array([x+i*dx,y+i*dy])+t*(side-1.901)
def lights10():return np.array([xyz(at(i,1.901),L)for i in range(-2,12)])
def lantern(b,c,t,phi,h,zlow,mat='light'):
 if b.grey:return
 # In the stone reveal. Vertical suspension and open cage.
 b.rod('Hanger','iron',xyz(c,h+.23),xyz(c,zlow),.022,n=5)
 b.axial('Cage','metal',c,[(h-.35,.044),(h-.233,.143),(h-.194,.159),(h-.151,.151)],6,phi,False,True)
 b.axial('Lamp',mat,c,[(h-.168,.124),(h+.122,.173)],6,phi,False,True)
 b.axial('Cage','metal',c,[(h+.115,.197),(h+.169,.197),(h+.305,.035)],6,phi,False,True)
 for d in ringpoints(6,1,phi):b.rod('Cage','iron',xyz(c+d*.125,h-.17),xyz(c+d*.173,h+.131),.015,n=5)
def weather(b,c,z1,z2,depth,length,theta,name='Slate'):
 b.frieze(name,'slate',[(-depth/2,z1),(depth/2,z1),(.134,z2),(-.134,z2)],c,theta,-length/2,length/2)
 if b.grey:return
 v,j=plane(theta)
 for s in [-1,1]:
  a=c+depth*.5*j*s;delta=-j*depth*.5*s
  b.rod('Gutter','lead',xyz(a-.50*length*v,z1+.045),xyz(a+.50*length*v,z1+.045),.085,n=6)
  for i in range(1,10):
   d0=a+delta*i*.10;h=z1+(z2-z1)*i*.1+.067
   b.rod('Rows','slateSmoked',xyz(d0-.50*length*v,h),xyz(d0+.50*length*v,h),.035,n=5)
 b.rod('Ridge','lead',xyz(c-.50*length*v,z2),xyz(c+.50*length*v,z2),.169,n=7)
def corridor(b):
 # Ends rest on the original rotunda and on the landing pier. Avoid all supports across the stair.
 a,c=at(-3.803),at(11.89)
 intervals=[-3.803,.78,5.215,11.89]
 for i,j in zip(intervals,intervals[1:]):
  vault(b,at(i),at(j),70.22,48.1,2*half,1,.88 if j<6 else .913,2.819 if j<6 else 3.17)
 belt(b,a,c,70.22,70.38,2*half+.213)
 spanwall(b,a,c,70.38,floor,2*half+.095,'stone','Deck')
 for i in range(-3,12):
  pt=at(i)
  for j in (0,1):
   sg=1 if not j else -1
   if j==1 and i==0:
    # Side entrance with the original width clear.
    for side in [-1,1]:
     b.block('Arch','wall',pt-half*t+u*1.54*side,floor,74.37,.62,.43,phi)
    b.block('Lintel','wall',pt-half*t,73.74,74.37,.637,pitch,phi)
   else:
    portal(b,'Arch',pt,phi+j*pi,half-.526,half,pitch/2,pitch/2,floor,74.37,floor+.675,72.768,1.143,2.734,shape=.213,glass=None,ns=12,relief=.12,deco=2)
    for side in [-1,1]:
     post=pt+sg*t*(half+.043)+side*u*1.39
     b.rod('Column','trim',xyz(post,floor+.68),xyz(post,72.768),.082,n=8)
     b.block('Capital','coping',post,72.66,72.786,.233,.235,phi,True)
    if not b.grey:
     lamppt=pt+sg*t*1.901
     lantern(b,lamppt,t,phi,L,74.247)
     b.rod('Hanger','metal',xyz(lamppt,74.143),xyz(pt+sg*t*1.68,74.143),.034,n=5)
  for sg in [-1.,1.]:
   point0=pt+u*.5*pitch+t*sg*1.77
   b.block('Pilaster','wall',point0,70.28,74.41,.48,.405,phi,True)
   b.block('Pilaster','trim',point0,73.84,74.30,.58,.56,phi,True,top=(1.19,1.19))
 for i,j in [(-3.803,-3.5),(11.5,11.89)]:
  for sg in [-1.,1.]:spanwall(b,at(i,sg*1.509),at(j,sg*1.509),floor,74.37,.562)
 belt(b,a,c,74.37,74.551,2*half+.307)
 weather(b,(a+c)*.5,74.551,76.091,2*half+.44,pitch*15.693,phi+pi/2)
 # Narrow east return to the middle turret. The final bay doubles as the turning landing.
 p0=at(0,-1.19);p1=p0-t*6.94;w1=3.62
 spanwall(b,p0,p1,70.13,floor-.12,w1,'wall','Return')
 spanwall(b,p0-t*.66,p1,floor-.12,floor,w1,'stone','Deck')
 spanwall(b,p1+t*(w1-.11),p1,50.,70.13,w1,'dark','Buttress')
 for s in [-1.,1.]:
  v=p0+u*s*1.628-t*3.61
  spanwall(b,v-t*3.31,v+t*3.31,floor,floor+.787,.353,'wall','HalfWall')
  belt(b,v-t*3.31,v+t*3.31,floor+.787,floor+.974,.435,'coping')
  for k in [-2.844,0.,2.844]:b.block('Stanchion','trim',v+t*k,floor+.974,74.37,.381,.386,phi)
 spanwall(b,p1+u*1.625,p1-u*1.625,floor,floor+.923,.377,'wall','HalfWall')
 belt(b,p0,p1,74.37,74.55,w1+.144)
 weather(b,(p0+p1)*.5,74.55,75.97,w1+.42,6.942,phi)
def passage(grey=False):
 b=Store(grey);b.select('LampGallery')
 corridor(b)
 return b
def paths():
 a=np.array([xyz(at(q),floor) for q in np.linspace(-3.06,11.34,280)])
 b=np.array([xyz(at(0,-q),floor) for q in np.linspace(0.,7.02,41)])
 return {'north_gallery':a,'turning_bay':b}
