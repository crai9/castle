from palm3 import *
from register3 import observations
W=L['world_landmarks']
def measures(n):
 if old.get(n,n) in L['source_uv']:
  pts=L['source_uv'][old.get(n,n)]
  return [(k,np.array(W[k]),np.array(xy))for k,xy in pts.items() if k in W]
 return list(zip(*observations(n)))
if __name__=='__main__':
 for n in ['low','high','above','below','winter','ivy','autumn','wide']:
  print(n,size[n])
  for k,xyz,uv in measures(n):
   print(k,*[int(x) for x in uv],'=>',*(round(v) for v in pixel(n,cam[n],xyz)-uv))
 print('positions',L['group_pivots'])
