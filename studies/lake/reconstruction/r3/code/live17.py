"""Measured replacement with an independent lawn sightline to the last opening."""
from siting17 import *
from shots14 import ground14,uppermarks14,spiral14
from stair17 import elbow17,build17,arc17,lantern17,heights17
import ward17,shots14
def setup17(d=model15.d12,leaves=False,site=None):
 X=ward17.site14() if site is None else site
 move,forms=ward17.setup14(d,leaves,blueprint=model15.plan15(),site=X)
 def morph(k,v,grey,m):
  w,sel,name=move(k,v,grey,m)
  if w is not None:w=transfer16(k,w,grey)
  return w,sel,name
 def wing(grey):return [*forms(grey),build16(grey)]
 return morph,wing
def preview17(grey=False,X=None):
 if X is None:X=ward17.site14()
 g=preview16(grey)
 old=select(g,lambda k:not k.startswith('R3_Screen'))
 i=indices(old,'TER_MainCliffCampus')
 original=detail('Loch13',grey)
 old['v'][i]=slope16(original['v'][indices(original,'TER_MainCliffCampus')])
 return ward17.preview14(old,X,grey)
def inspect17(g,X,grey=False,tag='turn17',preview=True):
 q=ward17.pass14(g,X)
 shots14.turn14=ward17.turn14
 r=spiral14(g,X)
 b=ground14(g)
 print('soil',[(k,round(e['min'],3)) for k,e in b.items()])
 d=study17(g,X)
 if not grey:
  assert all('East_' in d[k]['surface'][7] if k=='B' else 'Court_' in d[k]['surface'][7]for k in d)
  assert all('Court_' in n for k in d for n in d[k]['surface'][:7])
 if preview:
  c=pairs15()['core']
  for n,box in [('below',[589,120,815,338]),('low',[5180,542,6190,1350]),('high',[4895,541,5595,1010]),('autumn',[289,480,617,798])]:
   diag(g,tag,n,c[n],816,box)
  topmap(g,tag,[-36,-9,-40,-13],27)
 return dict(bearing=b,screen=d,headroom=r,turn=q)
def prepare17(n='Arcade17',tag='o17',ctor=setup17,extra=None,**kw):
 design=dict(drum_offsets=[DX17,-D17],landing_change_deg=-30.,lower_arch_centres=arc17,lower_lights=lantern17,**(extra or {}))
 prepare16(n,tag,ctor,extra=design,wall=ward17,desc=kw.pop('desc','Shifted stair drum with angled access and five lower lights'),**kw)
if __name__=='__main__':
 if sys.argv[1:]==['trial']:
  for grey in [False,True]:
   r=inspect17(preview17(grey),ward17.site14(),grey,preview=not grey)
   dump(A17/('preflight-'+str(grey)+'.json'),r)
   print('excess drop',max(q['maximum']for q in r['turn']['walk'].values()))
 else:prepare17(*sys.argv[1:])
