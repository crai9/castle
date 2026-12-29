"""Roll the south-eastern headland out of the old zero-height buffer beyond the protected sunken lawn."""
import numpy as np
def feather(a,b,t):
 z=np.clip((t-a)/(b-a),0.,1.)
 return z*z*(3.-2.*z)
def eastbank(k,v):
 if k!='TER_MainCliffCampus':return v
 x,y,z=v.T
 sel=(x>43.)&(x<186.)&(y>-208.)&(y<-44.)&(z>-7.)
 q=v.copy();x,y,z=q[sel].T
 a=feather(43.,89.,x)*feather(186.,141.,x)*feather(-205.,-171.,y)*feather(-44.,-91.,y)*feather(-7.,-2.,z)
 foot=np.interp(x,[43,62,96,127,173],[-184.,-190.,-192.,-202.,-209.])
 a*=feather(foot-4.,foot+27.,y)
 h=3.09+feather(-198.,-99.,y)*12.32+2.81*np.cos(.116*x+.042*y)+2.1*np.sin(.117*y-.023*x)+1.7*np.sin(.213*x+.149*y)
 h+=.57*np.cos(.33*x-.28*y)
 q[sel,2]+=a*np.maximum(.05,h-z)
 return q
