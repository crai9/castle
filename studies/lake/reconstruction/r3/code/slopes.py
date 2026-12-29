from pair3 import *
from track import gray
def vertical(n):
 g=gray(n)
 lines=cv.createLineSegmentDetector(cv.LSD_REFINE_STD,0.75).detect(cv.GaussianBlur(g,(3,3),.9))[0].reshape(-1,4)
 x0,y0,x1,y1=lines.T
 slope=(x0-x1)/np.where(abs(y0-y1)<1,1,y0-y1)
 ix=(abs(slope)<.11)&(abs(y1-y0)>45)&(y0>90)&(y1>90)
 m=np.c_[(x0+x1)/2,(y0+y1)/2,slope,abs(y0-y1)][ix]
 m=m[np.argsort(-m[:,3])]
 print(n,'vertical matches',len(m))
 table(A/f'{n}-lines.csv','u,v,slope,vertical_px',m)
 if n in ['wide','close','ivy']:print(' '.join('%d,%d:%.3f(%d)'%tuple(q) for q in m[:19]))
 return m
def sl(xy,n,p):
 # dx/dy projected by the direction parallel to +Z.
 a=axes(p)[:,2];q=xy-centre(n,p)
 return (q[:,0]*a[2]-focal(n,p)*a[0])/(q[:,1]*a[2]-focal(n,p)*a[1])
def est(m,n,p):
 def cost(x):
  c=p.copy()
  c[4:6]=x
  return (sl(m[:,:2],n,c)-m[:,2])*m[:,3]**.9
 fit=least_squares(cost,p[4:6],loss='cauchy',f_scale=.65)
 return fit.x
if __name__=='__main__':
 for n in ['wide','close','ivy','autumn','low','high','winter','below','above']:
  m=vertical(n); print('orig pitch+roll',poses[n][4:6].round(3),'fitted',est(m,n,poses[n]).round(3),'alternative +210',est(m,n,np.r_[poses[n],210,0]).round(3))
