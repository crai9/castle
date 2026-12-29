from winter11 import *
from check8 import readymodel
from guard9 import keep9
from landmarks10 import measure10
from views10 import makeview
from watergate9 import record9,install
from score8 import report
from pathlib import Path
def easternchecks(g,d,grey):
 tag="layout" if grey else "after/geometry"
 # Full front and rear portions of all three new foundations. Use the soil alone,
 # then the main foundation alone when testing the floor and its sill.
 si=Field(g,bed)
 r={}
 for k in ['R3_SouthRange_Bearing','R3_Watch_Foot','R3_BelfryFoot_Foundation']:
  y=g['v'][indices(g,k)];a=y.min(0);b=y.max(0)
  x,z=np.meshgrid(*(np.linspace(aa+.01,bb-.01,11)for aa,bb in zip(a[:2],b[:2])))
  rows=np.c_[x.ravel(),z.ravel()];c=si(rows)-a[2]
  r[k]=dict(minimum=c.min(),heighest=c.max(),tests=len(c),negative=np.sum(c<-.001))
  assert np.min(c)>-.001,(k,c.min())
 # Check eight registered lateral paths at both levels. 24 risers at the measured .18.
 y=g['v'][indices(g,'R3_SouthRange_Stair')].reshape(24,8,3)
 q=y.max(1)[:,2];h=np.diff(np.r_[64.,q]);w=np.ptp(y[:,:,0],axis=1);t=np.ptp(y[:,:,1],axis=1)
 assert len(q)==24 and max(abs(h-.18))<2.e-5 and min(w)>2. and max(abs(t-.311))<2.e-5
 r['south-stair']=dict(steps=len(q),rise_maximum=h.max(),run_minimum=t.min(),width_minimum=w.min(),landing=q[-1])
 dd={}
 for n in [1683,3366]:dd[str(n)]=treads(g,False,n)
 r['winter']=dd
 if not grey:
  for rec in dd.values():
   for k,v in rec.items():assert not v['lost'],(tag,k,v)
 print(tag,'FOUNDATIONS',r,flush=True)
 dump(d/(tag+'-south.json'),r)
def post(folder,seq):
 d=R/folder
 readymodel(folder)
 vis=keep9(folder)
 for grey in [True,False]:easternchecks(detail(folder,grey),d,grey)
 measure10(folder)
 report(seq)
 install();record9(seq)
if __name__=='__main__':
 args=sys.argv[1:]
 post(args[-1],['J','Shore7','Court7','Lantern7','Ridge9','Quay9B','Gallery10']+args)
