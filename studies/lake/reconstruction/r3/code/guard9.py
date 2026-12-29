"""Compare exact same surface visibility in all legacy cameras. Use at 1683 px width, no vegetation."""
from read8 import *
from check8 import vv
import harbour8 as hb
def keep9(folder,w=1683):
 t=detail(folder);r={}
 for n in ['below','above','winter','reverse']:
  B,bi=counts(detail('J'),n,w)
  T,ti=counts(t,n,w)
  mask=(bi==-1)&(ti!=-1)
  rm=(bi!=-1)&(ti==-1)
  def count_objects(where,labels,buf):return {str(k):int(v)for k,v in Counter(labels[buf[where]]).most_common(12)}
  obj={}
  for k in B:
   if not any(z in k for z in ['Step','Stair','Retaining','Skybridge','LowerBridge','Walkway','ClockBell','Approach','Postern','Portcullis']):continue
   j=(B==k)[bi]
   if j.sum()<30:continue
   keep=j&(T==k)[ti]
   obj[k]=dict(original=j.sum(),retained=keep.sum(),replaced=count_objects(j&~keep,T,ti))
  r[n]=dict(size=[w,len(ti)],lostSky=mask.sum(),top190=mask[:190].sum(),addedSky=rm.sum(),replaced=count_objects(mask,T,ti),objects=obj)
 if (R/folder/'jetty.json').exists():
  soil=Field(t,bed);new={}
  for k in ['West_N02_Foot','West_N02_Buttress','West_N02_Bays','West_N02_Return','R3_QuayStair_Core','R3_QuayStair_Pad','R3_Quay_Piles','R3_Quay_Post']:
   v=vv(t,k);q=v[v[:,2]<v[:,2].min()+.001]
   f=Field(t,lambda k:k=='R3_Quay_Planks') if k=='R3_Quay_Post'else soil
   dz=f(q)-q[:,2]
   assert dz.min()>-.002,(k,dz.min())
   new[k]=dict(samples=len(q),min=dz.min(),max=dz.max())
  r['bearings']=new
  points=np.vstack([np.column_stack([np.linspace(x+.03,X-.03,27),np.full(27,y)])for y in np.linspace(43,44.8,15)for x,X in [(-120.2,-118.1),(-117.1,-115.)]])
  d=13.98-soil(points)
  r['arch']=dict(count=len(d),min=d.min())
  assert d.min()>.15
  for typ in ['layout','after/geometry']:
   j=read(R/folder/(typ+'-junctions.json'))
   r[typ+'-junctions']=[p for p in j if 'Quay'in p['a']or'Quay'in p['b']]
 print(folder,'Sky loss',*[str(k)+'='+str(r[k]['lostSky'])+'/'+str(r[k]['top190'])for k in ['above','below','winter','reverse']],'Winter',[(str(k),int(o['retained']),int(o['original']))for k,o in r['winter']['objects'].items()if 'Step'in k or 'Retaining'in k or 'Skybridge'in k],flush=True)
 dump(V/'fit'/(folder+'-legacy.json'),r)
if __name__=='__main__':
 for name in sys.argv[1:]:keep9(name)
