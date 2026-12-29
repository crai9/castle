"""Subpixel feature tracking for the two night frames. Read-only image analysis."""
from space3 import *
import cv2 as cv
cv.setNumThreads(2);cv.setRNGSeed(7236)
def gray(n):
 a=cv.imread(str(files[n]),cv.IMREAD_GRAYSCALE)
 # Local contrast for feature detection only. All figures use untouched originals.
 return cv.createCLAHE(3.4, (48,28)).apply(a)
def fitF(u,v,th=2):
 F,mask=cv.findFundamentalMat(u,v,cv.USAC_MAGSAC,th,0.999,12000)
 return F,mask[:,0]!=0
def err(F,u,v):
 l=np.c_[u,np.ones(len(u))]@F.T;r=np.c_[v,np.ones(len(v))]@F
 return ((l[:,:2]*v).sum(1)+l[:,2])/np.sqrt((l[:,:2]**2+r[:,:2]**2).sum(1))
def sift(a,b,name):
 S=cv.SIFT_create(nfeatures=35000,contrastThreshold=.009,edgeThreshold=22)
 ka,x=S.detectAndCompute(a,None);kb,y=S.detectAndCompute(b,None)
 matcher=cv.FlannBasedMatcher(dict(algorithm=1,trees=5),dict(checks=100))
 pairs=matcher.knnMatch(x,y,k=2);back=matcher.knnMatch(y,x,k=1)
 z=[(ka[i.queryIdx].pt,kb[i.trainIdx].pt,i.distance/j.distance) for i,j in pairs if i.distance < .82*j.distance and back[i.trainIdx][0].trainIdx==i.queryIdx]
 u,v,ratio=map(np.array,zip(*z));u+=.5;v+=.5
 unique=np.unique(np.round(u/7),axis=0,return_index=True)[1]
 u,v,ratio=u[unique],v[unique],ratio[unique]
 print(name,'SIFT',len(ka),len(kb),len(u),flush=True)
 F,k=fitF(u,v,3.5)
 print('F inliers',sum(k),np.percentile(abs(err(F,u[k],v[k])),[25,50,80,95]))
 np.savez(A/(name+'-sift.npz'),u=u,v=v,ratio=ratio,k=k,F=F)
 return u[k],v[k],F
def night():
 a=gray('wide');b=gray('close')
 p,q,F=sift(a,b,'night')
 from scipy.spatial import cKDTree
 # Start with independent spatial features. Match by robust local displacement.
 a=cv.copyMakeBorder(a,0,b.shape[0]-a.shape[0],0,b.shape[1]-a.shape[1],cv.BORDER_REPLICATE)
 pick=cv.goodFeaturesToTrack(a,24000,.001,8,blockSize=7).reshape(-1,2)
 dist,idx=cKDTree(p).query(pick+.5,k=6)
 dx=np.median((q-p)[idx],1);start=np.float32(pick+dx)
 lk=dict(winSize=(31,31),maxLevel=2,criteria=(3,48,.005),flags=cv.OPTFLOW_USE_INITIAL_FLOW)
 uv,status,res=cv.calcOpticalFlowPyrLK(a,b,pick,start,**lk)
 pu,status2,res2=cv.calcOpticalFlowPyrLK(b,a,uv,pick.copy(),**lk)
 fb=np.linalg.norm(pu-pick,axis=1)
 ok=(status[:,0]>0)&(status2[:,0]>0)&(fb<.5)&(res[:,0]<8)&(np.abs(err(F,pick+.5,uv+.5))<3)&(dist[:,0]<120)
 print('flow',sum(ok),'of',len(ok),'residuals',np.percentile(res[:,0],[5,50,90]))
 u=(pick[ok]+.5).astype(float);v=(uv[ok]+.5).astype(float)
 f,k=fitF(u,v,1.1)
 print('F flow',np.percentile(abs(err(f,u,v)),[25,50,80,95]),sum(k))
 # Separate the held-out checks before any refinement.
 j=np.arange(len(u));val=((u[:,0]//130+2*(u[:,1]//130))%5==1)
 F2,mask=fitF(u[~val],v[~val],1)
 print('reserved nominal',np.percentile(abs(err(F2,u[val],v[val])),[25,50,80,95]),len(u[val]))
 np.savez(A/'tracks.npz',u=u,v=v,res=res[ok,0],fb=fb[ok],val=val,F=F2)
 table(A/'tracks.csv','x_wide,y_wide,x_close,y_close,forward_backward,photometric,check',np.c_[u,v,fb[ok],res[ok,0],val])
if __name__=='__main__':
 night()
 sift(gray('low'),gray('high'),'lake')
