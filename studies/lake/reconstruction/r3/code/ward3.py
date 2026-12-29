"""Shared placement, retention and substitution rules. Applies in local coordinates to both builds."""
from stations3 import *
from north3 import *
def part(n):
 if n.startswith('STUDY_Slate_'):
  n=n.split('.')[0].replace('STUDY_Slate_','')
  for s in ('Lead_','Flash_','Ridge_'):n=n.removeprefix(s)
 return n
def remove(n,mode='full'):
 if part(n) in ('STR_RearHighNeedle','STR_RearHighOutshot','P3_HighNeedle','P3_HighNeedleCap','P3_HighBlockOutshot'):return True
 return False
def modify(n,xyz_,mode='full'):
 name=part(n);v=xyz_.copy()
 if name in ('P3_HighBlock','STR_RearHighKeep'):
  NW=unit([-.556,.831])
  d=(v[:,:2]-[-16.9,137.8])@NW
  # southeast gable remains fixed to the gallery, trim off the northeast end to seat the replacement drum.
  v[:,:2]-=np.maximum(0,d[:,None]-1.24)*.434*NW
  return v
 if name in ('P3_HighLantern','P3_HighLanternCap','STR_RearHighLantern'):
  if mode=='trim':
   v[:,2]-=np.maximum(v[:,2]-78.,0)*.57
  elif mode=='shift':
   v[:,:2]+=[-24.,-21.]
  return v
 return None
def unseat(g,mode):
 g=select(g,lambda n:not remove(n,mode))
 for k in g['names']:
  if not part(k).startswith(('P3_High','STR_RearHigh')):continue
  j=indices(g,k);v=modify(k,g['v'][j],mode)
  if v is not None:g['v'][j]=v
 return g
def pilot(mode='full',grey=False):
 cam,p=stations()
 b=Store(grey);north(p,b,mode)
 g=b.model()
 return cam,p,g
def tests(modes):
 from geom3 import diag,topmap
 J=detail()
 for mode in modes:
  cam,p,g=pilot(mode)
  v=combine(unseat(J,mode),g)
  topmap(v,mode+'-site',[-57,64,88,216],8)
  for n in (['wide','close','up','ivy','autumn','winter','low','high','above','below'] if mode=='full' else ['wide','up','winter','high']):
   diag(v,mode,n,cam[n],w=1320 if n=='wide' else 1110)
   print(mode,n,flush=True)
if __name__=='__main__':tests(sys.argv[1:])
