from projections3 import *
import cv2
from solve3 import tips,opaxis
def slopes(n):
 im=cv2.imread(str(files[n]),0)
 reg={'low':[(4130,150,4760,890),(5410,129,5930,773),(6610,490,6811,1084),(6830,996,7350,1321)], 'high':[(4170,190,4730,716),(4910,145,5360,688),(5820,398,5950,982),(5960,820,6320,1150)],'ivy':[(285,289,455,721),(480,0,985,709),(1550,140,2570,1210)],'autumn':[(368,450,522,621),(656,350,755,600),(893,470,969,637)],'up':[(480,1150,746,1460),(718,985,879,1386),(1446,281,1921,918)]}[n]
 res=[]
 for x,y,x1,y1 in reg:
  a=cv2.createCLAHE(clipLimit=1.6,tileGridSize=(6,6)).apply(im[y:y1,x:x1])
  l=cv2.createLineSegmentDetector(0).detect(a)[0].reshape(-1,4)
  dx,dy=(l[:,2:]-l[:,:2]).T
  s=dx/(dy+1e-9);ok=(abs(dy)>27)&(abs(s)<.18)
  mid=(x+x1)*.5,(y+y1)*.5
  obs=np.repeat(s[ok],np.rint(abs(dy[ok])).astype(int));expect=opaxis(n,cam[n],mid)
  if len(obs):
   vals=np.percentile(obs,[25,50,75]);print(n,mid,ok.sum(),vals.round(3),expect.round(3))
   res.append([*mid,vals[1],max(0.015,(vals[2]-vals[0])*.66),int(ok.sum())])
 return res
if __name__=='__main__':
 dump(M/'slopes4.json',{n:slopes(n)for n in ['low','high','ivy','autumn']})
