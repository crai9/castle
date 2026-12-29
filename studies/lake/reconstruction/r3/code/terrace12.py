"""Trial of continuous elevation restoration. Keep original shared vertices co-located.
Move the full return, round, landings, guards, foot, join and postern as one piece.
Leave vertices in deliberate contact with the gallery below the bearing course."""
import walls12
from curves12 import *
from live11 import scheme as H11
from shapely import points,distance
def rebuild(k,v,w,sel,grey,ctrl):
 maps=spans(grey,k);i=len(v)-sum(s for _,s,*_ in maps)
 use=sel.copy() if sel is not None else np.ones(len(v),bool)
 f=np.zeros(len(w));R=np.zeros(len(w),bool)
 for tag,s,dist,lo,hi in maps:
  j=i+s;g=sector(tag);f[i:j]=ctrl.get(g,0.)
  if g in GROUPS['back'].split():R[i:j]=True
  i=j
 if R.any():
  from shapely import points,distance
  # Bank tops rise gently toward the watch house, without blocking the vaulted walkway.
  q=distance(points(v[R,:2]),constraints()[0])
  f[R]=np.minimum(f[R],np.clip(.159+.108*q,.159,.8))
 w=w+f[:,None]*(v-w)
 return w.astype(v.dtype),sel,k
walls12.change12=rebuild
proposal=dict(fore=1.,walk=.034,road=0.,back=.596,upper=.102,lower=.096,neck=.342,keep=.81,old=.24)
trial2=dict(proposal,fore=.84,back=.697,walk=.052,upper=.188,lower=.168,neck=.399,keep=.954)
def audit12(id,d,pics=False):
 g=geom12(ctrl12(d));t=combine(base12(),g);ctrl=ctrl12(d)
 r=summary12(g,ctrl,id)
 r['post_misses']=posts12(t,16.*(1.-d['walk']))
 routes(t)
 for w in [1683,3366]:
  r[str(w)]=treads(t,True,w)
 for n in ['wide','close','up','winter','low','high','ivy','autumn']:
  w=1683 if n=='winter' else 1076
  a,i=ref12(n,w) if n!='winter'else counts(detail('Gate11'),n,w)
  b,j=view12(g,n,w)
  use=((a=='Sky')[i])&((b!='Sky')[j])
  ok=((a!='Sky')[i])&((b=='Sky')[j])
  r[n]=dict(filled=int(use.sum()),opened=int(ok.sum()))
  if use.any():print(n,use.sum(),ok.sum(),Counter(b[j[use]].tolist()).most_common(2))
  if pics and n in ('wide','up','winter'):diag(t,id,n,TEST[n],w=1080)
 dump(study12/(id+'.json'),r)
 return t
if __name__=='__main__':
 for i,d in [('I6',proposal),('I7',trial2),('I8',dict(proposal,keep=.57,old=0.))]:audit12(i,d,True)
