from make5 import *
from march5 import swale5, switch5, clip5
import plant3
from safety5 import clean5,keep_clear,traffic
lanterns={'ShoreB':('west','s5'),'CourtB':('arcade','c5'),'LanternB':('arcade','l5b')}
def version5(n):
 mode,tag=lanterns[n];lantern=n=='LanternB'
 d=R/n;assert not (d/'candidate.blend').exists() and not (d/'layout.blend').exists()
 matter(d,mode);doc=read(d/'design.json')
 if lantern:
  doc.update(lantern=site5,east=H5,lantern_control=dict(low=[6292,670],high=[5602,477],autumn=[828,483]),west_moved=['S07','S09','S10','S11'])
 doc.update(stand=tag)
 dump(d/'design.json',doc)
 planted(mode)
 def motion(k,v,grey,m):
  if lantern:
   w,sel,key=shifted5(k,v,grey,m)
   if k in ['TER_MainCliffCampus','TER_L2e_Bedding']:w=swale5(w,k)
   return w,sel,key
  # Match the rock cut and open stringcourses on both comparisons.
  if mode=='arcade' and k in ('TER_MainCliffCampus','STR_ClockBellTower'):return shifted5(k,v,grey,m)
  w,sel,name=other(k,v,grey,m)
  if k=='STR_ClockBellTower':
   sel=np.ones(len(v),bool);sel[96:112]=False
  return w,sel,name
 other=edited4(mode)
 def forms(grey):
  if lantern:return forms5(grey)
  a=pieces4(mode,grey)
  b=Store(grey);b.select('OpenBell')
  for z0 in [90.,99.50]:
   z=z0+(H3[3]if mode=='arcade'else 0.)
   for j in range(4):
    phi=j*pi/2;u=plane(phi)[0]
    b.block('Drip','trim',bellpos(H3 if mode=='arcade'else H2)+u*4.84,z,z+.7,.72,10.4 if j%2 else 8.96,phi)
  return a+[b]
 g=combine(updated(context(False),mode,False,motion),*[a.model()for a in forms(False)])
 b,rows=clusters(g);face4(g,b);keep_clear(b,d,lantern)
 table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 t=combine(g,b.model())
 np.savez(M/(tag+'-raw.npz'),**t)
 if lantern:plant3.headroom=switch5
 v,rec=forest4(t,mode,tag)
 clean5(t,v,d,tag)
 np.savez(M/(tag+'-forest.npz'),**v)
 ctl=projectionTrees(t)
 rec=traffic(d,(clip5 if lantern else extras)(t,v,tag,d,mode))
 relocation={'INT_ClockBellTower_BelfryStair':np.r_[site5-[65.,16.],0.]} if lantern else {}
 for grey in [True,False]:inside(d,mode,grey,b,ctl,v,movement=motion,forms=forms,relocate=relocation)
 print(n,'packets ready',flush=True)
if __name__=='__main__':
 for n in sys.argv[1:]:version5(n)
