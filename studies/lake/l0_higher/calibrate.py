from high import *
def water(p,u,v,z,lower=False):
 d=(Lray if lower else ray)(p,u,v)
 return p[:3]+d*((z-p[2])/d[2])
def fit_eye(l,z,mode='core',kp=None):
 # No horizon constraint. Fit bearing, pitch, X/Y at a trial Z.
 p=fit(l,(1600,20),mode)
 p[2]=z
 def res(p):
  e=error(p)
  if mode=='west':return e[[0,1,2,3,8,9,15]].ravel()
  r=np.r_[e[:6].ravel(),e[6:8,0]]
  if mode=='rightOnly':r=r[:-2].tolist()+[r[-1]]
  if mode=='noShaft':r=r[:-2]
  if mode=='bell':r=np.r_[r,e[11]]
  return np.array(r)
 mu=.001
 for _ in range(70):
  b=res(p)
  J=np.column_stack([(res(p+dd)-b)/.0001 for dd in np.eye(6)[[0,1,3,4]]*.0001])
  m=J.T@J
  dp=np.linalg.solve(m+mu*np.diag(np.diag(m)+1e-8),-J.T@b)
  q=p.copy();q[[0,1,3,4]]+=dp
  if np.linalg.norm(res(q))<np.linalg.norm(b):p=q;mu=max(1e-8,.25*mu)
  else:mu*=5
  if np.linalg.norm(dp)<1e-6:break
 return p
loShore=np.array([[1550,2886],[3600,2895]])
hiShore=np.array([[1860,1980],[3970,2205]])
def test_water(p,z=-.5):
 v=np.array([water(pl,*x,z,True) for x in loShore])
 w=np.array([water(p,*x,z) for x in hiShore])
 return np.hstack([project(p,v)-hiShore, w[:,:2],w[:,:2]-v[:,:2]])
if __name__=='__main__':
 print('l Z horiz   core test  range  / errors W01 u,v W05 u,v / W01 X,Y W05 X,Y / horizontal mismatch')
 for l in [18,21,24,26,28,30,35,40,45,50]:
  for z in [10,20,30,40]:
   p=fit_eye(l,z);a=test_water(p)
   print(l,z,round(horizon(p)),round(scores(p)[0]),round(rms(error(p)[8:15])),round(np.linalg.norm(p[:2]-base[1,:2])),a[:,:2].astype(int).ravel(),a[:,2:4].round().astype(int).ravel(),np.linalg.norm(a[:,4:],axis=1).round().astype(int))
