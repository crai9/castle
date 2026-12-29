from proof18 import *
from court3 import covered,belt,vault,spanwall
from shapely.geometry import LineString
import walk10 as lane
A19=A/'nineteen';A19.mkdir(exist_ok=True)
rot19=np.array(q18['dome'][:2]);small19=np.array(q18['small'][:2])
axis19=unit(small19-rot19);east19=np.array([-axis19[1],axis19[0]])
theta19=np.arctan2(*axis19[::-1]);run19=np.linalg.norm(small19-rot19)
def seats19():
 c=pairs15()['core']
 for id,keys in [('P07','ridge stack'),('P08','tip slit')]:
  p,gap,*_=tri('wide',c['wide'],'close',c['close'],reference18(id,'N',keys),reference18(id,'C',keys))
  print(id,p.round(3),gap.round(3),pixel('up',c['up'],p).round(1),p[:,:2]-small19)
 def slot(x):
  ang,z=x;d=plane(np.deg2rad(ang))[0]
  P=xyz(small19+d*2.43,z)
  delta=[project18(k,c,[P])[0]-readings['P08'][k]['slit']for k in 'NC']
  return np.r_[np.array(delta).ravel(),(ang-105.)/8.]
 o=least_squares(slot,[101,67.2]);print(o.x,o.fun)
def lower19(g,base,slant=0.):
 index=np.flatnonzero(np.char.startswith(g['names'],'R3_RoundLink'))
 idx=np.unique(g['f'][np.isin(g['ids'],index)])
 v=g['v'].copy()
 old=v[idx];q=old[:,:2]-rot19
 shift=base+slant*np.clip((q@axis19-4.47)/(run19-6.46),0.,1.)
 v[idx,2]-=np.clip((old[:,2]-52.5)/5.,0,1)*shift
 return {**g,'v':v}
boxes19={'N':[719,1050,1480,1546],'C':[658,1022,1477,1550],'U':[914,868,1602,1492],'W':None}
def exposed19(g,c,detail=False):
 out={}
 for k in 'NCU':
  n=orig13[k];p=c[n];box=boxes19[k]
  def image(t):
   e,d=crop3(n,p,box,(box[2]-box[0])*2,t)
   return e,t['names']
  def coverage(img,keys):
   a,names=img;return np.r_[np.array([s.startswith(keys)for s in names]),False][a]
  a=image(g);b=image(select(g,lambda n:n.startswith('R3_Small')))
  mask=lambda v:coverage(v,tuple('R3_Small_'+key for key in ['Ridges','Roof','Finial']))
  f=mask(a).sum()/mask(b).sum()
  info={}
  for item,marks in [('P08','tip eL eR slit'),('P07','ridge stack sill arch')]:
   if k not in readings[item]:continue
   for key in marks.split():
    if key not in readings[item][k]:continue
    u,v=np.rint((readings[item][k][key]-box[:2])*2).astype(int)
    mat=np.r_[a[1],np.array(['sky'])][a[0][v,u]]
    info[item+' '+key]=str(mat)
  out[k]=dict(visible=f,points=info,linkarea=int(coverage(a,'R3_RoundLink').sum()/4))
  print(k,round(f,3),{key:s for key,s in info.items()if key.endswith(('slit','ridge','arch'))})
 return out
def search19():
 c=pairs15()['core'];g=detail('Arcade17')
 doc={}
 for i,(z,q)in enumerate([(0.,0.),(3.,0.),(3.7,0.),(4.5,0.),(3.5,1.15),(4.41,-1.31)]):
  model=lower19(g,z,q)
  doc[i]=dict(shift=z,slope=q,cover=exposed19(model,c))
  if i in (1,3):
   for k in 'NU':
    n=orig13[k];diag(model,'lo19_'+str(i),n,c[n],672,boxes19[k])
 dump(A19/'heights.json',doc)
if __name__=='__main__':seats19();search19()
