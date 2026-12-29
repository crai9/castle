"""Independent second identity of the lawn frontage. Test visible rhythm and intervals across four cameras.
The small wall at x564..633 is another return. The wall in front of the hall between two turrets
has seven open upper loops and an obscured easternmost slot. The eighth position is withheld."""
from crest15 import *
def lines15():
 with open(E13/'architecture4/curtain_transfer.csv') as f:r=list(csv.DictReader(f))
 d={k:np.array([[float(a['target_x']),float(a['target_y'])]for a in r if a['view']==k and a['fit']=='LH'])for k in 'LHA'}
 d['B']=np.array([[672.5,246.1],[680.9,243.1],[689.,240.7],[697.5,238.3],[706.2,235.7],[715.6,232.5],[724.8,229.9]])
 return d
ends15={'B':np.array([[653.,215.],[752.,191.]]),**{k:np.array([catalog13[z][k][0]for z in ['Q02/tipL','Q02/tipR']])for k in 'LHA'}}
data15=lines15()
def targets15(X,p):
 phi,c,u,t,a,b=stations(X);pitch=X[4]
 positions=p0=X[:2]+np.arange(-3.5,4.,1.)[:,None]*pitch*u
 q=np.c_[positions,np.full(8,X[3]-.0415)]
 towers=np.array([[*a,X[5]],[*b,X[6]]])
 out={}
 for k,d in data15.items():
  n=orig13[k];v=p[n]
  def delta(q,obs):return pixel(n,v,q)-obs
  out[k]=dict(slots=delta(q[:len(d)],d),drums=delta(towers,ends15[k]))
 return out
def tower15(X):
 phi,c,u,t,a,b=stations(X);r,R=X[8:10]
 door=plane(phi+4*da)[0];span=np.array([-door[1],door[0]])
 # Measure reach at the inner edge of the threshold and distance from the masterplan strip.
 bat=a+door*(r*co-.03)
 d=3.1
 access=np.array([bat+span*s for s in (-.975,.975)])
 ww=clearance14(X)
 return np.r_[ww[:3],a[0]+35.2-r,access[:,1]+14.,14.0+np.min(a[1])+r,X[7]-1.72,X[9]-3.279]
def estimates15(cams,wb=1.,wa=1.,wt=1.,travel=True,pose=None):
 seed=site14();spread=np.array([6.,6.,11.,2.17,.16,1.86,1.86,.29,.31,.4])
 minv=np.array([1.84,2.1,2.1,.28,.055,.055,.2,0.,0.])
 weights=np.array([4.,4.,4.,7.,4.,4.,4.,8.,7.])
 def loss(v):
  x=seed+v*spread
  res=targets15(x,cams)
  rows=[v*.889]
  for key,scale,conf in zip('LHAB',[18.,16.,9.,6.],[1.,1.,wa,wb]):
   rows.append(res[key]['slots'].ravel()*(conf/scale))
   rows.append(res[key]['drums'].ravel()*(wt*conf/(scale*1.44)))
  if travel:rows.append(np.minimum(tower15(x)-minv,0.)*weights)
  rows.append(np.array([min(0.,x[5]-71.23)*8.,min(0.,x[6]-71.43)*6.,(x[5]-x[6]+.29)*.78]))
  return np.concatenate(rows)
 v=least_squares(loss,np.zeros_like(seed),max_nfev=60,ftol=5.e-7)
 return seed+spread*v.x
def dist15(x,c):
 s=targets15(x,c)
 def fmt(r):
  return np.rint(np.sqrt(np.mean(np.sum(r**2,axis=1)))).astype(int)
 return ' '.join('%s%d/%d'%(k,fmt(z['slots']),fmt(z['drums']))for k,z in s.items())
def study15():
 cams=rigs13()
 d={}
 for k in ['P','H','D1','Y']:
  for b in [-1,0,.25,.5,.8,1.,1.5,2.]:
   X=site14() if b<0 else estimates15(cams[k],b)
   out=k+'_'+str(b); phi,c,u,t,a,r=stations(X)
   d[out]=dict(x=X,bounds=tower15(X),towers=[a,r],resid=targets15(X,cams[k]))
   if k=='P'or b==.8:
    print(out,X[:8].round(2),a.round(1),r.round(1),dist15(X,cams['P']),np.round(tower15(X)[3:6],2),flush=True)
 dump(A15/'lawn-identity.json',d)
def rays15(c):
 dia={}
 for k,m in [('LB',7),('HB',7),('LA',8),('HA',8),('LH',8),('AB',7)]:
  l,r=map(orig13.get,k)
  q,z,v,w=tri(l,c[l],r,c[r],data15[k[0]][:m],data15[k[1]][:m])
  first,last=q[0],q[-1]
  slope=np.degrees(np.arctan2(*(last-first)[1::-1]))
  print(k,first.round(1),last.round(1),round(slope,1),np.round(np.diff(q,axis=0).mean(0),2),'gap',np.round(np.quantile(z,[0,.5,1]),2))
  dia[k]=dict(q=q,miss=z,d1=v,d2=w,angle=slope)
 dump(A15/'lawn-rays.json',dia)
if __name__=='__main__':
 study15()
 rays15(rigs13()['P'])
