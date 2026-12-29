"""An alternate cross-plate solution for the guard towers and inner lane. M is private."""
from court15 import *
from camera15 import pairs15
from live14 import prepare14
import ward15,shots14
def site15():
 c=pairs15()
 source={k:goal15(c[k],.92,.966,66.55)for k in ('recommended','core','P')}
 x=.25*source['recommended']+.38*source['core']+.37*source['P']
 phi,p,u,t,a,b=stations(x);r=tower15(x)
 assert min(r[:3])>2.0 and r[3]>.16 and min(r[4:6])>.19,r
 # Keep the sill above the seated edge when ceilings change. All displacements are common across the 3D model.
 assert x[3]-.866-batt.z1>.32
 return dict(x=x,individual=source,components=['fixed','moving upper','P'],weights=[.25,.38,.37],door_clearances=r)
def intent15():
 d=site15();x=d['x'];cams=pairs15()
 t=wall.preview14(detail('Loch13'),x)
 for k in ['P','core','recommended']:
  print(k,dist15(x,cams[k]))
 print('centre',x.round(3),tower15(x).round(2))
 data=wall.pass14(t,x)
 assert all(u['maximum']<.001 for u in data['walk'].values())
 d['treads']=spiral15(t,x);d['bearing']=ground14(t)
 dump(A15/'site.json',d)
 return d
def spiral15(g,X):
 shots14.turn14=wall.turn14
 return shots14.spiral14(g,X)
def plan15():
 return variant15('F'),plan13()[1]
def setup15(d=d12,leaves=False):
 return wall.setup14(d,leaves,blueprint=plan15(),site=wall.site14())
def prepare15(n='Cloister15',tag='m15',ctor=setup15,roster=use12,desc='Four-view gallery fit, lower ward stair, sheltered east inlet and split skyline'):
 X=ward15.site14();p,s=plan15()
 def forest(t,mode,tag):
  return forest13(t,mode,tag,settings=p)
 prepare14(n,tag,ctor,roster,X,(p,s),forest,desc=desc,wall=wall)
 d=R/n
 dump(d/'watershed.json',{**read(d/'watershed.json'),'source':'Ward14','divides':'Five ridges and eastern rib based on terrain 4.2. Apply to I once.','channel':'K profile','rim':'Fifty-metre, 140-metre and 45-metre reaches modified including both top and base.'})
def rules15():
 shots14.pass14=wall.pass14;shots14.turn14=wall.turn14;shots14.tunnel14=wall.tunnel14
def mark15(model):
 d=R/model
 data={}
 for prefix,k in [('after',False),('',True)]:
  g=detail(model,k)
  r=perimeter15(g,.088)
  assert r['bad']==0
  data[prefix or 'structural']=r
 dump(d/'after/water-rim.json',data)
def verify15(model,base='Ward14',survey=True):
 from check14 import check14
 rules15()
 check14(model,base,survey)
 mark15(model)
 if survey:
  from assay13 import water13
  a=detail(model);m=mountains();x=banktest13(combine(detail(base),m),combine(a,m))
  print('actual mountain movement',[(k,t['lost'])for k,t in x.items()])
  # Compare the same architecture against both landscapes. Old stone can have
  # left a ray if the gallery moved, revealing an already distant ridge.
  def terrain(k):return k in northern or k.startswith('TER_R3_SouthRange')
  old=combine(select(a,lambda k:not terrain(k)),select(detail(base),terrain),m)
  terrain_only=banktest13(old,combine(a,m))
  assert not any(t['lost']for t in terrain_only.values())
  draft=water13(shoregeom(a))
  dump(R/model/'after/upper-watershed.json',dict(draft=draft,skyline=x,terrain_only=terrain_only))
if __name__=='__main__':
 if len(sys.argv)==1:
  d=intent15()
  prepare15()
 elif sys.argv[1]=='test':verify15(*sys.argv[2:])
 else:intent15()
