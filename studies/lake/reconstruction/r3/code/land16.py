"""A continuous excavated seat with paired, unsplit boulders; no per-frame visibility switches."""
from stone16 import *
from green3 import parts
from functools import lru_cache
from packet4 import inside
import live12
from wooded4 import preview as groveModel16
import ward15
@lru_cache(maxsize=1)
def source16():
 return dict(np.load(M/'postern-seams.npz'))
def emit16(*args,**kw):
 return inside(*args,**kw,supplement=source16())
def slope16(v):
 x,y=local16(v).T
 # Orthogonal distance to exposed edges; blend with the old soil over an uneven verge.
 gap=np.maximum.reduce([side16-.17-x,x-east16-.2,-2.27-y,y-4.651])
 fade=np.clip((4.42-gap)/2.83,0.,1.)
 fade=fade*fade*(3.-2.*fade)
 depth=z16-.314-.09*np.cos(.609*x-1.441*y)
 w=v.copy();w[:,2]-=np.maximum(0,v[:,2]-depth)*fade
 return w
def rough16(v):
 d=local16(v)
 lo=d.min(0);hi=d.max(0)
 gap=max(side16-.22-hi[0],lo[0]-east16-.31,-2.287-hi[1],lo[1]-4.658)
 # Continue the ledge out to the lip of the escarpment flanking the approach.
 gate=max(-4.684-hi[0],lo[0]-1.78,-6.737-hi[1],lo[1]+.282)
 gap=min(gap,gate)
 if gap>4.75:return 0.
 # Offset each complete connected rock as one volume. Larger blocks embedded in the hillside
 # are kept as buried footings. Avoid any exposed seams at the door or in the side slit.
 high=v[:,2].max()-z16
 dz=max(0.,high+.209+.289*max(0.,-lo[1]-1.32)*np.clip(1.-gate*.55,0.,1.))
 if not dz:return 0.
 a=np.clip((2.984-gap)/2.822,0.,1.)
 pp=v.mean(axis=0)
 # Outer taper sinks only enough to reach the new receiving bed.
 s=max(side16-.17-d[:,0].mean(),d[:,0].mean()-east16-.2,-2.27-d[:,1].mean(),d[:,1].mean()-4.65)
 blend=np.clip((4.42-s)/2.83,0.,1.)
 bridge=max(.0,pp[2]-z16)*blend*blend*(3.-2.*blend)
 return -min(dz,max(a*a*(3.-2.*a)*dz,bridge))
def transfer16(k,v,grey,record=None):
 if k=='TER_MainCliffCampus':return slope16(v)
 if k!='TER_CragOutcrops'and k not in source16():return v
 if np.linalg.norm(v[:,:2]-p16,axis=1).min()>22.:return v
 a=source16() if k in source16()else np.load(M/('J-'+('layout'if grey else'candidate')+'-raw.npz'))
 assert abs(v-a[k]).max()<.001
 n=parts(a,k)
 c=v.copy();j=0
 for i,num in enumerate(n):
  vv=c[j:j+num];j+=num
  if np.linalg.norm(vv[0,:2]-p16)>27.:continue
  dz=rough16(vv)
  if dz==0:continue
  if record is not None:record.append((k,i,len(vv),*vv.mean(0),dz))
  vv[:,2]+=dz
 return c
def shift16(b,record=None):
 for k,items in b.data.items():
  for i,(v,*rest)in enumerate(items):
   if np.linalg.norm(v[0,:2]-p16)>32.:continue
   dz=rough16(v)
   if not dz:continue
   if record is not None:record.append((k,i,len(v),*v.mean(0),dz))
   items[i]=(v+np.array([0.,0.,dz]),*rest)
 return b
def roster16(d,g):
 b,rows=model15.use12(d,g)
 rec=[];shift16(b,rec)
 table(d/'postern-boulders.csv','rock,index,n,x,y,z,dz',rec)
 return b,rows
def setup16(d=model15.d12,leaves=False):
 move,forms=model15.setup15(d,leaves)
 def morph(k,v,grey,m):
  w,sel,name=move(k,v,grey,m)
  if w is not None:w=transfer16(k,w,grey)
  return w,sel,name
 def wing(grey):return [*forms(grey),build16(grey)]
 return morph,wing
def preview16(k=False,name='Cloister15'):
 g=detail(name,k);w=g['v'].copy();l=[]
 for key in g['names']:
  if key not in source16()and not key.startswith(('TER_R3_','TER_CragOutcrops','TER_MainCliffCampus')):continue
  ix=indices(g,key)
  if not len(ix):continue
  v=g['v'][ix]
  if not key.startswith('TER_R3_'):
   w[ix]=transfer16(key,v,k,l)
   continue
  if np.linalg.norm(v[:,:2]-p16,axis=1).min()>22:continue
  f=g['f'][g['ids']==np.flatnonzero(g['names']==key)[0]]-int(ix[0])
  n=parts({key:v,key+'_f':f},key)
  j=0
  for i,num in enumerate(n):
   sel=ix[j:j+num];j+=num
   if np.linalg.norm(w[sel[0],:2]-p16)>32.:continue
   dz=rough16(w[sel])
   if dz==0:continue
   l.append((key,i,len(sel),*w[sel].mean(0),dz))
   w[sel,2]+=dz
 print('rocks',Counter(k for k,*_ in l),len(l),'max displacement',min(a[-1]for a in l))
 table(A16/('boulders-'+str(k)+'.csv'),'group,num,n,x,y,z,dz',l)
 return combine({**g,'v':w},build16(k).model())
def report16(g,shots=True,tag='room16'):
 probe=ward15.fraction14(g,walk16())
 print('excess',[(k,np.round(a['maximum'],3),a['bad'])for k,a in probe.items()])
 v=g['v'][indices(g,'R3_Postern_Foot')];b=v[v[:,2]<v[:,2].min()+.001]
 ground=Field(g,lambda n:n=='TER_MainCliffCampus')
 print('foot penetration',ground(b)-b[:,2])
 if shots:
  c=pairs15()['core'];t=combine(g,mountains())
  for n,box in [('low',[4570,983,5540,1620]),('high',[4470,891,5180,1314]),('autumn',[84,646,314,868])]:
   diag(t,tag,n,c[n],803,box)
  topmap(g,tag,[-73,-39,-46,-16],24)
 return probe
if __name__=='__main__':
 for k in [True,False]:
  g=preview16(k)
  report16(g,not k)
