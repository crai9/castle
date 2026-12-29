from belfry4 import *
def imaging(d=G1,tag='belltwo-full',m='arcade',g=None,c=None):
 if g is None:g=case4(d,mode=m)
 if c is None:c=fit4(fix=d)['cameras']
 for n in ['ivy','winter','high','low','up','wide']:
  t,i=diag(g,tag,n,c[n],w=1090)
  if n=='ivy':
   print(n,[(g['names'][k],np.sum(t==k))for k in np.argsort(np.bincount(t[t>=0]))[::-1][:13]])
   for yy in [150,350,550,750,950]:
    print(yy,*[g['names'][t[round(yy*1090/3412),round(xx*1090/3412)]] for xx in [335,567,1010,1260]])
if __name__=='__main__':imaging()
