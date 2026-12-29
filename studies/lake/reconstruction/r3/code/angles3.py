from trial3 import *
from stations3 import stations
from scipy.optimize import least_squares
def up_solve(p,zmin=52.,pp=None,inspect=False):
 original=poses['up']
 loc=[];mark=[];names=[]
 for k,orig in [('S04','Rear needle proxy'),('S05','flank'),('left','left'),('dome','dome'),('mid','mid'),('range','range'),('small','small')]:
  names.append(k)
  loc.append(p[k][:3])
  mark.append(scratch['model' if k=='S04' else 'inferred'][orig]['pixels']['towers-low-angle'])
  for ko,nr in [('rim',1),('lip',1+(522.-378.)/(378.-5))] if k=='S04' else [('left roof',1)]if k=='left' else [('mid rim',1)]if k=='mid' else []:
   names.append(ko);loc.append(p[k][:3]-[0,0,nr*p[k][3]]);mark.append(scratch['inferred'][ko]['pixels']['towers-low-angle'])
 loc,mark=np.array(loc),np.array(mark)
 def errfun(q):
  differences=(pixel('up',q,loc)-mark)
  sig=np.array([17 if k in ['lip','rim','left roof','mid rim','small']else 13 for k in names])[:,None]
  return np.r_[(differences/sig).ravel(),(q[:7]-original)/[24,25,17,20,10,6,6],(q[7]-(pp or 0))/(345 if pp==None else .01),q[8]/68]
 r=least_squares(errfun,np.r_[original[:2],max(zmin+.7,original[2]),original[3:],pp or 0,0],bounds=([-88,212,zmin,96,12,-46,18,-800,-200],[5,315,77,191,57,7,53,810,200]))
 q=r.x;err=pixel('up',q,loc)-mark
 if inspect:print(list(zip(names,err.round(1).tolist())))
 return q,np.sqrt(np.sum(err**2,axis=1).mean()),np.max(np.linalg.norm(err,axis=1))
def upviews():
 cam,p=stations();J=detail()
 from ward3 import unseat,north,Store
 b=Store(False);north(p,b);a=combine(unseat(J,'trim'),b.model())
 g=sample(getground(J),[-145,77,-8,300],3)
 d={}
 for i,z in enumerate([30,42,48,51,53,55]):
  for j,pp in enumerate([None,0,350,700]):
   q,em,ex=up_solve(p,z,pp,i==4 and not j);name=f'{z}-{pp}';d[name]=dict(view=q,rms=em,max=ex)
   h,n=g(*q[:2]);print(name,q.round(1).tolist(),round(em,1),round(ex,1),'bed',round(h,1),n)
   if pp==None or z==53:
    diag(a,'up'+name,'up',q,w=900)
 dump(A/'up-fit.json',d)
if __name__=='__main__':upviews()
