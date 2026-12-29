from bay4 import *
from plant3 import suit,follow_cards,originalplants
from green3 import verts,batch,groups3
from collections import Counter
def find(g,save=False):
 trees=dict(np.load(M/'J-trees.npz'));f=Field(g,bed);old=Field(detail(),bed)
 existing=originalplants()
 rows=[]
 for k,q,t in verts(trees):
  a,b,c=q.T;s=((a>-211)&(a<141)&(b>-430)&(b<-56))|((a>-190)&(a<64)&(b>-64)&(b<389))
  if not s.any():continue
  if k in existing:continue
  v=q[s][::max(1,int(s.sum()/15000))]
  d=f(v)-old(v)
  if abs(d).max()>.09:
   rows.append((k,*q.min(0).round(1),*q.max(0).round(1),round(d.min(),1),round(d.max(),1)))
   if save:
    existing[k]=q
    if 'Leaves' not in k:existing[k+'_f']=t
 print('extra',len(rows),Counter(k.split('_')[2][0:6]for k,*_ in rows).most_common(12))
 if save:
  print('writing')
  table(M/'additional.csv','name,x,y,z,X,Y,Z,min,max',rows)
  np.savez(M/'complete4.npz',**existing)
 for row in rows[:8]:print(*row)
if __name__=='__main__':find(full4(),True)
