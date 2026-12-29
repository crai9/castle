"""East wing and keep. Compare the established silhouette against trial upper works at their true scale."""
from lens12 import *
from read8 import surf
from guard9 import *
keys12=('STR_EastConicalTower','STR_EastGothicWing','STR_EastSpireTower','STUDY_Skyline_EastLanterns','STUDY_Skyline_EastRange','STR_MachicolatedKeep','STUDY_Court_MachicolatedKeep','STR_RoundGrandTower','STUDY_Skyline_RoundTower','STR_ClockBellTower','Rear_Bell','Rear_BelfryCrown','Rear_BelfryDressings','STUDY_Skyline_ClockAndLanterns')
def active12(k):return part(k)in keys12
@lru_cache(None)
def east12():
 return select(detail('J'),active12)
@lru_cache(None)
def fix12(n):
 mat,w,h=cam5(n,1683)
 base,old=counts(detail('Gate11'),n,w)
 projected=select(detail('Gate11'),lambda k:not active12(k))
 f,d=raster_faces(projected,mat,w,h)
 return mat,w,h,old<0,f<0
def score12(t,n):
 m,w,h,x,y=fix12(n);f,d=raster_faces(t,m,w,h)
 p=(f<0)&y;lost=x&~p;gain=~x&p
 return dict(lost=lost.sum(),top=lost[:190].sum(),returned=gain.sum(),change=(p!=x).sum())
def trial12(d):
 move,piece=H11(d)
 t=updated(east12(),'arcade',False,move)
 s={n:score12(t,n)for n in ['below','above','winter','autumn','up']}
 delta=d[:10]-d11[:10];c={}
 for n in ['below','above','ivy','autumn',*lake]:
  p=cam0[n]if n in lake else eye if n=='ivy'else TEST[n]
  k,x,y=put(n,delta);err=pixel(n,p,x)-y
  groups=np.array([j.startswith(('East','Keep ','Bell','Belfry','Drum'))for j in k])
  c[n]=dict(zip(k,err))
 return s,c,t
dT=np.array([0.,-.7,-1.6,-2.6])
def alts12():
 # Measured lawn section through eastern spire roughly dx/dy=0.5 dz/dy=0.49.
 alts=[('hold',0.,0.,0.,0.,0.,0.),('top',0.,0.,0.,1.86,-1.45,-1.9)]
 for gap in [3.8,5.83,7.71,9.6,11.1]:
  for slope in [.30,.411,.462,.511]:
   for z in [-2.13,-.51,.62,1.28,1.98,2.64]:
    alts.append((str(len(alts)),gap*slope,gap,z,2.15,-1.71,-2.23))
 return alts
def make12(v):
 name,x,y,z,h,u,w=v
 d=d11.copy();d[5:8]=[x,y,z];d[9]=h;d[0]+=u;d[4]+=w
 return d
def batch12():
 cases=[]
 for val in alts12():
  d=make12(val);s,c,t=trial12(d)
  subset=['East cone','East spire','East gable']
  def rms(n,k):return np.mean([np.linalg.norm(c[n][a])**2 for a in k if a in c[n]])**.5
  res=[rms(n,subset)for n in ['below',*lake]]
  row=[*val,*[s[n][k]for n in ['below','above','autumn']for k in ('top','lost','returned')],*res,rms('below',['Keep SW','Keep SE'])]
  cases.append(row)
  if val[0]in ('hold','top','23','52','97'):print(*row[:11],np.round(row[-4:],1).tolist(),flush=True)
 table(study12/'east12.csv','case,x,y,z,h,u,w,Ltop,Llost,Lret,Atop,Alost,Aret,Ttop,Tlost,Tret,lawn,low,high,keep',cases)
if __name__=='__main__':batch12()
