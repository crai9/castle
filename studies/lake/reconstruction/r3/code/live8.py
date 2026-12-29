from bench8 import *
from check7 import oval
import core4
sets8={'Ridge8':('west','e8'),'Quay8':('arcade','f8')}
import crown3
previous8=crown3.exclusions
path8=np.vstack(list(hb.path8().values()))
stair8=cKDTree(path8[:,:2])
def exclude8(q,r,h):
 bad=previous8(q,r,h)
 x,y,z=q.T
 mask=(x>-155.)&(x<-49.)&(y>273.)&(y<350.)
 dist,ix=stair8.query(q[mask,:2])
 bad[mask]|=(dist<r[mask]*1.25+2.58)
 # Low-angle sightline to the six lights cuts below the original planted silhouette.
 mask=(x<-85)&(y<312)&(y>-122.)
 for key in ['low','high']:
  cut=TEST[key];u,v=pixel(key,cut,q[mask]).T
  proj=(q[mask]-cut[:3])@axes(cut)[2];rad=r[mask]*focal(key,cut)/np.maximum(1.,proj)
  lamps=pixel(key,cut,hb.lamps8())
  bad[mask]|=(proj>0)&(proj<np.min((hb.lamps8()-cut[:3])@axes(cut)[2]))&(u+rad>lamps[:,0].min()-5)&(u-rad<lamps[:,0].max()+5)&(v+rad*.25>lamps[:,1].min()-12)&(v-h[mask]*focal(key,cut)/np.maximum(1.,proj)<lamps[:,1].max()+7.)
 return bad
crown3.exclusions=exclude8
def quick(g):
 for key,q in hb.path8().items():
  v=unit(q[-1,:2]-q[0,:2]);t=np.array([-v[1],v[0]])
  pts=np.vstack([q+np.r_[t*h,0.]for h in [-1.12,0.,1.12]])
  z,hit,d=Field(g)(pts,True);z-=pts[:,2]
  j=np.abs(z)>.04
  print(key,round(z.min(),3),round(z.max(),3),int(j.sum()),Counter(hit[j]).most_common(4),pts[j][:1])
  assert not j.any()
 q=hb.lamps8()
 for n in ['low','high']:
  p=TEST[n];px=pixel(n,p,q)
  x,y,X,Y=[int(f)for f in (px[:,0].min()-4,px[:,1].min()-4,px[:,0].max()+4,px[:,1].max()+4)]
  ids,dep=crop3(n,p,[x,y,X,Y],(X-x)*4,g)
  u,v=np.rint((px-[x,y])*4).astype(int).T
  print(n,[str(s) for s in g['names'][ids[v,u]]],np.round(1./dep[v,u],1))
 a=stad.p3
 q=[a.at(-66.51,u)for u in np.linspace(-1.72,1.72,21)]
 heights=stad.FF-1.80-Field(g,bed)(q)
 print('gap',heights.min(),heights.max())
 assert max(abs(heights))<.04
def packet8(n):
 mode,tag=sets8[n];bold=mode=='arcade'
 d=R/n;assert not (d/'candidate.blend').exists()and not(d/'layout.blend').exists()
 matter(d,mode);doc=read(d/'design.json')
 if bold:
  doc.update(lantern=site5,lantern_control=dict(low=[6292,670],high=[5602,477],autumn=[828,483]))
  a=doc['anchors']['eastDome'];doc['anchors']['eastDome']=[*domeXY,a[2]-2.77,a[3]-2.77*(1.-(a[2]-a[3]-53.3)/38),a[4]*.923]
 doc.update(stand=tag,east=DEF1 if bold else DEF0,west_moved=['S07','S09','S10','S11'],jetty=dict(lamps=hb.lamps8(),wharf=hb.Q0,gate=hb.at(0.,0.),rise=hb.h,run=hb.run,steps=106))
 dump(d/'design.json',doc)
 dump(d/'jetty.json',hb.path8())
 move,forms=build8(mode)
 planted(mode)
 g=combine(updated(context(False),mode,False,move),*[a.model() for a in forms(False)])
 b,rows=clusters(g);face4(g,b);bank8(g,b,d)
 table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 t=combine(g,b.model())
 quick(t)
 np.savez(M/(tag+'-raw.npz'),**t)
 plant3.headroom=switch5
 v,rec=forest4(t,"arcade",tag)
 clean5(t,v,d,tag)
 np.savez(M/(tag+'-forest.npz'),**v)
 ctl=projectionTrees(t)
 rec=traffic(d,clip5(t,v,tag,d,mode))
 relocation={'INT_ClockBellTower_BelfryStair':np.r_[site5-[65.,16.],0.]} if bold else {}
 for grey in [True,False]:inside(d,mode,grey,b,ctl,v,movement=move,forms=forms,relocate=relocation)
 print(n,'packets ready',flush=True)
 from wooded4 import preview
 p=combine(alltrees(t,v,mode),preview(rec));quick(p)
if __name__=='__main__':
 for name in sys.argv[1:]:packet8(name)
