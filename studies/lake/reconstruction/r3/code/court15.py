from arcade15 import *
import ward15 as wall
import battlement15 as batt
from scipy.optimize import least_squares
def goal15(cams,wa=.86,wb=.8,floor=66.594):
 x0=estimates15(cams,wb,wa,.86)
 sf=np.array([3.,3.,4.,1.,.08,1.2,1.3,.19,.23,.23])
 low=np.array([2.,2.2,2.16,.25,.22,.22,.20,.063,.11])
 def cost(v):
  X=x0+v*sf
  phi,c,u,t,a,b=stations(X);z=X[3]
  ends=np.array([np.r_[X[:2]+u*sign*4*X[4],batt.z2+1.258]for sign in (-1.,1.)])
  shape=targets15(X,cams)
  row=[v*.66]
  for k,q in shape.items():
   n=orig13[k];obs=np.array([catalog13['Q01/left'][k][0],catalog13['Q01/right'][k][0]])if k!='B'else np.array([[666.,224.],[735.,206.]])
   sig={'B':6.5/wb,'H':18.,'L':21.,'A':9./wa}[k]
   row.extend([q['slots'].ravel()/sig,q['drums'].ravel()/sig*.85,.69*(pixel(n,cams[n],ends)-obs).ravel()/sig])
  row.append(np.minimum(tower15(X)-low,0.)*np.array([8.,9.,9.,16.,14.,14.,9.,12.,12.]))
  row.append(np.array([(z-floor)/.317,(X[6]-X[5]-.35)*.89,(X[2]+40.7)/3.98,min(0.,X[5]-70.42)*9.,min(0.,X[6]-70.58)*9.]))
  return np.concatenate(row)
 opt=least_squares(cost,np.zeros(10),max_nfev=47)
 return x0+opt.x*sf
def alt15():
 c=rigs13()['P'];d=read(A15/'lawn-identity.json')
 return dict(older=site14(),mid=np.array(d['P_0.5']['x']),estA=goal15(c,.85,.5),estB=goal15(c,.97,1.12,66.554),estC=goal15(c,1.36,.95,66.318))
def pilot15():
 g=detail('Loch13')
 q={}
 for name,X in alt15().items():
  if name in ['older','mid']:continue
  print(name,X.round(3),dist15(X,rigs13()['P']),tower15(X).round(2),flush=True)
  t=wall.preview14(g,X,False)
  for key,box,w in [('below',[462,51,1054,387],838),('autumn',[228,446,665,734],701),('low',[5190,271,6210,1170],792),('high',[4548,516,5628,1150],737)]:
   diag(t,'M'+name,key,rigs13()['P'][key],w,box)
  topmap(t,'M'+name+'plan',[-43,-4,-40,-3],22)
  s=wall.pass14(t,X)
  r=ground14(t)
  print('support',np.round([v['min']for v in r.values()],2));spiral14(t,X)
  q[name]=dict(x=X,passage=s,ground=r,marks=uppermarks14(t,X,False))
  dump(A15/'choices.json',q)
if __name__=='__main__':pilot15()
