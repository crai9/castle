"""A shared perspective reconstruction from measurements, not generated geometry.
Targets are approximate native pixels. Keep separate solve and check observations.
"""
from unite import *
from collections import defaultdict
LW=['low','high','wide','close']
TW=LW+['up']
points={'needle':[-21.83,160.65,130.55],
        'S01':[-64.8,162,64.8],'S02':[-55,166,77.5],'S04':[-21.65,166.8,133],
        'flank':[-32.2,164.4,110.1],'cupola':[-37.6,162.7,91.7],
        'S05':[-32.,164,110.1],'S06':[-37.6,162.7,91.7],
        'left':[24.,190.2,105.9],'dome':[12.4,186.3,81.9],'mid':[20.3,163.7,100.9],
        'range':[18.6,121.5,116.9],'small':[4.5,165,78.6]}
# shaft_z from apex, diameter of leading eave. For the flared cone, width on #1 is a perspective tangent.
profiles={'S01':[18.,9.5],'S02':[13.7,10.3],'S04':[18.5,18.3],'S05':[2.5,8.2],'S06':[5.,7.9],
          'left':[10.,7.4],'dome':[6.5,11.3],'mid':[16.,9.7],'range':[16.,11.],'small':[6.2,5.8]}
tips={k:list(pairs[k]) for k in ['S01','S02','S04']}
tips['S05']=[[3448,1066],[3437,584]];tips['S06']=[[3352,1337],[3406,790]]
tips['S02']+=[[2457,1165],[2508,1232]]
tips['S06']+=[[2087,869],[2113,911]]
for k,orig in [('S04','Rear needle proxy'),('S05','flank'),('left','left'),('dome','dome'),('mid','mid'),('range','range'),('small','small')]:
 tips.setdefault(k,[None,None])
 tips[k]+=[scratch['model' if k=='S04' else 'inferred'][orig]['pixels'][views[n]]for n in TW[2:]]
# approximate centre of top ring, adjust uncertainty because face is visible below or above
rims={'S01':[2009,1327,None,None,None],'S02':[1735,1108,1415,1510,None],
'S04':[1010,536,378,389,356],'S05':[1105,618,550,577,None],'S06':[1374,856,985,1031,None],
'left':[None,None,733,802,954],'mid':[None,None,1024,1078,1096],'range':[None,None,731,740,942],
'small':[None,None,1297,1355,1139],'dome':[None,None,1331,1432,1141]}
widths={'S01':[169,129],'S02':[160,127,222,240],'S04':[284,218,373,399,240],'S05':[129,102,173,182,103],
'S06':[86,95,150,173,None],'left':[None,None,220,231,123],'mid':[None,None,194,202,119],
'range':[None,None,166,176,100],'dome':[None,None,335,356,187],'small':[None,None,122,128,82]}
# winter intended for testing silhouette hypotheses. Do not constrain the drum with a proxy unless explicitly requested.
def span(n,p,q,d):
 z=(q-p[:3])@axes(p)[2];x=(q-p[:3])@axes(p)[0]
 return focal(n,p)*d*np.hypot(1,x/z)/z
def opaxis(n,p,uv): # pixel change dx for dy at vertical axis
 v=axes(p)[:,2];e=uv-centre(n,p)
 return (v[0]*focal(n,p)-v[2]*e[0])/(v[1]*focal(n,p)-v[2]*e[1])
def priors():
 return {n:poses[n] for n in ['low','high']}
def ixy(n):
 return L['source_uv'][old.get(n,n)]
def model(n,p):
 world={**L['world_landmarks'],'Grand':station[0]};keys=list(world)
 px=pixel(n,p,np.array(list(world.values())))
 out=dict(zip(keys,px))
 # interpolate the actual axis at the row used for the measurement
 if n in ['low','high','winter','below','reverse']:
  pt=out['Shaft axis']
  dy=ixy(n)['Shaft axis'][1]-pt[1];out['Shaft axis']=pt+[dy*opaxis(n,p,pt),dy]
 ring=pixel(n,p,L['drum_trim_ring'])
 out['Drum L']=ring[ring[:,0].argmin()]
 out['Drum R']=ring[ring[:,0].argmax()]
 return out
def score_lake(n,p,fit='ref'):
 marks=ixy(n);guess=model(n,p);rows={}
 for k in ['Hall N','Hall S','Keep NW','Keep SW','Drum L','Drum R','Shaft axis','Lantern','Keep SE','Drum tip','Bell tip','Dial','East cone','East spire','Bell turret']:
  rows[k]=guess[k]-marks[k]
 return rows
def pack(kind='rightCrop',lake='L0',fit_lake=False,force=None,fitup=True,check=(),weights=None,verbose=False,custom=None):
 rel=np.array(read(A/'relative-fixed.json')[kind]['rel']);lk=posesfor(lake)
 p0=read(A/'night-models.json')[lake+'-'+kind+('-both' if lake=='L0' else '-lake')]
 wt=weights or {}
 vec=[];index={}
 def add(k,x):
  index[k]=slice(len(vec),len(vec)+len(x));vec.extend(x)
 add('night',p0['left'][:6]+[p0['gap']]);add('up',poses['up'])
 if fit_lake:
  for n in ['low','high']:add(n,np.r_[lk[n][:7],0.,0.])
 for k in tips:add(k,points[k]+profiles[k])
 def unpack(x):
  a,b=init(x[index['night']],rel);cam=dict(wide=a,close=b,up=x[index['up']])
  if fit_lake:cam.update({k:x[index[k]] for k in ['low','high']})
  else:cam.update(lk)
  return cam,{k:x[index[k]] for k in tips}
 def cost(x,more=False):
  cam,obj=unpack(x);out={};raw={}
  def put(label,dy,s):
   raw[label]=np.array(dy).reshape(-1)
   if not any(label.startswith(c) for c in check):out[label]=raw[label]/s*wt.get(label.split('.')[0],1.)
  for j,n in enumerate(TW):
   p=cam[n];ni=j-2
   if n=='up' and not fitup:continue
   if j<2 and fit_lake:
    # J centre, resection, horizons kept paired with surveys. Never use the disputed eastern group as primary control.
    pp=lk[n];g=score_lake(n,p)
    for k in ['Hall N','Hall S','Keep NW','Keep SW','Shaft axis','Drum L','Drum R']:
     put('core.'+k+n,g[k],[62,104] if k in ['Drum L','Drum R'] else [52,90])
    put('bands.'+n,span(n,p,np.array([40.93,35.6,118]),16.8)-[346,228][j],22)
    put('view.'+n,p-np.r_[pp,0,0],[35,55,.4 if j==0 else 10,3,3,.60,5,240,170])
    if j==0:put('water.'+n,pixel(n,p,np.r_[p[:2]+axes(p)[2,:2]*20000,-.18])[1]-2835,46)
    else:
     # use a range of possible far shore depths, avoid inferring a water horizon at the foot of a real mountain
     put('water.'+n,p[2]-26,13)
    for k in ['Bell tip','Dial','East cone','East spire']:put('east.'+k+n,g[k],[450,430])
    put('upper.'+n,g['Drum tip'],[150,275])
    if fit_lake in ['roll','free','skew']:
     # additional branch, loosen orientation and crop.
     out['view.'+n][4:]=raw['view.'+n][4:]/[9,5,9,750,530]
    if fit_lake in ['pose','roll']:
     put('shift.'+n,p[7:9],.5)
   if j in [2,3]:
    put('far.anchors.'+n,(pixel(n,p,station)-marks[n]).ravel(),[11,16,14,24,23,23])
    put('far.shaftWidth.'+n,span(n,p,station[0],16.85)-[167,171][ni],13.)
    put('vertical.'+n,p[4:6]-[[1.3,0],[.3,.05]][ni],[1.2,.28])
   if j==4:
    put('up.pose',p-poses['up'],[26,35,20,16,9,5,7])
   names=[k for k in tips if j<len(tips[k]) and tips[k][j] is not None]
   centers=np.array([obj[k][:3]for k in names]);bottoms=centers.copy()
   bottoms[:,2]-=[obj[k][3]for k in names]
   tip_uv,base_uv=pixel(n,p,centers),pixel(n,p,bottoms)
   for k,q,t,r,b in zip(names,centers,tip_uv,base_uv,bottoms):
    h,d=obj[k][3:]
    dt=t-tips[k][j]
    if j<2:
     sw,sh,st=[13,17,[20,26]]
     if k in ['S05','S06']:sw,sh,st=[26,30,[32,36]]
    elif j<4:
     sw,sh,st=[17,10,[6,8]]
     if k in ['S02','S05','S06','dome']:sw,sh,st=[28,22,[10,14]]
    else:
     sw,sh,st=[22,16,[18,18]]
    put(k+'.apex.'+n,dt,st)
    if j<len(rims[k]) and rims[k][j] is not None:put(k+'.rim.'+n,r[1]-rims[k][j],sh)
    if j<len(widths[k]) and widths[k][j] is not None:put(k+'.width.'+n,span(n,p,b,d)-widths[k][j],sw)
  put('flight',x[index['night']][[1,2,6]]-[245,95,7],[56,22,3.5])
  for k,o in obj.items():
   put('reg.'+k,o[3:]-profiles[k],[4.,3.])
  put('reg.gap01',obj['S01'][:2]-obj['S02'][:2]-[-10.,-3.],[10,11])
  put('reg.gap05',obj['S05'][:2]-obj['S04'][:2]-[-10,-2],[6,7])
  put('reg.gap06',obj['S06'][:2]-obj['S05'][:2]-[-5,-1],[7,8])
  if force is not None:
   if type(force)==str and force=='needle':put('anchor',obj['S04'][:3]-points['needle'],[3.5,5,4])
   elif type(force)==str and force=='rear':put('anchor',uv('winter',obj['S04'][:3])-[3991,23],[44,40])
   else:put('anchor',obj['S04'][:3]-force,[1,1,2])
  if custom is not None:custom(cam,obj,put)
  if more:return raw,out
  return np.hstack(list(out.values()))
 x0=np.array(vec)
 # Sparse finite differences grouped by independent landmark set
 ns=len(vec);nb=len(tips)
 def jac(x):
  c=cost(x);a=np.empty((len(c),len(x)))
  for i in range(0,len(x)-nb*5):
   h=1e-5;z=x.copy();z[i]+=h;a[:,i]=(cost(z)-c)/h
  for i in range(5):
   h=1e-5;z=x.copy();f=len(x)-nb*5+i;z[f::5]+=h
   p=(cost(z)-c)/h
   if i<3: # cross terms for linked sites, calculate analytically via extra residuals instead
    pass
   for j,k in enumerate(tips):
    a[:,f+j*5]=p*mask[k]
  for j,k in enumerate(tips):
   for i in range(5):
    m=len(x)-nb*5+5*j+i
    if i<2:
     for k1,k2,key,h in [('S01','S02','reg.gap01',[10,11]),('S05','S04','reg.gap05',[6,7]),('S06','S05','reg.gap06',[7,8])]:
      if key in ptr:
       a[ptr[key]+i,m]=((k==k1)-(k==k2))*wt.get('reg',1)/h[i]
  return a
 _,template=cost(x0,True)
 mask={};pt=0;ptr={};cat=[]
 for key,o in template.items():
  cat+=[key]*len(o);ptr[key]=pt;pt+=len(o)
 for k in tips:
  mask[k]=np.array([label.startswith(k+'.') or label=='reg.'+k or (k=='S04' and label=='anchor')for label in cat])
 joint=least_squares(cost,x0,jac=jac if not custom else '2-point',max_nfev=45,loss='soft_l1',f_scale=2.,ftol=1e-7)
 cam,obj=unpack(joint.x);raw,out=cost(joint.x,True)
 if verbose:
  print('parameters', [(n,v.round(2).tolist()) for n,v in cam.items()])
  for k,v in obj.items():
   print(k,v.round(2).tolist(),'winter',np.round(uv('winter',v[:3])*1540/6356,1).tolist())
  for k,v in out.items():
   if abs(v).max()>=1.40: print(k,raw[k].round(1),v.round(2))
 return dict(cameras=cam,models=obj,raw=raw,weighted=out,cost=joint.cost,nfev=joint.nfev,score=float(np.linalg.norm(joint.fun)))
if __name__=='__main__':
 out={}
 for model_ in ['L0','shore','shore_no_lines','pose','bounded','roll','free']:
  for ki,force in [('rightCrop',None),('rightCrop','needle'),('height',None),('rightCrop','rear')]:
   fl=model_ not in ['L0','shore','shore_no_lines']
   name=model_+'-'+ki+'-'+str(force)
   out[name]=r=pack(ki,'L0' if fl else model_,model_ if fl else False,force,verbose=False)
   print(name,round(r['score'],1),r['nfev'],*[s+str(r['models'][s][:3].round(1).tolist())for s in ['S04','S02','range']],np.round(r['cameras']['wide'][:5],1),flush=True)
  dump(A/'joint.json',out)
