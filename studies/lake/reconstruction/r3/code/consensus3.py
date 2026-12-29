from register3 import *
from stations3 import *
import itertools
def shaft(n,c,pos=np.array([40.93,35.6,119]),r=8.4):
 lo,hi,y=L['shaft_edges'][n];u=np.arange(64)*np.pi/32
 x=pos+np.c_[r*np.cos(u),r*np.sin(u),np.zeros(64)]
 a,b,d=axes(c)
 # all points on the visible cylinder at given native row
 v=b-(y-centre(n,c)[1])*d/focal(n,c)
 x[:,2]-=((x-c[:3])@v)/v[2]
 z=pixel(n,c,x)[:,0]
 return np.array([z.min(),z.max()]),np.array([lo,hi])
def winterFit(choice,mode='prime',bias='center',p=None,verb=False):
 if p is None:_,p=stations()
 n='winter'
 original=np.r_[poses[n],0.,0.]
 keys=list(L['source_uv'][n])[:-1];points={k:np.array(L['world_landmarks'][k])for k in keys}
 names=['Chimes','Observatory','Mid','Range','S04']
 points.update(dict(zip(names,[p[n][:3] for n in ['left','eastDome','mid','range','S04']])))
 marks=np.array([L['source_uv'][n][k] for k in keys])
 coords=np.array(list(points.values()))
 factors=np.r_[65,88,21,15,8,.55,10,320,114]
 if bias=='center':factors[-2:]=.001
 weight=np.full((len(keys),2),1.)
 weight[:3]=np.array([[29,34],[23,24],[29,19]])
 weight[3:6]=np.full((3,2),135. if mode!='core' else 1e6)
 weight[6:]=np.full((5,2),1e6 if mode!='tight' else 110.)
 def fun(q,verbose=False):
  a=pixel(n,q,coords);sh,mark=shaft(n,q)
  terms=[(a[:len(marks)]-marks).ravel()/weight.ravel(),(sh-mark)/[34,34],(q-original)/factors]
  front=a[-5:]
  if choice=='escape':terms.append(np.minimum(0,front[:2,0]-[6577,6792])/120)
  if choice=='cone':terms.append((front[3]-[3541,370])/[78,82])
  if choice=='S04':terms.append((front[4]-[4989,94])/[65,95])
  if choice=='new':terms.append(np.r_[np.minimum(0,front[:2,0]-[6550,6792])/120,(front[3]-[3541,370])/[81,87]])
  if choice=='transfer':terms.append((front[4]-[3831,189])/[85,80])
  if verbose:return dict(view=q,proj=dict(zip(points,a)),deltas=dict(zip(keys,a[:len(marks)]-marks)),shaft=sh-mark,penalty=np.linalg.norm(np.hstack(terms)))
  return np.hstack(terms)
 r=least_squares(fun,original,x_scale='jac',bounds=([60,201,65,184,-28,-5,14,-680,-270],[381,648,138,256,7,5,78,680,270]))
 out=fun(r.x,True)
 if verb:print(choice,mode,bias,'%.2f'%out['penalty'],r.x.round(1),'core',np.round(rms2(np.array(list(out['deltas'].values()))[:3]),1),np.round(out['shaft']),[np.array(out['proj'][k]).round().tolist()for k in names])
 return out
def study():
 d={};g=None
 from wardset3 import updated,Store,ward,merged
 for choice,mode,bias in itertools.product(['unbiased','escape','S04','new','transfer','cone'],['tight','prime','core'],['center','free']):
  out=winterFit(choice,mode,bias,verb=mode=='prime' or (mode=='core' and bias=='center'))
  key=choice+'-'+mode+'-'+bias
  d[key]=out
  if mode=='prime' and choice in ['escape','new','unbiased','S04'] and bias=='center':
   if g is None:
    b=Store(False);ward(stations()[1],b,'arcade');g=combine(updated(detail(),'arcade'),merged(b,False).model())
   diag(g,key,'winter',out['view'],w=970)
 dump(A/'winter3.json',d)
if __name__=='__main__':study()
