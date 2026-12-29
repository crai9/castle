from solid7 import *
from geom3 import diag,topmap
lamp={'low':np.array([[1484,2851],[1514,2851],[1553,2852],[1598,2852],[1630,2853],[1672,2853.]]),
      'high':np.array([[1758,1957],[1782,1964],[1805,1961],[1847,1960],[1908,1956],[1968,1954.]])}
rock={'low':np.array([[1511,2850],[1550,2718],[1617,2660],[1680,2640],[1740,2460],[1786,2421]]),
      'high':np.array([[1707,1950],[1731,1860],[1790,1791],[1870,1763],[1928,1690],[1995,1666]])}
def solve(d,poses=TEST):
 p,g,t,s=tri('low',poses['low'],'high',poses['high'],d['low'],d['high'])
 print(np.c_[p,g,t,s].round(2))
 print('low error',np.round(pixel('low',poses['low'],p)-d['low']),'high error',np.round(pixel('high',poses['high'],p)-d['high']))
def water():
 for u in [1.,1.6,2.2,2.61]:
  h=TEST['high']
  r=rays('high',h,lamp['high']);pl=h[:3]+r*((u-h[2])/r[:,2,None])
  print('water',u,'endpoints',pl[[0,-1]].round(1),pixel('low',TEST['low'],pl)[[0,-1]].round(1))
def site(t):
 s=Field(t,bed)
 for y in [190,210,230,250,270,290,310,330]:
  pts=np.array([[x,y]for x in range(-158,-96,4)]);print(y,s(pts).round(1))
 x=t['v'][indices(t,'R3_Field_Foot')]
 print('foot',x.min(0),x.max(0))
if __name__=='__main__':
 solve(lamp);solve(rock);water();t=detail('Lantern7');site(t)
 topmap(t,'quay8',[-175,-75,160,340],6)
