"""Joint-controlled outcrops at the west foot, the middle bench and the south fan."""
import numpy as np
from survey import *
rock='TER_L2e_Bedding'
def sheets(k,top):
 # X,Y root, along, across, height, dip direction in plan, subsidiary slabs
 groups=[
 (-154,-18,7,4,5,.6,7),(-152,6,8,4,7,.92,6),(-160,42,6,4,4,.6,5),
 (-140,-37,10,6,9,.92,11),(-131,-53,6,4,6,.45,7),
 (-123,-61,7,3,4,.4,6),(-115,-73,5,3,4,.48,5),
 (-122,-96,7,3,3,.65,5),(-117,-103,5,2,2,.42,4),
 (-109,-114,7,3,2.5,.2,4),(-101,-127,5,3,2,.63,4),(-92,-138,4,2,1.9,.2,3),
 (-87,-150,5,3,1.6,.12,4),(-82,-161,5,2,2.2,.3,4),
 (-128,-34,10,6,11,.55,10),(-121,-14,10,5,8,.6,6),
 (-107,-43,12,6,10,.63,11),(-98,-57,8,4,5,.32,8),
 (-86,-71,9,4,4,.2,7),(-76,-108,9,5,4,.6,5),
 (-100,18,10,5,10,.6,8),(-90,6,10,7,13,.89,9),(-79,-9,9,6,13,.58,9),
 (-73,-25,7,5,9,.62,6),(-87,27,9,6,11,.49,7)]
 if k in ('V','W'):
  # Bedrock follows longer runs of the bank. The bare sheet is interrupted by
  # clefts where the strata dip through the water plane.
  groups+= [
   (-175.1,-40,4.5,2.3,1.0,.3,12),(-170,-44,3.8,2.4,1.55,.65,12),(-164,-44.7,5.3,2.7,1.9,.46,14),
   (-158,-47,3.3,2.2,1.3,.77,9),(-153.5,-49.6,4.1,1.9,1.2,.23,9),
   (-162,-36,6,3.4,2,.62,9),(-153,-31,6,3.3,3.4,.51,10),
   (-164,31,5,3,3,.73,7),(-177,90,4,2,3,.6,6),
   (-271,125,5,2.6,2.4,-.63,8),(-268.5,150,7,4.2,3.7,-.92,13),
   (-264,161,4.8,3.8,2.4,-.61,11),(-260,228,6,2.9,1.45,-.45,8),
   (-249,243,6.7,2.8,2.1,-.39,16),(-251.5,253,4.6,2.8,1.6,-.12,6),
   (-233,339,7,4,3.3,-.72,7),(-223,368,4,2,1.6,-.13,8),
   (-183,158,7,4,3.5,.6,10),(-186,218,6,3,1.9,.33,6),(-191,268,4.5,2.8,2.4,.87,12),
   (-190,428,4,2,1,.56,5)]
 rng=np.random.default_rng(23057);verts=[];faces=[];roots=[]
 for j,(x,y,L,B,H,az,N) in enumerate(groups):
  for i in range(N):
   r=rng.uniform
   u,v=r(-.95,.94),r(-1.1,1.1)
   if i==0:u=v=0
   length=L*(1 if not i else r(.19,.65))
   width=B*(1 if not i else r(.25,.81))
   px=x+L*u*np.cos(az)-B*v*np.sin(az);py=y+L*u*np.sin(az)+B*v*np.cos(az)
   h=top(px,py)
   scale={'S':.54,'T':1.06,'U':.92,'V':.92,'W':.92}[k]
   if h<.03 or h>46 or px> -64:continue
   height=H*scale*(1 if not i else r(.28,.91))*(1-.25*abs(u))
   angle=az+r(-.24,.24);c=np.cos(angle);s=np.sin(angle)
   # Shared bedding planes, asymmetric shoulders and recessed joint faces.
   if j>=25 and i>0:
    height*=r(.42,1.4)
    length*=r(.63,1.27)
   t=np.arange(11)*np.pi*2/11+r(-.11,.11,11)
   amp=r(.81,1.12,11)
   A=np.sign(np.cos(t))*abs(np.cos(t))**.63*amp*length
   B0=np.sign(np.sin(t))*abs(np.sin(t))**.71*amp*width
   dx=A*c-B0*s;dy=A*s+B0*c
   dip=r(.08,.25);tilt=r(-.16,.08);shear=r(.05,.27)
   if j in [20,21,22,24]:continue
   if j in [16,17,18,23]:
    if h>9:continue
    height=min(height,max(.25,9.2-h))
   if j==7 and px< -121:continue
   # Plunge the foot behind the local grade, including the downhill edge.
   floor=min(h-max(height*.86,1.5),min(top(px+1.16*u,py+1.16*v) for u,v in zip(dx,dy))-.55)
   base=len(verts)
   for ring,(factor,elev) in enumerate([(1.01,-.84),(1,.22),(.89,.74),(.69,.94),(.40,1.)]):
    rad=factor*r(.93,1.06,11)
    z=h+height*(elev+(dip*A/length+tilt*B0/width)*rad+r(-.038,.038,11))
    if ring==0:z[:]=floor
    xx=px+dx*rad+length*shear*elev;yy=py+dy*rad+width*.16*elev
    verts.extend(zip(xx,yy,z))
    if ring:
     for m in range(11):
      p=base+(ring-1)*11+m;q=base+(ring-1)*11+(m+1)%11
      faces.extend([(p,q,q+11),(p,q+11,p+11)])
   for m in range(11):
    p=base+m;q=base+(m+1)%11
    faces.extend([(base+55,q,p),(base+56,p+44,q+44)])
   verts.extend([(px,py,floor),(px+length*shear,py+width*.16,h+height*1.02)])
   roots.append([j,px,py,h,height])
 if k=='W':
  # A few resistant west beds stand proud, the other tips plunge into the channel.
  # Apply an affine dip to each complete sheet after forming the V blocks.
  # The foot stays beneath the soil. Leave V's castle-side interpretation fixed.
  v=np.array(verts).reshape(-1,57,3)
  for block,(j,x,y,h,height) in zip(v,roots):
   if j<34:continue
   scale,drop,dip,run={34:(.74,.45,.26,.04),35:(.86,.14,.18,-.07),
     36:(.56,.34,.25,.1),37:(.48,.81,.28,-.09),38:(.43,.75,.27,.09),
     39:(.71,.22,.08,.06),40:(.64,.12,.20,.09),41:(.34,.37,.31,-.07),
     42:(.91,.13,.17,.12),43:(.32,.76,.14,-.04),44:(.52,.48,.26,.07),45:(.37,.57,.21,-.06)}[j]
   side=1 if x<-206 else -1
   block[:,0]=x+(block[:,0]-x)*(.5+.47*scale)
   z=block[:,2]
   z[:]=h+(z-h)*scale-drop-dip*side*(block[:,0]-x)+run*(block[:,1]-y)
   # Finish below the channel bed even where the inshore edge rotates up.
   z[:11]-=4.8
   z[55]-=4.8
  verts=v.reshape(-1,3)
  roots=[[j,x,y,h,round(b[56,2]-h,4)] for b,(j,x,y,h,_) in zip(v,roots)]
 return np.array(verts),np.array(faces),roots
