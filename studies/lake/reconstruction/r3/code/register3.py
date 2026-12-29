from angles3 import *
def observations(n):
 keys=[k for k,v in scratch['model'].items() if views[n] in v['pixels']]
 return keys,np.array([scratch['model'][k]['xyz']for k in keys]),np.array([scratch['model'][k]['pixels'][views[n]]for k in keys])
def rms2(u):return np.sqrt(np.mean(np.sum(u**2,axis=-1)))
def adjust(n='ivy',off='none',targets=None,method='all',verbose=False,return_data=False,tower=(6.58,129.91,96.),width=9.10):
 keys,xyz,m=observations(n)
 if targets:
  for k,q in targets.items():
   if k in keys:xyz[keys.index(k)]=q
 seed=np.r_[poses[n],0.,0.]
 autumn=n=='autumn'
 std=np.array([65,85,.89,9.,5.0,.68,10.,420,88]) if autumn else np.array([12,30,6.,12.,2.9,.44,5.,110,60])
 if off=='none':std[-2:]=.015
 if off=='free':std[-2:]=[800,275]
 if off=='asym':seed[7]=510;std[7]=240
 if off=='right':seed[7]=750;std[7]=5
 if off=='loose':std[:]=[100,180,5 if autumn else 20,20,17,7,18,900,390]
 test=np.ones(len(m),bool)
 if method=='shaft':test=np.array([k not in ['Belfry tip','Clock north','Clock south'] for k in keys])
 if method=='core':test=np.array([k not in ['Front arch','Clock south','Hall lantern','Keep SE']for k in keys])
 bounds=([-340,-655,.09,7,0,-7,16,-840,-300],[46,-170,5.2,68,26,7,84,875,300]) if autumn else ([-48,82,78,145,-20,-5,12,-690,-370],[60,224,118,230,8,5,45,690,370])
 def fun(q):
  e=(pixel(n,q,xyz)-m)
  addition=[]
  if autumn:
   addition=[(pixel(n,q,q[:3]+axes(q)[2]*np.array([5000,5000,0])+[0,0,-.55])[1]-1102)/22]
   addition+=[(span(n,q,xyz[keys.index('Tall shaft')],16.8)-98)/9,(span(n,q,xyz[keys.index('Round rim')],12)-85)/14.]
  else:
   addition=[(span(n,q,xyz[keys.index('Shaft 104.65')],16.8)-451)/47]
   addition+=[(span(n,q,xyz[keys.index('Belfry tip')],10.6)-164)/37] if method!='shaft' else []
   # Native vertical lines. Outlying edges include tapered voussoirs and foliage.
   for x,y,m0 in [[311,465,.043],[513,440,.030],[944,380,.026],[1651,330,.001],[2145,492,-.008],[2501,976,-.038],[2943,967,-.056]]:
    addition+=[(opaxis(n,q,np.array([x,y]))-m0)/.015]
   if method in ['ivy','wall','skin']:
    # Q: foreground with projected radius 523px centered on x=2030, centre course at 1172
    pos=np.array(tower)
    addition+=[(pixel(n,q,pos)[0]-2030)/95,(span(n,q,pos,width)-1046)/99,(pixel(n,q,pos)[1]-1190)/175]
  return np.r_[(e[test]/([14,15]if autumn else [56,91])).ravel(),(q-seed)/std,addition]
 r=least_squares(fun,seed,bounds=bounds,max_nfev=180,loss='soft_l1',f_scale=2)
 p=r.x
 delta=pixel(n,p,xyz)-m
 if verbose:
  print(n,off,method,round(rms2(delta),1),p.round(2))
  print([(k,d.round().astype(int).tolist()) for k,d in zip(keys,delta)])
 if return_data:return dict(pose=p,errors=dict(zip(keys,delta)),rms=rms2(delta),score=np.linalg.norm(r.fun))
 return p
def alltests():
 out={}
 for n in ['ivy','autumn']:
  k,xyz,m=observations(n)
  p=poses[n];print(n,'original',rms2(pixel(n,p,xyz)-m))
  for off in (['none','nom','loose'] if n=='ivy' else ['none','nom','asym','right','loose']):
   for method in (['all','ivy','shaft'] if n=='ivy' else ['all','core']):
    k=n+'-'+off+'-'+method
    d=adjust(n,off,method=method,return_data=True);out[k]=d
    p=d['pose'];s=round(float(span(n,p,np.array([6.58,129.9,96]),9.1)),1) if n=='ivy' else 0
    print(k,round(d['rms'],2),round(d['score'],1),p.round(2).tolist(),pixel(n,p,[6.58,129.91,96]).round().tolist(),s)
 dump(A/'fore.json',out)
if __name__=='__main__':alltests()
