"""Bedrock outcrops keyed into the exposed shoulders. All masses use world metre elevations."""
from screen4 import *
from scipy.spatial import cKDTree
def scar(b,c,axis,r,s,h,tilt,rng,mat,tag,base,decor=False):
 # A quarried joint plane with a sheared crest and a buried heel. Positive local x points upslope.
 x,y,z=c
 q=np.array([[-.98,-.58],[-.77,-.96],[.28,-1.],[.99,-.54],[.92,.67],[.37,.98],[-.60,.97],[-1.,.39]])
 q+=rng.uniform(-.087,.087,q.shape);q*=np.array([r,s])
 uv=np.array([axis,[-axis[1],axis[0]]])
 height=rng.uniform(-.13,.17,8)*h+q@np.array([.139,.072])
 tip=rng.uniform(-.19,.24)*s
 layers=[]
 # strata follow a common accumulated dip to reduce repetitive round boulders.
 for t,scale,offset in [(0.,.84,.32),(.31,1.03,-.008),(.82,1.,-.085),(1.,rng.uniform(.64,.87),.099)]:
  pts=(q*scale+np.array([offset*r+tilt*(t-.5),t*tip])+rng.uniform(-.053,.053,(8,2))*min(r,s))@uv+c[:2]
  zz=(z-base)+(h+base)*t+height*(.2+t*.66)
  layers.append(np.c_[pts,zz])
 b.layers(tag,mat,layers,decor=decor)
def clusters(g,grey=False,report=False):
 rng=np.random.default_rng(3127)
 soil=Field(g,bed)
 walls=Field(g,lambda k:not bed(k) and not k.startswith(('L2_','STUDY_Ground_','STUDY_Foliage_')))
 b=Store(grey);b.tag='TER_R3'
 seeds=[];regions=[]
 # x left to right, y south to north. Distribution weights are in metres, shared across all views.
 for label,x,X,y,Y,n,r,s,ar,low,hi in [
  ('Headland',-110.,-48.,-38.,87.,399,1.15,3.6,1.26,11.,61.8),
  ('Deep',-110.,-47.,-34.,47.,80,2.41,4.31,1.76,14.,59.),
  ('Headland',-95.,-42.,77.,164.,175,.72,2.21,1.31,16.,58.),
  ('Field',-76.,2.,167.,330.,845,1.15,3.77,1.39,14.,65.),
  ('Field',-85.,8.,179.,286.,152,.51,1.97,1.56,14.,65.),
  ('Heel',-146.,-80.,-154.,-12.,548,.95,3.33,1.15,-2.7,15.),
  ('Heel',-156.,-103.,-51.,161.,636,.78,2.92,1.39,-2.1,12.5),
  ('Heel',-102.,-51.,-165.,-102.,170,.72,2.59,1.3,-1.7,6.3),
  ('Needles',-118.,-52.,-25.,59.,310,.41,1.46,1.21,11.,63.),
  ('Pool',-121.,-81.,-137.,-71.,118,.89,2.68,1.42,2.,14.),
  ('Estuary',-111.,114.,-213.,-183.,183,.62,2.64,1.32,-1.5,3.4),
 ]:
  xy=rng.uniform([x,y],[X,Y],(n,2));z,names,slope=soil(xy,True)
  delta=np.eye(2)*.84
  up=np.column_stack([(soil(xy+pt)-soil(xy-pt))/1.68 for pt in delta])
  slope=np.linalg.norm(up,axis=1)
  U=up/np.maximum(.0001,slope[:,None])
  fluct=irregular(*xy.T)+.46*np.sin(.21*xy[:,0]+.12*xy[:,1])
  rd=rng.uniform(r,s,n)*np.clip(1+.224*fluct,.65,1.4)
  across=rd*rng.uniform(.74,ar,n)
  height=rd*rng.uniform(.54,1.56,n)*(1+.29*np.clip(slope-.68,0,3))
  height*=.74 if label in ('Heel','Pool','Estuary')else 1.
  height=np.minimum(height,65.42-z)
  mask=(z>low)&(z<hi)&(height>.25)
  mask&=slope>.003
  if label not in ('Heel','Pool','Estuary'):
   mask&=(slope>.5+.18*fluct)&(slope<13)
  else:
   # Keep the lake outline and the dry landing at the head of the stair.
   mask&=(z>-.45-rd*.35)&(z+height>-.14)
  if label=='Heel':mask&=(z<9.)|(slope>.5)
  if label=='Deep':height*=1.14
  if label=='Field':
   mask&=(xy[:,0]<-6)|(xy[:,1]>238.)
   mask&=(lowerpath(*xy.T)<.005)
   a,d=p3.local(xy).T
   mask&=footprint(a,d)>rd*1.58+1.2
   mask&=np.linalg.norm(xy-TEST['up'][:2],axis=1)>8.36
  for direction in np.vstack(([[0.,0.]],ringpoints(8,1.))):
   take=xy+direction*np.maximum(rd,across)[:,None]*1.15
   mask&=walls(take)<-1.
  # Keep stadium and tower silhouettes clear of stray stone.
  near=np.c_[xy,z+height];mask&=np.minimum(shelter('low',near),shelter('high',near))>-41.
  if report:print(label,int(mask.sum()),float(np.median(height[mask])) if mask.any()else 0)
  for j in np.flatnonzero(mask):
   c=near[j].copy();h=height[j];c[2]-=h
   rr,ss=rd[j],across[j]
   sample=(label,c.copy(),rr,ss,h,slope[j],names[j]);seeds.append(sample)
   a=np.arctan2(*U[j,::-1])+rng.normal(0,.23);axis=plane(a)[0]
   base=np.maximum(.49,.55*h+min(slope[j],3.)*.36*rr)
   mat=rng.choice(['crag','stonebed','rock'],p=[.45,.29,.26])
   scar(b,c,axis,rr,ss,h,rng.uniform(-.19,.46)*rr,rng,mat,label,base,label=='Needles')
   if label in ['Deep','Field','Headland'] and rr>1.17:
    # Adjacent slipped strata share a grain. Anchor them to this same block.
    for sub in range(rng.integers(1,4)):
     along=rng.uniform(-.73,.73)
     d=c.copy();d[:2]+=np.array([axis[1],-axis[0]])*along*ss+axis*rr*rng.uniform(-1.21,-.76)
     vert=rng.uniform(-.84,.11);d[2]+=vert*h
     scar(b,d,axis,rr*rng.uniform(.39,.72),ss*rng.uniform(.34,.81),h*rng.uniform(.48,1.06),.28*rr,rng,mat,'Scree',base*.75,True)
   elif rng.random()<.75:
    for sub in range(rng.integers(1,4)):
     d=c.copy();d[:2]+=np.array([axis[1],-axis[0]])*rng.uniform(-.87,.87)*ss+axis*rr*rng.uniform(-1.07,-.81)
     d[2]-=rng.uniform(0,.55)*h
     scar(b,d,axis,rr*.44,ss*.48,h*rng.uniform(.32,.72),.31*rr,rng,mat,'Talus',base*.71,True)
 rows=[(s,*c,r,d,h,sl,n)for s,c,r,d,h,sl,n in seeds]
 return b,rows
def preview(tag='crop4',mode='arcade'):
 g=full4(mode)
 b,rows=clusters(g,False,True);table(M/(tag+'-rocks.csv'),'zone,x,y,z,r,s,h,grade,soil',rows)
 t=combine(g,b.model());print('added',len(rows),len(t['f'])-len(g['f']))
 for n,box in [('low',[1970,0,5900,3210]),('high',[1620,0,5050,2670]),('up',None),('36',None),('autumn',None)]:
  diag(t,tag,n,TEST[n],w=978 if n in ['low','high','36'] else 735,box=box)
if __name__=='__main__':preview(*sys.argv[1:])
