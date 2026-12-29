"""Make a free shaft under the full arch and transfer the casting and yoke to the southern pair of piers."""
from east11 import *
def bellcase(case=0):
 return [
  [-.61,-3.81,.565,104.01], # south
  [ .78, 3.81,.556,104.95], # north
  [.10,-3.80,.552,104.119],
  [-.11,3.81,.566,104.47]][case]
def belltower(k,v,sel,d,width,grey,case):
 n=part(k)
 result=effect11(k,v,sel,d,width,grey)
 if result is None:return
 c=station(d);w,sel,k=result
 z=v[:,2].astype(float);a=v[:,:2]-original
 x,y,s,h=bellcase(case)
 base=c+[x,y]
 if n=='Rear_Bell':
  w[:,2]=h+(z-115.79)*s
  w[:,:2]=a*s+base
  return w,sel,k
 # Read the lowest and highest points on the socket, then adapt the posts to the arch and the roof.
 lo=106.60+d[3];lintel=lo+9.19
 top=132.29+d[3]+d[4]
 levels=np.array([63.2,68.25,90+d[3],99.5+d[3],103.+d[3],lo,lo+.7,h-.321,h+.142,lintel,lintel+.948,lintel+1.825,top,top+9.])
 t=np.array([63.2,68.25,90.,99.5,103.,106.6,107.3,113.51,115.69,117.,118.6,119.72,132.29,149.])
 assert np.diff(levels).min()>.09,(levels,d)
 w[:,2]=np.interp(z,t,levels)
 if k=='STR_ClockBellTower':
  if grey:
   assert len(w)==633
   j=slice(553,625)
   assert np.min(v[j,2])>110.1 and np.max(v[j,2])<115.
   w[j,:2]=a[j]*s+base
   w[j,2]=h+(z[j]-114.6)*s
   j=slice(625,633)
  else:
   assert len(w)==280
   j=slice(272,280)
  w[j,0]=a[j,0]+c[0]
  w[j,1]=a[j,1]*.612+base[1]
  w[j,2]=h-.051+(z[j]-z[j].min())*.613
 if n=='Rear_BelfryDressings':
  # Put the ordinary knee braces under the side beams without flattening them.
  j=(z>=113.05)&(z<116.0)
  w[j,2]=h-.031+(z[j]-115.66)*.763
 if n in ('Rear_BelfryCrown',)or(grey and k=='STR_ClockBellTower'):
  j=z>118.49
  if grey:j[:272]=False
  w[j,:2]=a[j]*width/4.90+c
  # Match the main finial to the detail on the layout. The body has a raised roof above the dormer.
  if grey:w[544:553,2]=np.where(z[544:553]>130.,top,w[544:553,2])
 return w,sel,k
def shape11(b,d,grey,width,case):
 for k in list(b.data):
  if k.startswith(('R3_OpenBell_Gantry','R3_OpenBell_Pin')):del b.data[k]
 c=station(d);x,y,s,h=bellcase(case)
 b.select('OpenBell')
 # The clasp and axle lie outside the full stair envelope. The yoke bears on both corner piers.
 for side in [-1.,1.]:
  q=c+[3.32*side,y]
  b.block('Stock','wood',q,h-.346,h-.035,.912,.698)
  b.block('Collar','iron',q,h-.397,h+.356,.12,.531,0.,True)
 for side in [-1,1]:
  q=c+[x+.271*side,y]
  b.block('Collar','iron',q,h-.187,h+.369,.083,.514,0.,True)
 return b
def plan11(d=DG,leaves=False,case=0,kind='shaft',width=4.436,ctor=concept10):
 fn,parts=ctor(d[:10],leaves=leaves)
 def move(k,v,grey,m):
  w,sel,n=fn(k,v,grey,m)
  if w is None:return w,sel,n
  y=belltower(k,v,sel,d,width,grey,case)
  return y if y is not None else (w,sel,n)
 def forms(grey):
  a=parts(grey)
  a[3]=shape11(bodies11(a[3],d,grey,kind,width),d,grey,width,case)
  return a
 return move,forms
def replace11(g,move,parts,tag='J'):
 # Independent rebuild of the eastern buildings alone for siting studies. Preserve the frozen rest.
 def east(k):return k.startswith(('R3_Watch_','R3_Transverse_','R3_ClockCourt_','R3_BelfryFoot_','R3_OpenBell_','R3_StairHouse_','R3_NorthSpiral_','R3_HighCrown_')) or part(k) in ('STR_ClockBellTower','Rear_BelfryCrown','Rear_Bell','Rear_BelfryDressings','STUDY_Skyline_ClockAndLanterns','STR_BellTowerTurret','STR_RoundGrandTower','STUDY_Skyline_RoundTower','STR_EastConicalTower','STR_EastGothicWing','STR_EastSpireTower','STUDY_Skyline_EastLanterns','STUDY_Skyline_EastRange','STR_MachicolatedKeep','STUDY_Court_MachicolatedKeep')
 ext=updated(select(detail(tag),east),'arcade',False,move)
 extra=parts(False)[3].model()
 return combine(select(g,lambda k:not east(k)),ext,extra)
H0=np.array([-10.842,-5.124,-18.825,-9.369,-4.237,0.,0.,0.,0.,0.,35.462,-4.221,95.03])
def bellmeasure(t,el,printit=True):
 labels=['Rear_Bell','STR_ClockBellTower','R3_Watch_','R3_Watch_Finial','STR_TallGrandTower','STUDY_Skyline_ClockAndLanterns','Rear_BelfryCrown']
 info={}
 for n in ['below','ivy','autumn','low','high','winter']:
  p=el[n];ww=int(size[n][0])
  regions={'ivy':[0,28,987,708],'autumn':[555,190,1270,720],'low':[4920,0,7420,1450],'high':[4285,0,7140,1325],'winter':[797,19,2245,1221],'below':[960,0,1661,320]}
  a=regions[n]
  idx,dpt=crop3(n,p,a,a[2]-a[0],t)
  z=np.r_[t['names'],np.array(['Sky'])]
  vals={}
  for k in labels:
   iy,ix=np.nonzero(np.char.startswith(z,k)[idx])
   if len(ix):
    vals[k]=dict(count=len(ix),center=[ix.mean()+a[0],iy.mean()+a[1]],bounds=[ix.min()+a[0],iy.min()+a[1],ix.max()+a[0],iy.max()+a[1]])
  info[n]=vals
  if printit:print(n,[(k,int(vals[k]['count']),np.round(vals[k]['center']).astype(int).tolist())for k in labels[:3]if k in vals])
 return info
def screen11(t,name,el):
 dump(study/(name+'-measure.json'),bellmeasure(t,el))
 data=prepare(t)
 for n in ['below','ivy','low','autumn']:
  rect={'below':[1180,0,1360,170],'ivy':[179,70,510,701],'low':[6015,0,7181,1188],'autumn':[670,336,1050,659]}[n]
  m,u,v=frustum(n,el[n],rect,500 if n!='ivy'else 360)
  im,alpha=project(t,data,m,u,v)
  Image.fromarray(im).save(R/'pilots'/f'{name}-{n}.png')
el={**TEST,**cam0,'ivy':eye}
if __name__=='__main__':
 for i in (0,1,2,3):
  gg=replace11(dict(np.load(M/'H3-raw.npz')),*plan11(d=H0,case=i))
  verify(gg,H0,4.436)
  screen11(gg,'Bell'+str(i),el)
