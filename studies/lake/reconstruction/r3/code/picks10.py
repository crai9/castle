from orient10 import *
from geom3 import topmap
from read8 import surf
from collections import Counter
trial=read(fitRoot/'oriel.json')['8-0']
eye=np.array(trial['camera']);shape=np.array(trial['shape'])
def idmap(g,n,p,vbox=None,step=70):
 ids,d=crop3(n,p,vbox,size[n][0]if vbox is None else vbox[2]-vbox[0],g)
 count=Counter(ids.ravel())
 rec=[]
 keys=[]
 for i,k in count.most_common():
  if i<0 or k<1200:continue
  name=str(g['names'][i])
  q=indices(g,name);v=g['v'][q]
  v0,v1=v.min(0),v.max(0)
  y,x=np.nonzero(ids==i)
  rec.append([name,k,x.min(),y.min(),x.max(),y.max(),*v0,*v1,np.median(1/d[y,x])])
  keys.append(i)
 names={k:'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'[i%62]for i,k in enumerate(keys)}
 print(n,'\n'.join(''.join(names.get(i,' ')for i in t)for t in ids[step//2::step,step//2::step]))
 for row,i in zip(rec,keys):
  if row[0].startswith('R3_Range_'):continue
  print(names[i],row[0],row[1],np.array(row[2:6]),np.round(row[6:],1))
 table(fitRoot/(n+'-visible.csv'),'object,pixels,u,v,U,V,x,y,z,X,Y,Z,distance',rec)
 return ids,d
def atz(u,v,z,p=eye):
 r=rays('ivy',p,np.array([u,v]),False)
 return p[:3]+r*(z-p[2])/r[2]
def wall(u,v,pt,d,p=eye):
 t=np.array([-d[1],d[0]])
 ray=rays('ivy',p,[u,v],False)
 return p[:3]+ray*((pt-p[:2])@t)/(ray[:2]@t)
if __name__=='__main__':
 g=detail('Quay9B')
 diag(g,'align10',n,eye,w=1418)
 u=np.array([.941,-.34]);cx=np.array([18.2,119.1])
 po={}
 for z in [91.,89.,86.,83.,80.,77.,74.,70.]:
  a,b=atz(0,1116,z),atz(1505,1043,z)
  print('ridge',z,a.round(2),b.round(2),'run',(b-a).round(2))
  po[str(z)]=b
 topmap(g,'oriel10',[0,70,74,148],14,po)
 idmap(g,n,eye,step=80)
 print('MIDDLE')
 for k in g['names']:
  if k.startswith('P4_') or 'Keep'in k:
   v=g['v'][indices(g,k)]
   print(k,len(v),v.min(0).round(2),v.max(0).round(2))
