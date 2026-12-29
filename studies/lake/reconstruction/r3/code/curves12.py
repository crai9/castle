from walls12 import *
GROUPS={
'fore':'ForeMid ForeMidBench LowMid LowMidBench Verge WestShelf Niche',
'back':'West WestButt WestTerrace Rake Inner Rib',
'walk':'Flight Curtain CurtainTurn CurtainWalk CurtainLow CurtainBack',
'road':'Bend Spur ShelfFin',
'upper':'Upper UpperCoping UpperCopingBlock UpperJoint UpperJointCap UpperShoe UpperShoeCourse Head UpperReturn',
'lower':'LowerBalcony LowerBalconyCap LowerPlinth LowerPlinthCap BalconyBracket BalconyWatch BalconyWatchHead MiddleWatch UpperSpur',
'neck':'Turn Scroll Break Stop',
'keep':'keep',
'old':'old'
}
def ctrl12(d):return {f:float(v)for k,v in d.items()for f in GROUPS[k].split()}
def curve12():
 r={}
 for k in GROUPS:
  r[k]=[]
  for s in (.125,.25,.375,.5,.66,.8,.94,1.):
   c=ctrl12({k:s})
   g=geom12(c)
   r[k].append(summary12(g,c,k+str(s)))
  dump(study12/'curves12.json',r)
if __name__=='__main__':curve12()
