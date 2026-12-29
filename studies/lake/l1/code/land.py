"""L1 proposals. Work on the accepted grid nodes in metres. Keep the hidden skirts."""
import numpy as np
from numpy import sin,cos
def ramp(a,b,t):
 u=np.clip((t-a)/(b-a),0.,1.)
 return u*u*(3-2*u)
LEVEL={'A':-1.,'B':-.50}
def profile(x,y,k):
 # Coordinates are station knots, not surveyed limits. B brings the foot west, A cuts inland.
 X=np.interp(y,[-211,-180,-155,-140,-121,-102,-86,-72,-57,-40,-24,0,30,65,90,130],
 [-85,-81,-82,-83,-86,-89,-96,-93,-98,-105,-117,-127,-134,-138,-146,-164] if k=='A' else
 [-90,-80,-84,-105,-119,-127,-125,-131,-134,-137,-140,-142,-144,-147,-151,-163])
 d=x-X+2.1*sin(.18*y+.03*x)+.9*cos(.43*y-.12*x)+.45*sin(.89*x)
 # Skerries, two breaks of slope and a ledge. Relief fades at the contact with old land.
 rough=1.6*sin(.28*x+.15*y)+1.2*cos(.54*x-.35*y)+.78*sin(.77*y+.41*x)+.65*sin(1.16*x-.33*y)
 u=d+rough*ramp(-2,8,d)
 if k=='A':
  z=np.interp(u,[-16,-4,0,5,10,20,25,39,56,75],[-7,-3,-1,1.7,3,4,11,13,24,34])
 else:
  z=np.interp(u,[-15,-3,0,3,8,13,19,27,32,40,54,70],[-9,-3,-.5,4,5,12,14,15,22,24,34,44])
 amp=.28+.72*ramp(-143,-30,y)
 return LEVEL[k]+(z-LEVEL[k])*np.where(z<LEVEL[k],1,amp)+rough*ramp(1,12,u)*.84
def shape(name,v,k):
 if k in ("C","D"):return channel(name,v)
 v=v.copy()
 if name=='TER_MainCliffCampus':
  top=v[:193*181]; x,y,z=top.T
  assert x[0]==-148 and y[0]==-210 and np.all(z>-14)
  w=ramp(-66,-84,x)*ramp(104,70,y)*ramp(-210,-187,y)*ramp(43,19,z)
  # Retain the garden grove supports. Fade across both the northern and southern edges.
  w*=1-ramp(15,23,y)*ramp(-109,-102,x)
  q=profile(x,y,k)
  cap=np.maximum(z,q)
  z+=w*(np.where(q<LEVEL[k]+.5,q,cap)-z)
 elif name=='TER_DistantValley':
  top=v[:91*73];x,y,z=top.T
  assert x[0]==-520 and y[0]==-380 and np.all(z>-26)
  # Keep every cell which can host existing woodland, including all adjacent vertices.
  g=z.reshape(73,91); high=np.pad(g>=13,1,mode='edge')
  roots=np.logical_or.reduce([high[j:j+73,i:i+91] for i in range(3) for j in range(3)]).ravel()
  w=ramp(-57,-84,x)*ramp(-388,-326,x)*ramp(-360,-293,y)*ramp(173,94,y)*(~roots)
  bed=-7.0+1.1*sin(.031*x+.048*y)+cos(.069*x-.046*y)
  if k=='A':bed+=2.75*cos(.019*x+.012*y)
  else:bed-=3.4
  # Return to grade at both banks. The valley runs under the existing campus slab.
  seat=ramp(-183,-148,x)*ramp(-120,-70,y)
  bed=bed*(1-seat)+seat*profile(x,y,k)
  z+=w*(bed-z)
 return v


LEVEL['C']=LEVEL['D']=-.18
def channel(name,v):
 v=v.copy();main=name=='TER_MainCliffCampus'
 t=v[:193*181 if main else 91*73];x,y,z=t.T
 shore=np.interp(y,[-240,-181,-159,-135,-117,-101,-79,-62,-37,-10,24,55,81,114,160],
 [-82,-75,-84,-105,-115,-127,-122,-128,-153,-161,-158,-170,-178,-177,-180])
 noise=1.85*sin(.156*y-.08*x)+.78*cos(.29*x+.43*y)+.47*cos(.81*x-.76*y)
 d=x-shore+noise
 if main:
  # Reduce the near ridge, keep the old east drainage and rejoin below the upper terrace.
  p=d+.46*noise+1.85*cos(.26*x-.13*y)+.73*sin(.63*y)
  q=np.interp(p,[-17,-3,0,4,9,14,23,30,35,46,52,61,77],[-8,-2.2,-.18,2.6,4,9,10,12,17,18,22,24,34])
  q+=ramp(4,14,p)*(.60*noise+.56*sin(1.16*x+.54*y))
  q=np.where(q<0,q,q*(.22+.78*ramp(-127,-18,y)))
  q=np.minimum(q,7.4+21*ramp(-33,26,y)+5*ramp(-101,-128,x)+.38*noise)
  q*=1.-.44*ramp(-143,-148,x)*ramp(-15,35,y)
  a=ramp(-66,-90,x)*ramp(-210,-189,y)*ramp(104,73,y)*ramp(42,14,z)
  a*=1-ramp(14,22,y)*ramp(-112,-104,x)
  z+=a*(np.where(q<1,q,np.maximum(z,q))-z)
 else:
  # The valley bench is carried back to the original forest at the west and north.
  far=np.interp(y,[-350,-190,-128,-100,-76,-40,0,50,100,160],[-385,-320,-315,-311,-304,-285,-274,-262,-241,-211])
  bank=np.maximum(far-x+2*cos(y*.16),d)
  q=np.interp(bank,[-80,-35,-12,-4,0,8,18,36,54],[-10,-8,-5,-2,-.18,4.3,6.7,12,20])
  # Continue just inside the main slab, then tuck below its surface.
  q=np.where(x>-148,q-ramp(-148,-115,x)*37,q)
  q=np.maximum(q,-10.4)
  a=ramp(-375,-302,y)*ramp(159,122,y)*ramp(47,9,bank)*ramp(-98,-141,x)
  a=np.where(x>-148,ramp(-80,-140,x)*ramp(-375,-302,y)*ramp(-114,-185,y),a)
  z+=a*(q-z)
 return v
