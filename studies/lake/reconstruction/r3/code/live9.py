"""Remedy the exposed lookout footing and both rear lights revealed by opening the inlet in revision 8."""
import live8, bench8
from live8 import *
def support9(base):
 def motion(k,v,grey,m):
  w,sel,ren=base(k,v,grey,m)
  if k in ('West_N02_Buttress','West_N02_Foot'):
   w=w.copy();w[w[:,2]<7.4,2]=-3.46
  if k in ('West_N02_Bays','West_N02_Return'):
   w=w.copy();w[w[:,2]<9.,2]=4.39
  if k=='TER_MainCliffCampus':
   w=w.copy();x,y,z=w.T
   q=ease(-126.45,-123.,x)*ease(-105.,-110.5,x)*ease(35.25,39.9,y)*ease(56.,50.,y)*ease(1.,6.,z)
   z-=q*np.maximum(z-(12.21+.22*irregular(x,y)),0.)
  return w,sel,ren
 return motion
def build9(m):
 f,add=bench8.build8(m);return support9(f),add
def run9(n):
 live8.build8=build9
 live8.sets8.update(Ridge9=('west','e9'),Quay9=('arcade','f9'))
 live8.packet8(n)
if __name__=='__main__':
 for name in sys.argv[1:]:run9(name)
