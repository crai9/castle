"""Joint unshifted/registered fit on the original northern roof. Visibility from actual polygon faces."""
from proof17 import *
from itertools import permutations
from functools import lru_cache
A18=A/'eighteen';A18.mkdir(exist_ok=True)
center18=np.array([-22.027,162.008]);tip18=131.764
bottom=112.028;top=130.664;r18=17.764/2*.868
def picks18():
 d={}
 for k in ['architecture7/landmarks.csv','architecture4/drum_sections.csv']:
  with open(E13/k)as f:
   for r in csv.DictReader(f):
    d.setdefault(r['id'],{}).setdefault(r['view'],{})[r.get('landmark',r.get('pick'))]=np.array([float(r['x']),float(r['y'])])
 return d
readings=picks18()
def reference18(id,v,marks):return np.vstack([readings[id][v][s]for s in marks.split()])
def project18(k,c,xyz):return pixel(orig13[k],c[orig13[k]],xyz)
def facing18(c):
 return np.rad2deg(np.arctan2(*(c[:2]-center18)[::-1]))
def roof18(az,level):
 a=np.deg2rad(az)
 return (np.cos(np.pi/12)/np.cos((a-np.pi/2+np.pi/24)%(np.pi/6)-np.pi/12))*(r18+(.09-r18)*(level-bottom)/(top-bottom))
def points18(N,phase,r,z,idx=None):
 ix=np.arange(N) if idx is None else idx
 a=(phase+ix*360/N)*(np.pi/180.)
 return np.c_[center18+np.stack([np.cos(a),np.sin(a)],axis=1)*r,np.full(len(a),z)]
def lit18(xyz,eye):
 # Cast a 16m segment from each ridge end to eye. Intersect the 12 planes and both ends analytically.
 normal=np.array([plane(i*np.pi/6+np.pi/24)[0]for i in range(12)])
 slope=(r18-.09)/(top-bottom);scale=np.cos(np.pi/12)
 n=np.c_[normal,np.ones(12)*slope*scale]
 p=xyz-np.r_[center18,bottom];mid=p@n.T-scale*r18
 q=(eye[:3]-xyz)@n.T
 u=-mid/np.where(abs(q)<1.e-10,1.e-10,q)
 lo=np.max(np.where(q<0,u,-1.e8),axis=1);hi=np.min(np.where(q>=0,u,1.e8),axis=1)
 end=(bottom-xyz[:,2])/(eye[2]-xyz[:,2])
 return (hi<np.maximum(lo,0.))|(hi<0.)|(lo>end)
def delta18(k,c):
 q=reference18('D02',k,'tip eL eR')
 model=project18(k,c,np.array([np.r_[center18,tip18],np.r_[center18,bottom]]))
 return .45*(q[0]-model[0])+.55*(q[1:].mean(0)-model[1])
def trial18(N,c,z=121.,r=4.72,ids='NCLH'):
 phase=np.arange(0,360./N,.4)
 xyz=np.vstack([points18(N,a,r,z)for a in phase])
 perm=np.array(list(permutations(range(N),3)))
 loss=np.zeros(len(phase));order={};extra={}
 for k in ids:
  view=orig13[k]
  obs=reference18('D02',k,'dormL dorm dormR')
  uv=project18(k,c,xyz)+delta18(k,c)*.65
  err=np.linalg.norm(uv[:,None]-obs[None],axis=-1)
  weight=10.6 if k in 'NC'else 9. if k=='L'else 7.4
  vis=lit18(xyz,c[view]).reshape(-1,N)
  cost=np.square(err.reshape(-1,N,3)/weight)+15.*(~vis)[:,:,None]
  pen=cost[:,perm,np.arange(3)].sum(-1)
  order[k]=perm[np.argmin(pen,axis=1)]
  extra[k]=abs(vis.sum(1)-3)
  loss+=pen.min(1)+6.5*extra[k]
 best=int(np.argmin(loss))
 return phase[best],{k:r[best]for k,r in order.items()},loss[best]
def fit18(N,c,ids='NCLH',phase=None):
 a,d,v=trial18(N,c,ids=ids)
 def score(x):
  ph,r,z=x
  xyz=points18(N,ph,r,z)
  q=[(x-[a,4.9,121.1])/[5.,.34,.72]]
  for k in d:
   dv=project18(k,c,xyz[d[k]])-reference18('D02',k,'dormL dorm dormR')
   off=delta18(k,c);w=9. if k in 'NC'else 8. if k=='L'else 6.
   q.extend([(dv+off).ravel()/w,(dv*.724).ravel()/w])
  return np.concatenate(q)
 x=least_squares(score,[a,4.75,121.06],bounds=([a-3,4.38,120.21],[a+3,5.39,122.13]),loss='soft_l1').x
 return [*x],d,v
def rates18(N,c,x,d):
 xyz=points18(N,*x)
 out={}
 for k,ix in d.items():
  dv=project18(k,c,xyz[ix])-reference18('D02',k,'dormL dorm dormR')
  pix=delta18(k,c)
  visible=lit18(xyz,c[orig13[k]])
  rms=lambda v:np.sqrt(np.mean(np.sum(v*v,axis=1)))
  out[k]=dict(original=rms(dv),local=rms(dv+pix),visible=visible,count=int(sum(visible)),order=ix,hit=visible[ix],offset=pix,delta=dv)
 return out
def lights18(c):
 def score(x):
  p,r,z=x
  q=[(x-[8.,8.32,105.71])/[2.,.16,.22]]
  for k in 'NC':
   xyz=points18(16,p,r,z,np.arange(1,7))
   out=project18(k,c,xyz)-reference18('D01',k,'light1 light2 light3 light4 light5 light6')
   q.append(out.ravel()/2.)
  return np.concatenate(q)
 opt=least_squares(score,[7.85,8.22,105.73])
 return dict(x=opt.x,residual=2.*score(opt.x)[3:].reshape(2,6,2))
def start18():
 pairs=pairs15();doc={}
 for preset in ['core','recommended','P','H']:
  c=pairs[preset]
  doc[preset]={}
  for N in [4,5,6,7,8]:
   x,d,v=fit18(N,c)
   e=rates18(N,c,x,d)
   pack=[(round(y['original'],1),round(y['local'],1),y['count'])for k,y in e.items()]
   doc[preset][N]=dict(x=x,score=v,error=e)
   print(preset,N,np.round(x,2),round(v),pack)
 doc['light']=lights18(c)
 print('row',doc['light']['x'],doc['light']['residual'].round(2))
 dump(A18/'ring.json',doc)
if __name__=='__main__':start18()
