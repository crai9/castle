from solid7 import *
def surf(g,key,w=1600):
 m,w,h=cam5(key,w)
 f,d=raster_faces(g,m,w,h)
 idx=np.r_[g['ids'],-1][f];labels=np.r_[g['names'],np.array(['Sky'])]
 return labels,idx,d,m
def counts(g,key='winter',w=1600):
 labels,idx,d,m=surf(g,key,w)
 return labels,idx
def compare(names):
 tt={n:detail(n)for n in names}
 for key in ['winter','below','above']:
  base,idx=counts(tt[names[0]],key,1683)
  for tag,g in list(tt.items())[1:]:
   names2,ij=counts(g,key,1683)
   if key=='winter':
    moves={}
    for k in ['R3_Observatory','R3_Chimes','R3_Rotunda','R3_ChimeLink','R3_Mid','R3_S04','R3_Belfry','R3_Watch','R3_StairHouse']:
     mask=np.char.startswith(names2,k)[ij]
     if not mask.any():continue
     moves[k]=dict(Counter(base[idx[mask]]).most_common(5))
    for k in [s for s in base if any(ss in s for ss in ['Step','Stair','Crossing','Bridge','Walk'])]:
     mask=(base==k)[idx]
     if mask.sum()<30:continue
     moves[k+' '+str(mask.sum())]=dict(Counter(names2[ij[mask]]).most_common(5))
    if tag==names[-1]:print(moves)
    dump(M/('occlusions-'+tag+'.json'),moves)
   else:
    mask=(base=='Sky')[idx]&(ij!=-1)
    if mask.any():print(key,tag,'sky',mask.sum(),mask[:190].sum(),np.where(mask)[0].min(),Counter(names2[ij[mask]]).most_common(5))
def seek():
 t=detail('Lantern7')
 for n in ['higher30','high','lake26','low','autumn','up']:
  nm,ij,dep,m=surf(t,n,2400)
  w,h=dep.shape[::-1]
  print(n,w,h)
  points=[(2385,884),(2399,893),(123,475),(663,512),(590,600),(703,615),(880,645),(2290,846),(2180,826),(1891,804)]if n in ('higher30','high')else [(408,910),(492,885),(612,850),(2224,893),(2390,976)]
  if n=='up':points=[(1310,1686),(1310,1643),(1192,1638)]
  if n=='autumn':points=[(2145,1379),(2219,783),(1859,964)]
  for x,y in points:
   a=np.linalg.inv(m[[0,1,3],:3])@((np.r_[2*(x+.5)/w-1,1-2*(y+.5)/h,1]/dep[y,x])-m[[0,1,3],3]) if dep[y,x]>0 else np.zeros(3)
   print(x,y,str(nm[ij[y,x]]),a.round(2))
if __name__=='__main__':compare(['J','Shore7','Court7','Lantern7']);seek()
