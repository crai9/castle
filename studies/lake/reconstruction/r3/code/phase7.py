from phase5 import *
import phase5,stadium3 as stad
def shore7(b,d,_):
 keep_clear(b,d,True)
 removed=[]
 for name,solids in b.data.items():
  v=np.stack([a[0] for a in solids])
  p=v.mean(1)
  mask=((p[:,1]<-169.)&(abs(p[:,0]-4.)<32.))
  # Do not allow scree to spill over the receiving ground or the exit threshold.
  ax,lateral=stad.p3.local(v).transpose(2,0,1)
  mask|=(ax.min(1)<-64.3)&(ax.max(1)>-70.9)&(lateral.min(1)<2.99)&(lateral.max(1)>-2.99)
  for i in np.flatnonzero(mask):removed.append((name,int(i),*p[i]))
  b.data[name]=[q for i,q in enumerate(solids) if not mask[i]]
 table(d/'lawn-clearance.csv','group,index,x,y,z',removed)
 print('Lawn clear',len(removed),flush=True)

phase5.lanterns.update(Shore7=('west','s7'),Court7=('arcade','c7'),Lantern7=('arcade','l7'))
def version7(n):
 mode,tag=lanterns[n];lantern=n=='Lantern7'
 d=R/n;assert not (d/'candidate.blend').exists() and not (d/'layout.blend').exists()
 matter(d,mode);doc=read(d/'design.json')
 if lantern:
  doc.update(lantern=site5,east=H5,lantern_control=dict(low=[6292,670],high=[5602,477],autumn=[828,483]),west_moved=['S07','S09','S10','S11'])
 doc.update(stand=tag)
 dump(d/'design.json',doc)
 planted(mode)
 def motion(k,v,grey,m):
  # TER_RearCrossingBank is the 124982-vertex original of P3_RockHill.
  # It already exists in J under a different name, so cut it in situ.
  if grey and k=='TER_RearCrossingBank':
   src=np.load(M/'J-candidate-raw.npz')['P3_RockHill']
   assert np.array_equal(src,v)
   w,sel,ren=move('P3_RockHill',v,False,m)
   assert not sel and ren=='P3_RockHill'
   return w,sel,k
  w,sel,ren=move(k,v,grey,m)
  if k=='TER_DistantValley':
   w=w.copy()
   a,lat=stad.p3.local(w).T
   z=w[:,2]
   wt=ease(-61.14,-65.12,a)*ease(-72.,-69.37,a)*ease(6.23,2.75,abs(lat))*ease(8.,14.,z)
   target=stad.FF-1.822+np.clip(a+66.43,-5.,0.)*.032
   w[:,2]+=wt*(target-z)
  return w,sel,ren
 def move(k,v,grey,m):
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
  return [item for item in shells(grey) if not (grey and item.tag=='P3' and 'P3_RockHill'in item.data)]
 def shells(grey):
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
 b,rows=clusters(g);face4(g,b);shore7(b,d,lantern)
 table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 t=combine(g,b.model())
 np.savez(M/(tag+'-raw.npz'),**t)
 plant3.headroom=switch5
 v,rec=forest4(t,mode,tag)
 clean5(t,v,d,tag)
 np.savez(M/(tag+'-forest.npz'),**v)
 ctl=projectionTrees(t)
 rec=traffic(d,(clip5 if lantern else extras)(t,v,tag,d,mode))
 relocation={'INT_ClockBellTower_BelfryStair':np.r_[site5-[65.,16.],0.]} if lantern else {}
 for grey in [True,False]:inside(d,mode,grey,b,ctl,v,movement=motion,forms=forms,relocate=relocation)
 print(n,'packets ready',flush=True)
if __name__=='__main__':
 for n in sys.argv[1:]:version7(n)
