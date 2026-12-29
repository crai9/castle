"""Joint lake pair resection. Use explicit groups and a water plane estimate, reserving independent marks for checking."""
from inventory13 import *
def station13(start='D1',strength=1.,arch=1.,linked=1.,yard=1.,quay=1.,plane=1.,high=1.,vp=1.,focus=1.,alt=False,excludes='QF',centreonly=False,quiet=False,tune=False,soft=1.3,extra=False):
 p0=np.stack([rig13(start)[n]for n in lake])
 ref=np.stack([TEST[n]for n in lake])
 s=np.array([[19.,22.,.61,4.44,3.97,.91,2.24,429.,378.],[27.,32.,6.8,4.66,3.8,.89,2.81,437.,375.]])
 keys,u,sig=paired()
 k,q,z=paired('LHA')
 support=np.array([t[0]not in excludes for t in keys])
 inner=np.array([fitkey(t)for t in keys])
 stab=np.sqrt(.5*np.sum(sig**2,axis=0))*(1.+(~inner)*1.0)
 # Exclude known partial occlusions and base proxies. One vote per correlated family.
 counts=Counter(t[:3]for t in keys)
 stab*=np.array([np.sqrt(max(1.,counts[t[:3]]/4.)) for t in keys])
 good=np.array([t[-3:]in ('tip','ipL','ipR')or t.split('/')[1]in ('dial','window1','window8','corner','shoulder','bell')for t in k])
 emp={n:put(n,dx12)for n in lake}
 obs=[selections(n)[0][0]for n in lake]
 depths=[np.array([962.,983.,958.,921.,769.,553.,475.,198.,117.,94.,75.,61.,55.]),np.array([391.,423.,446.,522.,553.,654.,743.,801.,1352.,1347.,1235.,1215.,884.,716.,612.,467.,452.,419.,276.,243.,197.,152.,144.])]
 mark=np.array([1.9,1.9,1.8,1.5,1.2,1.,1.,.53,.45,.42,.38,.36,.36])
 def residual(x,verbose=False):
  pa,pb=P=p0+s*x.reshape(2,-1)
  pieces=[]
  def add(a):pieces.append(np.atleast_1d(a).ravel())
  h=sam('low',pa,'high',pb,*u)
  add((h*strength/stab)[support])
  add(.67*focus*(P-ref)/s)
  # The plate apertures may vary independently, but the mean lens and azimuth offset should be plausible.
  add(linked*((P-ref)[0]-(P-ref)[1])[[3,5,6,7,8]]/[2.7,.41,1.06,248.,397.])
  for i,(n,p) in enumerate(zip(lake,P)):
   a,xyz,uv=emp[n];wet=obs[i];dist=depths[i]
   r=pixel(n,p,xyz)-uv
   add(vp*getP(n,p))
   add(arch*derived(n,p)/[27.,30.])
   weights=np.array([[22.,24.] if t in ['S04','S05','S06']else[27.,28.]if t.startswith('S0')else [41.,36.] if t.startswith('Field')else[48.,61.] if t.startswith(('Hall','Lantern','Keep'))else [54.,82.] if t=='Drum tip'else[79.,97.]for t in a])
   rigid=np.array([t.startswith(('S0','Field')) for t in a])
   add(arch*r[~rigid]/weights[~rigid])
   add(yard*r[rigid]/weights[rigid])
   limit=[(min(0,p[2]-(.39 if not i else 9.))/.046),(max(0,p[2]-(2.1 if not i else 33.))/.15),max(0,abs(p[7])-1090.)/74.,max(0.,abs(p[8])-585.)/34.,max(0.,abs(p[5])-1.3)/.095]
   add(limit)
   expected=(p[2]+.18)*focal(n,p)/(-axes(p)[1,2]*dist)
   dy=wet[:,1]-horizon(n,p,wet[:,0]);e=dy-expected
   if i==0:
    add(e*plane*mark/12.)
    add(np.minimum(dy-.225*expected,0.)/1.4)
   else:
    add(e*plane*high/79.)
    add(np.minimum(dy-.355*expected,0.)/4.)
   z2=lampmiss(n,p)
   # Vertical direction is constrained by the plane and parapet, but the higher lamps may occupy a wider fan.
   add(z2.mean(0)*quay/[32.,13. if not i else 22.])
   add((z2[[0,-1]]-z2.mean(0))*quay/[48.,17.])
  if alt:
   y,_,d,e=tri('low',pa,'high',pb,*q[:2]);r=pixel('autumn',TEST['autumn'],y)-q[2]
   add(alt*(r[good]/[36.,44.]))
  if centreonly:add(P[:,7:]/[220.,110.])
  if extra:
   add(((pa[:2]-pb[:2])-[80.,76.])*extra/12.)
  if tune:
   add(((pb[:2]-[-237.,-226.])*tune)/9.)
  return np.concatenate(pieces)
 opt=least_squares(residual,np.zeros(18),loss='soft_l1',f_scale=soft,ftol=5.e-6,max_nfev=50)
 P=p0+s*opt.x.reshape(2,-1);cam=dict(zip(lake,P))
 h=sam('low',P[0],'high',P[1],*u)
 med=np.array([(np.median(abs(h[g])) if g.any()else -1)for g in [inner&support,~support,~inner&support,np.array([t.startswith('F')for t in keys]),np.array([t.startswith('Q0')for t in keys])]])
 dist,_,_,_=tri('low',P[0],'high',P[1],*q[:2])
 z2=pixel('autumn',TEST['autumn'],dist)-q[2]
 r={'study':cam,'cross':med,'autumn':np.median(np.linalg.norm(z2[good],axis=-1)),'groups':{t:v for t,v in zip(k,z2)},'err':h,'cost':opt.cost}
 for n,p in cam.items():
  r[n]=report12(n,p,dx12)
  xy,t=place(n,p,selections(n)[0][0])
  r[n].update(dist=t,target=xy)
 return r
def checkjoint(k,r):
 print(k,'median',*r['cross'].round(1),'aut',round(r['autumn'],1),'errors',*[str(np.rint(r[n]['grade']).astype(int).tolist())for n in lake],'z',*[round(r['study'][n][2],2)for n in lake],'lamp',*[np.rint(r[n]['pier'].mean(0)).astype(int).tolist()for n in lake],'end',int(r['high']['dist'][8]),flush=True)
def sweep13():
 options={'main':{},'point':dict(strength=2.4),'loose':dict(strength=.44),'full':dict(strength=1.33,excludes='F'),'flatrear':dict(arch=.54,yard=1.54),'field':dict(arch=.27,yard=2.4),'sky':dict(quay=.28,plane=.33),'water':dict(quay=3.45,plane=2.97),'water2':dict(quay=2.9,plane=2.2,yard=2.33,excludes='F'),'keep':dict(arch=2.4),'linked':dict(linked=3.,focus=2.),'wider':dict(linked=0.,focus=.47,excludes='F'),'held':dict(excludes='QFE',strength=2.),'autumn':dict(alt=1.53),'vertical':dict(vp=2.,centreonly=True),'outer':dict(arch=.48,quay=2.9,plane=1.7,linked=.39,focus=.57,yard=2.45,strength=1.4),'surround':dict(strength=1.5,excludes='Q',quay=1.7,plane=1.5,yard=1.33,extra=.5,focus=.6,linked=.44),'free':dict(arch=1.2,yard=.36,quay=1.9,high=2.,linked=.3,focus=.29)}
 d={}
 for key,v in options.items():
  d[key]=station13(**v)
  checkjoint(key,d[key])
  dump(A13/'tandem.json',d)
if __name__=='__main__':sweep13()
