"""Reversible numerical shell for recon4 U or T. No file access or registration.
append ops.append(partial(edit, option="seat")), pieces.append(build(grey, "seat")).
Options "front" (only GA/GR), "seat" (+ buried FP spring relief),
"cadence" (+ re-space the hidden arches), "turn" (+ shorten GA at the far shoulder), "peak" (only FP spring relief).
See ADDENDUM.md for the raw vertex filter and separate visibility limits.
"""
import numpy as np
from math import pi
from mason3 import Store,portal,arch
angle=np.deg2rad(-56.188)
B=np.array([[np.cos(angle),np.sin(angle),0],[-np.sin(angle),np.cos(angle),0],[0,0,1.]])
O=np.array([-17.25,106.73,0])
def local(p):return (np.asarray(p)-O)@B.T
def world(p):return np.asarray(p)@B+O
GA=('STUDY_Range_GardenArcade','STR_GardenArcade')
GR=('P3_GardenArcadeRear','STR_RearHighGardenReturn')
FP=('P3_HighFarPeak','STR_RearHighFarPeak')
TILES='STUDY_Slate_STUDY_Range_GardenArcade'
RAW=GA+GR+FP
MODES=('front','seat','turn','peak','cadence')
old=np.array([-.43,1.42,3.43,5.55,7.99,10.70,13.46,16.32,19.27,22.23,25.17,28.12,31.07,34.02,36.97,39.92,42.87])
xs=np.array([-.53,1.25,3.27,5.47,7.98,10.57,13.29,16.10,19.14,22.16,25.13,28.08,30.95,33.66,36.36,39.49,42.71])
edges=np.array([-2.65,4.45,11.97,19.62,27.28,34.94,42.6])
axes=(edges[:-1]+edges[1:])*.5
# Local stones. First two and final five are inferred behind the terminations.
stone=np.array([-1.81,-.46,1.02,2.56,4.05,5.68,7.34,9.07,10.86,12.65,14.64,16.61,18.61,20.67,22.70,24.85,26.91,28.85,30.80,32.71,34.53,36.26,37.91,39.40,40.75,42.02,43.35])
cap=np.array([91.95,91.93,91.88,91.83,91.77,91.71,91.65,91.62,91.59,91.59,91.57,91.59,91.59,91.59,91.59,91.62,91.68,91.74,91.83,91.88,91.94,91.97,91.97,91.97,91.97,91.97,91.97])
# Seventy-four measured dark slots map to 90 existing voussoir groups.
slots=[200,212,222,233,246,257,270,283,296,311,325,339,354,368,384,399,414,429,444,461,477,494,510,527,543,558,577,595,610,629,646,664,683,703,719,738,756,774,793,811,829,850,868,887,905,925,943,962,979,999,1018,1037,1058,1078,1093,1117,1130,1149,1165,1185,1206,1223,1241,1257,1269,1286,1306,1324,1342,1360,1374,1393,1410,1428]
def remap(x,start,end):return np.interp(x,start,end)
def tail(x,turn):
 return x if not turn else x-np.clip((x-34.94)/(44.-34.94),0,1)*1.46
def upper(x,turn):
 stations=xs.copy()
 if turn:stations[-2:]=[38.94,41.54]
 return remap(x,np.r_[-2.65,old,44],np.r_[-2.65,stations,tail(44,turn)])
def levels(u):
 x=np.clip((u-16.)/20.,-.79,1.)
 return (np.maximum(79.31,79.24+1.16*x*x-.10*x),82.628+.805*x*x+.045*x,
         83.132+.95*x*x-.121*x,86.986+.588*x*x-.006*x)
def window(u,z,turn):
 t=upper(u,turn)
 b,h,s,H=levels(t)
 knots=[(78.7,78.7),(79.32,b),(82.72,h),(83.37,s),(87.12,H),(89.45,89.45)]
 out=z.copy()
 for (a,l),(c,r) in zip(knots,knots[1:]):
  inside=(z>=a-.00002)&(z<=c+.00002)
  out=np.where(inside,l+(r-l)*(z-a)/(c-a),out)
 return t,out
def beyond(u):
 # Only the concealed last three lower spans. Hold the first four and last pier, the
 # dressed pier widths, the deck and all vertical levels. The short stop is a return.
 a=np.array([19.62,20.42,23.45,26.48,28.08,31.11,34.14,35.74,38.77,41.80,42.60])
 b=np.array([19.62,20.42,25.13,29.03,30.63,33.66,36.69,38.29,40.045,41.80,42.60])
 return np.where((u>a[0])&(u<a[-1]),np.interp(u,a,b),u)
def archfit(u,z,turn,cadence=False):
 # Preserve support stations, spring levels, balcony, walks, and both crowns' order.
 x=tail(u,turn);h=z.copy()
 for i,delta in enumerate([[(.06,.215),(-.275,-.245),(.28,-.235)],[(.30,.30),(-.17,-.43),(0.,0.)]]):
  z0,z1,z2=[(74.97,77.96,79.14),(67.70,70.65,71.64)][i]
  m=np.interp(z,[z0,z1,z2],[0.,1.,0.])
  m=m*m*(3.-2.*m)
  for j,(dx,dz)in enumerate(delta):
   weight=np.interp(u,[(-.56 if j==0 else edges[j]+.39),axes[j],edges[j+1]-.39],[0.,1.,0.])
   weight=weight*weight*(3.-2.*weight)*m
   x+=weight*dx;h+=weight*dz
 return (beyond(x)if cadence else x),h
def table(u,turn):
 # Slot centres measured at the nominal shadow band. Median filter the weak right-hand picks.
 q=(np.array(slots)-120.205123)/(17.25468848/.518333333)-2.65+.518333333/2
 q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
 c=np.r_[np.linspace(-2.39,q[0],6)[:-1],q,np.linspace(q[-1],43.74,12)[1:]]
 assert len(c)==90
 t=(np.arange(90)+.5)*46.65/90-2.65
 return tail(np.interp(u,np.r_[-2.73,t,44.],np.r_[-2.73,c,44.]),turn)
def indices(grey):
 # first upper block, bands, frieze, parapet, merlons, slope, left drum, right drum, total
 return (1560,4696,None,4704,4712,5144,5160,5544,5928) if grey else (18326,32246,32302,36982,36990,37422,37438,43918,50350)
def face(v,grey,turn,cadence=False):
 w=local(v);u,n,z=w.T.copy();keep=np.ones(len(v),bool)
 base,rail,slot,bed,mer,roof,left,right,total=indices(grey)
 assert len(v)==total and abs(z[base+4]-89.68)<.001 and abs(z[mer]-91.12)<.001
 assert abs(z[left]-56.)<.001 and abs(z[right]-56.)<.001
 w[:left,0]=tail(u[:left],turn)
 sel=slice(0,base)
 w[sel,0],w[sel,2]=archfit(u[sel],z[sel],turn,cadence)
 # The original upper block becomes the backing wall. Add the return and level floors separately.
 sel=slice(base,base+8)
 w[sel,1]=np.where(n[sel]>1,.615,n[sel])
 sel=slice(base+8,rail)
 w[sel,0],w[sel,2]=window(u[sel],z[sel],turn)
 if not grey:
  # Replace only the original flat intermediate string with a course following the measured sills.
  keep[rail+16:rail+24]=False
  w[rail+8:rail+32,1]=np.minimum(.54,n[rail+8:rail+32])
  sel=slice(slot,bed)
  w[sel,0]=table(u[sel],turn)
 # All old copings and merlons stay bonded. Lower the common bed slightly.
 stop=bed if grey else slot
 assert abs(z[stop-8]-91.02)<.001
 w[stop-8:stop,2]-=.11
 w[bed:mer,2]=np.where(z[bed:mer]>90.,90.962,z[bed:mer])
 for i in range(27):
  sel=slice(mer+16*i,mer+16*i+16)
  centre=-2.65+(i+.5)*46.65/27.
  w[sel,0]=tail(stone[i]+(u[sel]-centre)*np.clip(np.gradient(stone)[i]/1.70,.81,1.16),turn)
  w[sel,2]=np.interp(z[sel],[91.12,91.79,91.97],[90.992,cap[i]-.18,cap[i]])
 if turn:w[right:,0]-=1.46
 out=np.array(v,copy=True)
 sel=np.max(abs(w-local(v)),axis=1)>1e-5
 out[sel]=world(w[sel])
 return out,keep if not keep.all()else None
def relieve(v):
 # Corbel forward ABOVE the GA battlements again. Do not modify the roof, peak, rear or plinth.
 w=local(v);u,y,z=w.T.copy()
 assert abs(w[8,1]-.24)<.001 and abs(w[32,2]-93.808)<.001
 for i,r in zip((8,12,16,20,24,28,32),(3.80,3.80,3.64,3.55,3.55,1.33,-2.24)):
  w[i:i+2,1]=r
 w[28:32,2]=92.245
 if len(v)==330:
  for k,depth,rise in [(40,3.42,0),(48,1.14,92.245-89.914),(56,.18,0)]:
   for j in (k,k+4):w[j:j+2,1]=depth
   w[k:k+8,2]+=rise
 else:assert len(v)==175
 out=np.array(v,copy=True);sel=np.max(abs(w-local(v)),axis=1)>1e-5;out[sel]=world(w[sel])
 return out
def edit(key,v,grey=False,option='seat'):
 assert option in MODES
 if key==FP[int(grey)]and option!='front':return relieve(v),None,key
 if option=='peak':return v,None,key
 turn=option=='turn'
 if key==GA[int(grey)]:
  w,keep=face(v,grey,turn,option=="cadence");return w,keep,key
 if turn and key.startswith(TILES):
  w=local(v);w[:,0]=tail(w[:,0],True);return world(w).astype(v.dtype),None,key
 return v,None,key
# End bay on the original garden site. Two radial faces point towards the aerial camera.
P=np.array([40.619,.504]);D=3.657;PHI=np.deg2rad(-105.143)
def fac(q):return np.stack([np.cos(q),np.sin(q)],-1)
def bay(b):
 # Two visible faces, two splayed cheeks back to the masonry and a bonded lower shelf.
 ang=PHI+np.deg2rad([-22.5,22.5,67.5])
 def edge(r):return P+r/np.cos(np.pi/8)*fac(ang)
 def shelf(label,mat,profiles,dec=False):
  for j in (0,1):
   stack=[]
   for z,r in profiles:
    f=edge(r)[j:j+2];p=np.vstack((f,[[f[1,0],.36],[f[0,0],.36]]))
    stack.append(np.c_[p,np.full(4,z)])
   b.layers(label,mat,stack,decor=dec)
 # A two-faced bracket seat leans over the hidden sixth span, tied to the old drum.
 shelf('Brackets','wall',[(78.76,1.61),(79.41,2.30),(79.71,2.94),(79.89,3.12)])
 shelf('Brackets','trim',[(79.76,3.12),(79.88,3.23),(80.03,3.23),(80.12,3.12)],True)
 for k in (0,1):
  portal(b,'Lower',P,PHI+k*pi/4,2.80,3.13,3.13*np.tan(pi/8),2.8*np.tan(pi/8),79.84,83.32,80.36,82.23,.55,.98,shape=.4,glass='glass',windows=2,ns=10,deco=2,relief=.125,splay=.03)
 for k in [0,2]:
  x0=edge(3.13)[k];x1=edge(2.80)[k]
  shape=np.array([x0,x1,[x1[0],.39],[x0[0],.39]])
  b.layers('Cheek','wall',[np.c_[shape,np.full(4,z)]for z in (79.84,83.33)])
 shelf('Brackets','wall',[(83.30,3.16),(83.49,3.36),(83.78,3.73),(84.06,3.73),(84.19,3.645)])
 shelf('Belt','trim',[(83.77,3.74),(83.86,3.86),(84.01,3.86),(84.15,3.73)],True)
 shelf('Band','trim',[(87.78,3.66),(87.89,3.81),(88.04,3.81),(88.11,3.66)])
 shelf('Head','wall',[(91.12,3.63),(91.42,3.78),(91.96,3.78),(92.19,3.9)])
 shelf('Coping','coping',[(92.16,3.94),(92.31,3.94),(92.34,3.72)])
 # Shelves close the two ends internally, with continuous wall return behind both window pairs.
 e=edge(D);i=edge(D-.47)
 for q in [0,2]:
  x=np.array([e[q],i[q],[i[q,0],.39],[e[q,0],.39]])
  b.layers('Cheek','wall',[np.c_[x,np.full(4,z)]for z in (84.13,91.15)])
 for j in (0,1):
  ang0=PHI+j*pi/4
  for z,h,si,cr in [(84.13,87.97,85.137,87.367),(88.,91.17,88.472,90.608)]:
   portal(b,'Facet',P,ang0,D-.47,D,D*np.tan(pi/8),(D-.47)*np.tan(pi/8),z,h,si,cr-.55,.55,1.075,shape=.49,glass='glass',windows=2,ns=12,deco=2,relief=.13,splay=.03)
def build(grey,option='seat'):
 assert option in MODES and option!='peak'
 turn=option=='turn'
 b=Store(grey);b.tag=GA[int(grey)]+'_Chamber'
 def box(label,m,x1,x2,n1,n2,l,h,decor=False):b.block(label,m,[(x1+x2)/2,(n1+n2)/2],l,h,x2-x1,n2-n1,decor=decor)
 end=float(tail(44.,turn))
 box('Back','wall',-2.65,end,5.73,6.35,79.193,89.68)
 west=9.92 if option=="front" else .13
 box('West','wall',-2.65,west,.602,5.76,79.183,89.68)
 box('East','wall',37.1,end,.602,5.76,79.183,89.68)
 box('Floor','stone',west-.01,37.11,.608,5.74,82.87,83.13)
 box('Ceiling','wall',west-.01,37.11,.608,5.74,88.765,89.68)
 # The original z79.20 deck remains intact. Close its sill gap even in the layout.
 steps=np.linspace(-2.65,end,99)
 for x1,x2 in zip(steps,steps[1:]):
  for mid in [False,True]:
   if mid and grey:continue
   stack=[]
   for x in (x1,x2):
    btm,_,s,_=levels(x)
    if mid:n0,n1,z0,z1=-.26,.34,s-.11,s+.077
    else:n0,n1,z0,z1=(-.162 if not grey else 0.),.325,79.175,btm+.024
    stack.append([[x,n0,z0],[x,n1,z0],[x,n1,z1],[x,n0,z1]])
   b.layers('String' if mid else 'Seat','trim' if mid else 'wall',stack,decor=mid)
 # A core across the transverse return. Preserve the exposed 0.24 m reveal on the winter side.
 b.tag=GR[int(grey)]+'_Return'
 box('Bond','wall',14.10,19.36,9.65,10.19,56.01,99.64)
 b.tag=GA[int(grey)]+'_Bay'
 bay(b)
 if not grey:
  # The final visible upper light at x1414 is glazed next to the x1325 light.
  # It breaks the preceding alternation. Retain the existing carved surround.
  x=xs[14];_,_,si,hi=levels(x);h=hi-1.17
  panel=arch(1.18,si+.031,h,1.17,0.,16)
  b.layers('EndGlass','glass',[np.c_[panel[:,0]+x,np.full(len(panel),y),panel[:,1]]for y in (.219,.264)],decor=True)
  for dx in np.linspace(-.8,.8,5):
   box('Grid','trim',x+dx-.04,x+dx+.04,.068,.232,si+.006,h+.03,True)
  for z in np.linspace(si+.41,h,5):
   box('Grid','lead',x-1.185,x+1.185,.119,.225,z-.018,z+.018,True)
  for a in np.linspace(-3*pi/8,3*pi/8,7):
   b.rod('Grid','trim',[x,.118,h],[x+1.18*np.sin(a),.118,h+1.17*np.cos(a)],.034,n=6)
 # Rotate all local numerical parts once, retaining this Store's winding and material metadata.
 for key,items in b.data.items():b.data[key]=[(world(v),*rest)for v,*rest in items]
 return b
