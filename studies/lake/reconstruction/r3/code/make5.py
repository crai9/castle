from pavilion5 import *
from grove4 import extras
from wooded4 import preview
def spec5(name,tag,reset):
 d=R/name;mode='arcade';assert not (d/'candidate.blend').exists() and not (d/'layout.blend').exists()
 matter(d,mode)
 doc=read(d/'design.json')
 doc.update(lantern=site5,east=H5,lantern_control=dict(low=[6292,670],high=[5602,477],autumn=[828,483]),west_moved=['S07','S09','S10','S11'])
 dump(d/'design.json',doc)
 planted(mode)
 g=g5();b,rows=clusters(g);face4(g,b)
 table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 t=combine(g,b.model())
 if reset:
  np.savez(M/(tag+'-raw.npz'),**t)
  v,rec=forest4(t,mode,tag)
 else:v=dict(np.load(M/(tag+'-forest.npz')))
 ctl=projectionTrees(t)
 rec=extras(t,v,tag,d,mode)
 relocation={'INT_ClockBellTower_BelfryStair':np.r_[site5-[65.,16.],0.]}
 for grey in [True,False]:
  inside(d,mode,grey,b,ctl,v,movement=shifted5,forms=forms5,relocate=relocation)
 loads4(t,tag)
 print('packets finished')
 if reset:
  t=combine(alltrees(t,v,mode),preview(rec))
  for n in ['low','high','autumn','winter','below','36','ivy','up','wide']:
   nm,ii,d=plantmap(t,n,tag,TEST[n],w=1064 if n in ['low','high']else 758)
   print(n,round(1./d.max(),1),('S09-11',sum(np.char.startswith(nm,k)[ii].sum()for k in ['West_S09','West_S10','West_S11'])))
if __name__=='__main__':spec5(sys.argv[1],sys.argv[2],sys.argv[-1]=='true')
