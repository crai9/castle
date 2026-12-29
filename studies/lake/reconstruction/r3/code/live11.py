from rise11 import *
from winter11 import treads
import spire11,roof11
bench10.spire10=spire11;bench10.roof10=roof11
from live8 import quick
def packet11(n,tag="h11",dg=d11,ctor=scheme):
 mode='arcade';bold=True
 d=R/n;assert not (d/'candidate.blend').exists()and not(d/'layout.blend').exists()
 move,forms=ctor(dg,leaves=True)
 matter(d,mode);doc=read(d/'design.json')
 if bold:
  doc.update(bell_center=station(dg),watch_tip=dg[10:13],bell_radius=r11)
  a=doc['anchors']['eastDome'];doc['anchors']['eastDome']=[*(domeXY+[.411,1.03]+correction),a[2]-2.27,a[3]-2.77*(1.-(a[2]-a[3]-53.3)/38)+.33,a[4]*.923*.842]
 doc.update(stand=tag,east=dg[:10],poses={**TEST,'ivy':eye},study='Belfry, south passage and the flanking oriel',west_moved=['S07','S09','S10','S11'],jetty=dict(lamps=hb.lamps8(),wharf=hb.Q0,gate=hb.at(0.,0.),rise=hb.h,run=hb.run,steps=106))
 dump(d/'design.json',doc)
 dump(d/'jetty.json',hb.path8())
 dump(d/'gallery.json',lane.paths())
 dump(d/'arrival.json',checks11(dg,r11))
 from climber10 import palette
 dump(d/'palette.json',palette)
 planted(mode)
 g=combine(updated(context(False),mode,False,move),*[a.model() for a in forms(False)])
 g=select(g,lambda k:not k.startswith('STUDY_Foliage_'))
 b,rows=clusters(g);face4(g,b);bank8(g,b,d);spur11(b)
 table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 t=combine(g,b.model())
 quick(t);routes(t)
 sky11(t)
 dump(d/'winter-stair.json',{str(w):treads(t,True,w)for w in [1683,3366]})
 probe(t)
 dump(d/'gallery-sight.json',linkcheck(t,True))
 np.savez(M/(tag+'-raw.npz'),**t)
 plant3.headroom=switch5
 v,rec=forest4(t,"arcade",tag)
 clean5(t,v,d,tag)
 np.savez(M/(tag+'-forest.npz'),**v)
 ctl=projectionTrees(t)
 rec=traffic(d,clip5(t,v,tag,d,mode))
 relocation={'INT_ClockBellTower_BelfryStair':np.r_[dg[1:3],0.]} if bold else {}
 for grey in [True,False]:inside(d,mode,grey,b,ctl,v,movement=move,forms=forms,relocate=relocation)
 print(n,'packets ready',flush=True)
 from wooded4 import preview
 p=combine(alltrees(t,v,mode),preview(rec));quick(p)
if __name__=="__main__":packet11("Gate11")
