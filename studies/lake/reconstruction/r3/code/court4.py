"""Reconcile overlapping eastern ranges with the two-storey oriel. Preserve original room cores."""
from belfry4 import *
from views4 import imaging
# P4 spine by original object. Leave all footprints, bases and roof pitches unchanged.
ZCUT={'Step':21.4,'BackRoof':16.8,'Middle':8.14,'RightLink':14.62,'Cross':4.91,'EndGable':7.24}
MIDS={'STR_RearMiddleRange':'Middle','STR_RearMiddleBackRange':'BackRoof','STR_RearMiddleStep':'Step','STR_RearMiddleCross':'Cross'}
# In the layout the return and its gable were joined in a single object Ember.
def cuts(k,v,grey):
 n=part(k)
 q=next((t for t in ZCUT if n=='P4_'+t or n=='P4_'+t+'Roof'),MIDS.get(n))
 if n=='STR_RearMiddleEastReturn':
  h=ZCUT['EndGable']+ease(110.,103.,v[:,1])*(ZCUT['RightLink']-ZCUT['EndGable'])
 elif q:h=ZCUT[q]
 else:return None
 w=v.copy()
 w[:,2]-=h*np.clip((v[:,2]-52.0)/(np.maximum(26.5,h+10)),0.,1.)
 return w
# General affine transform of all gallery faces, preserving the fitted surfaces of the slates.
# The break with the main hall is south of the first carved bay. Upper gallery foot at the P4 joint stays fixed.
def wing4(k,v,grey,d):
 n=part(k)
 if n not in ('STR_EastGothicWing','STUDY_Skyline_EastRange','STR_EastSpireTower','STR_EastConicalTower','STUDY_Skyline_EastLanterns'):return None
 a=np.ones(len(v))
 if n=='STUDY_Skyline_EastLanterns':a=v[:,0]>65
 if n in ('STR_EastGothicWing','STUDY_Skyline_EastRange'):
  a=(32.16-v[:,1])/(32.16+16.76)
  if k=='STR_EastGothicWing':a[:(76 if grey else 92)]=1
  elif k.startswith('STUDY_Slate_'):
   # split by original roof plane. Lower link 68.60..71.93, upper 73.6..76.92; main ridge 78.29..80.08
   if v[:,1].max() < -10.0 and v[:,2].max()>72.20:a[:]=1.
   elif 'Lead' in k or 'Ridge' in k:a[(v[:,1]<-11.)&(v[:,2]>72.4)]=1.
  else:
   a[(v[:,1]<-11.0)&((v[:,2]>72.4)|(v[:,1]<-16.0))]=1.
 w=v.copy();w[:,:2]+=a[:,None]*d[5:7]
 w[:,2]+=a*d[7]*np.clip((v[:,2]-35.)/14.,0.,1.)
 if n=='STR_EastSpireTower':w[:,2]-=3.5*np.clip((35-v[:,2])/5,0.,1.)
 return w
H1=np.array([-8.78,-3.05,-20.1,-11.9,-2.96,1.3,11.08,-1.75,0.,0.])
H2=np.array([-5.34,0.,0.,0.,-2.24,2.25,7.27,-.85,0.,0.])
def final4(d):
 def change(k,v,grey,mode):
  w=wing4(k,v,grey,d)
  if w is None:w=adapt(k,v,grey,d)
  if w is None and mode=='arcade':w=cuts(k,v,grey)
  if w is None:return works(k,v,grey,mode)
  return w,None,k
 return change
def stage4(mode='arcade',grey=False,d=H1):
 architecture=[add_model(mode,grey),field(grey),hothouse(grey),extra4(d,grey)]
 return combine(updated(context(grey),mode,grey,final4(d)),*[b.model()for b in architecture if b.data])
if __name__=='__main__':
 for s in sys.argv[1:]:
  mode,d={'lean':('arcade',H1),'base':('west',H2)}[s]
  g=stage4(mode,False,d)
  q=fit4(fix=d);dump(A/('court4-'+s+'.json'),q)
  imaging(d,'court4-'+s,mode,g,q['cameras'])
