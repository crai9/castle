"""Split ridge against held profiles, two sightlines, locked cameras, terrain only and combined."""
from rim15 import *
def variant15(kind='F'):
 k=deepcopy(winner13())
 if kind=='K':return k
 k['rim']=deepcopy(params15)
 if kind=='B':return k
 r0=k['ranges']
 k['divide']='split';k['ranges']=deepcopy(p15['ranges'])
 k['east_water_limit_yx']=deepcopy(p15['east_water_limit_yx'])
 if kind in ['E','N','W','T','U']:
  k['ranges']=[w for w in k['ranges']if w['name']!='inner_east']
 if kind in ['N','W']:
  k['ranges']=k['ranges'][:3]+[r0[-1]]
 if kind in ['E','U','W']:k['ranges']=r0[:3]+k['ranges'][3:]
 if kind=='U':k['ranges']=k['ranges'][:3]+[k['ranges'][4]]
 return k
def picks15(n,line='sky'):
 with open(T15/'contours.csv') as f:
  r=[s for s in csv.DictReader(f)if s['file']==files[n].name and s['kind']==line]
 x=np.array([[float(s['x']),float(s['y'])]for s in r])
 return x,np.array([s['role']for s in r]),np.array([s['curve']for s in r])
def summary15(arr,obs,groups):
 r={}
 h=np.interp(obs[:,0],arr[:,0],arr[:,2])-obs[:,1]
 for g in [np.full(len(h),'all'),*groups]:
  for i in np.unique(g):
   a=h[g==i]
   r[i]=[len(a),float(np.mean(abs(a))),float(np.median(a)),float(np.quantile(abs(a),.9)),float(np.max(abs(a)))]
 return r
def sky15(g,cam,scores=None,show=True,scale=2.27):
 x={}
 for n in lake:
  w,h,y=shorecast(g,n,cam[n],div=scale)
  obs,role,curve=picks15(n);s=summary15(y,obs,[role,curve])
  x[n]=dict(shore=w['mean'],crest=h['mean'],all=s,scan=y[::4])
  if show:print(n[:1],'water',round(w['mean'],1),'legacy',round(h['mean'],1),'all+held',*[round(s.get(k,[0,0])[1],1)for k in ('all','hold','test')],end=' ',flush=True)
 if show:print(flush=True)
 return x
def tests15(g=None):
 if g is None:g=combine(shoregeom(detail('Court12B')),mountains())
 s=rigs13();s['J']={n:poses[n]for n in lake}
 r={}
 for k in ['K','F','E','N','W','B','T','V4']:
  p=variant15(k)
  if k=='V4':
   t={**g,'v':g['v'].copy()}
   archive=np.load(T15/'terrain_proposal.npz')
   assert digest(T15/'terrain_proposal.npz')==p15['npz_sha256']
   for name in northern:
    ix=indices(g,name);w,_=proposed.propose_terrain(g['v'][ix],[],name,p15)
    diff=abs(w-archive[name+'__vertices'])
    print(k,name,diff.max(),flush=True)
    assert diff.max()<.0003
    t['v'][ix]=w
   t=stamp15(t)
  else:t=adapt13(g,p)
  f=check13(g,t)
  r[k]=dict(survey=f)
  for n in (['P','H','D1','J']if k in ['K','F','E','N','T','V4']else['P','H']):
   print(k,n,end=' ')
   r[k][n]=sky15(t,s[n])
  dump(A15/'crest.json',r)
 return r
if __name__=='__main__':tests15()
