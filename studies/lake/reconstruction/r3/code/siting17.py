from range17 import *
from arcade15 import tower15,ends15,targets15
DX17=.345
D17=1.952
def stage17(X):
 return angles17(X,DX17,-D17)
def formulation17(X,cams):
 phi,c,u,t,a,b=stage17(X)
 m=targets15(X,cams)
 shoulders=np.array([[*a,X[5]],[*b,X[6]]])
 for k,d in m.items():
  n=orig13[k];d['drums']=pixel(n,cams[n],shoulders)-ends15[k]
 return m
def score17(X,cams):
 out={}
 for k,val in formulation17(X,cams).items():
  out[k]=[np.sqrt(np.mean(np.sum(v*v,axis=1)))for v in val.values()]
 return np.round(np.array(list(out.values())).T,2)
def solve17(cams,cd=.7,wp=.0):
 x0=ward15.site14()
 sf=np.array([1.3,1.74,4.,.8,.08,1.,1.,.17,.36,.195])
 low=np.array([2.,2.2,2.16,.267,.198,.198,.20,.037,.039])
 weights=np.array([9.,10.,10.,18.,17.,17.,9.,19.,18.])
 def cost(v):
  X=x0+v*sf
  phi,c,u,t,a,b=stage17(X)
  z=X[3]
  keyp=np.array([np.r_[X[:2]+u*sign*4*X[4],z2+1.11]for sign in (-1.,1.)])
  row=[v*.583]
  for camera,scale in [(cams['core'],.91),(cams['recommended'],cd),(cams['P'],wp)]:
   if scale==0:continue
   d=formulation17(X,camera)
   for k,vals in d.items():
    n=orig13[k]
    obs=np.array([catalog13[q][k][0]for q in ['Q01/left','Q01/right']])if k!='B'else np.array([[666.,224.],[735.,206.]])
    gain=scale/{'L':14.8,'H':14.6,'A':7.,'B':3.74}[k]
    row.extend([vals['slots'].ravel()*gain,vals['drums'].ravel()*gain*.722,.27*(pixel(n,camera[n],keyp)-obs).ravel()*gain])
  row.append(np.minimum(tower15(X)-low,0.)*weights)
  clear=clear17(X,cams['core'],DX17,-D17)
  end=clear['B'][0,-2:]
  row.append(np.array([min(0.,z-66.127)*22.,min(0.,X[5]-70.72)*10.,min(0.,X[6]-70.73)*10.,(X[7]-1.79)*5.,(X[9]-3.38)*4.,(X[8]-3.32)*3.,min(0.,end[0]-.411)*27.,max(0.,end[1]+.40)*22.,min(0.,clear['A'][0,-1]-.48)*9.,(X[2]+38.26)/4.08]))
  return np.concatenate(row)
 op=least_squares(cost,np.zeros(len(sf)),max_nfev=54,ftol=8.e-7)
 return x0+op.x*sf
def plot17():
 p=pairs15()
 d={}
 for k,w,a in [('core',0.,0.),('joined',.31,.206),('water',.38,.466),('fixed',1.12,.06)]:
  X=solve17(p,w,a)
  print(k,X.round(3),tower15(X).round(3))
  phi,q,u,t,y,b=stage17(X)
  clear=clear17(X,p['core'],DX17,-D17)
  print('east',b.round(2),'west',y.round(2),'boundaries',np.round([clear['A'][0,-1],*clear['B'][0,-2:]],3))
  print(score17(X,p['core']))
  d[k]=dict(x=X,tower_reach=tower15(X),rms={key:score17(X,p[key])for key in ['core','P','recommended']},clear=clear)
 dump(A17/'study.json',d)
if __name__=='__main__':plot17()
