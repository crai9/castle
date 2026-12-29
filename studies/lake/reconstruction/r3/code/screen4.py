from forest4 import *
from green3 import replace_forest
import plant3
from locus4 import occlusion
from plant3 import wholechanges,rangeTop
TEST=cams4('arcade')
def shelter(n,xyz):
 # Native, unscaled lower envelope of near-slope canopy, separate from distant mountain skyline.
 eye=TEST[n];uv=pixel(n,eye,xyz)
 if n=='low':
  knots=[1350,1510,1580,1640,1700,1750,1770,1840,1900,1960,2020,2070,2110,2150,2210,2300,2400,2500,2590,2720,2820,2900,2950,3030,3110,3170,3265,3330,3410,3500,3630,3700,3800,3920,4070]
  edge=[2710,2700,2690,2670,2650,2610,2580,2540,2470,2450,2440,2420,2380,2310,2260,2240,2228,2227,2210,2150,2040,2000,1970,1920,1846,1720,1565,1481,1401,1304,1170,1120,1050,962,880]
  zt=np.interp(uv[:,0],knots,edge)
  near=(xyz[:,1]<186.)&(xyz[:,0]>-199)
  # guard the western flank at the crown only where there is real foreground.
  env=ease(131.,85.,xyz[:,1])*np.interp(uv[:,0],[2777,2840,3000,3150,3450,3640,3680],[0,40,113,132,129,70,0],left=0,right=0)
  zt+=env
 else:
  knots=[1480,1740,1840,1910,1975,2050,2240,2320,2420,2520,2770,2940,3030,3123,3182,3240,3280,3340,3380,3460,3515,3610,3675,3760,3970]
  edge=[1930,1940,1940,1942,1965,1960,1890,1790,1660,1510,1480,1470,1443,1460,1327,1246,1193,1059,939,841,774,737,714,689,673]
  zt=np.interp(uv[:,0],knots,edge)
  near=(xyz[:,1]<174.)&(xyz[:,0]>-225)
  zt-=155.*ease(3180.,3320.,uv[:,0])*ease(112.,154.,xyz[:,1])
  zt+=ease(110.,22.,xyz[:,1])*np.interp(uv[:,0],[3100,3150,3460,3560,3670],[0,67,161,90,0],left=0,right=0)
 inside=near&(uv[:,0]>knots[0])&(uv[:,0]<knots[-1])&(xyz[:,1]>-145.)
 return np.where(inside,uv[:,1]-zt,400.)
def planted(mode):
 # Consensus foliage envelope. These checks are projections only; they never alter the camera.
 plant3.headroom=shelter
 crown3.cam=TEST
 crown3.active=mode=='arcade'
def alltrees(t,v,mode):
 f=replace_forest(dict(np.load(M/'J-trees.npz')),v)
 t=combine(t,selectbox(f,-228,184,-392,505),mountains())
 return t
def run(mode,tag,reset=True):
 planted(mode)
 t=full4(mode)
 if reset:v,rec=forest4(t,mode,tag)
 else:v=dict(np.load(M/(tag+'-forest.npz')))
 g=alltrees(t,v,mode)
 for n in ['low','high','autumn','36','37','up','below','winter','wide']:
  nm,ids,d=plantmap(g,n,tag,TEST[n],w=1120 if n in ['low','high'] else 730)
  if n in ['low','high']:
   for j in ['R3_Field','West_S01','West_S02','R3_Suns','R3_Porch','R3_Head']:
    e=nm[ids];sel=np.char.startswith(nm,j)[ids]
    a,_=crop3(n,TEST[n],None,1120,t)
    print(n,j,sel.sum(),'of',np.char.startswith(nm,j)[a].sum())
if __name__=='__main__':run(*sys.argv[1:])
