"""Reopened joint study checks. Distinguish silhouettes, visibility and actual stone positions."""
from ward14 import *
import view13 as vs
def choices14():
 vs.install10()
 for n in [*TEST,'lake26','higher30','lowbend','highbend','ivyring','lowwater','highwater']:
  name=vs.namebase.get(n,n)
  if n in ['lake26','higher30']:name='low' if n=='lake26'else 'high'
  p=vs.gate[n] if n in vs.gate else poses[name] if name in locked else TEST[name]
  yield n,name,p
def visible14(g,t,keys=('R3_Screen',),area=1620,shots=None):
 data={}
 for n,name,p in (choices14()if shots is None else shots):
  w=min(int(size[name][0]),area)
  matrix=frustum(name,p,None,w)
  def hit(v):
   f,d=raster_faces(v,*matrix)
   nv=np.r_[v['names'],np.array(['sky'])]
   ids=np.r_[v['ids'],-1][f]
   keep=np.array([k!='sky'and not bed(k)and not k.startswith(('L2_','STUDY_Ground_','STUDY_Foliage_'))for k in nv])[ids]
   return nv,ids,keep,d
  a,i,qa,dt=hit(t);b,j,qb,do=hit(g)
  yes=np.array([s.startswith(keys)for s in a])[i]
  visible=Counter(a[i[yes]].tolist())
  changed=Counter(b[j[yes]].tolist())
  take=yes&qb
  rec=dict(width=w,height=yes.shape[0],new_sky=int(np.sum((i<0)&(j>=0))),sky=int(np.sum(yes&(j<0))),structure=int(take.sum()),new=int(yes.sum()),visible=visible,behind=changed)
  data[n]=rec
  print(n,rec['new'],rec['sky'],rec['structure'],changed.most_common(6),flush=True)
 return data
def spiral14(g,X):
 # Clearance over the three radial stations on all 53 treads. An overhead surface is sought on both shells too.
 k=select(g,lambda k:k.startswith('R3_ScreenEast'))
 tri=k['v'][k['f']];q,d=turn14(X);heights=[];heads=[]
 for z in np.unique(q[:,2]):
  pts=q[q[:,2]==z]
  k1=tri[:,:,2].min(1)>z+.001
  w=Field(dict(v=k['v']*[1.,1.,-1.],f=k['f'][k1],ids=k['ids'][k1],names=k['names']))(pts,True)
  heights.extend(-w[0]-z);heads.extend(w[1].tolist())
 print('headroom',round(min(heights),4),heads[np.argmin(heights)])
 assert min(heights)>2.4
 return dict(headroom_min=min(heights),overhead=heads,clearance=heights,samples=len(heights),run_at_mid=d[d[:,2]==1.695,3],rise=.18,width=2.567-.82)
def uppermarks14(g,X,emit=True):
 # Reconstruct the eight actual openings from the triangulated faces.
 phi,c,u,t,a,b=stations(X)
 names={'R3_ScreenCourt_LanternWalk','R3_ScreenCourt_Lights'}
 v=g['v'][indices(g,'R3_ScreenCourt_LanternWalk')]
 v=v[(v[:,2]>v[:,2].min()+.02)&(v[:,2]<v[:,2].max()-.02)]
 rows=[]
 for j in range(8):
  p=c+(j-3.5)*X[4]*u
  l=v[(abs((v[:,:2]-p)@u)<.779)&(abs((v[:,:2]-p)@t+X[7])<.001)]
  assert len(l)>8
  r=np.r_[(l[:,:2].max(0)+l[:,:2].min(0))*.5,(l[:,2].max()+l[:,2].min())*.5]
  rows.append(r)
 q=np.array(rows);pitch=np.linalg.norm(np.diff(q,axis=0),axis=1)
 assert abs(pitch-X[4]).max()<.002
 err={}
 with open(E13/'architecture4/curtain_transfer.csv') as f:ref=list(csv.DictReader(f))
 for id in ['L','H','A']:
  n=orig13[id]
  observed=np.array([[float(r['target_x']),float(r['target_y'])]for r in ref if r['fit']=='LH'and r['view']==id])
  for code in ['P','H','D1']:
   p=rigs13()[code][n];xy=pixel(n,p,q)
   if len(observed)!=len(q):continue
   d=np.linalg.norm(xy-observed,axis=1)
   err[code+id]=dict(xy=xy,observed=observed,distance=d,mean=np.mean(d),maximum=np.max(d))
   if emit:print('lights',code,id,'mean',np.round(d.mean(),1),'max',round(np.max(d),2))
 return dict(actual_openings=q,pitch=pitch,error=err)
def ground14(g):
 f=Field(g,bed)
 r={}
 for k in g['names']:
  if not k.startswith('R3_Screen') or not k.endswith(('Foot','Buttress')):continue
  v=g['v'][indices(g,k)];lo=v[v[:,2]<v[:,2].min()+.0001]
  p=np.vstack([np.linspace(q,t,27)for q,t in zip(lo,np.roll(lo,1,axis=0))]);s=f(p)-p[:,2]
  r[str(k)]=dict(min=s.min(),max=s.max(),n=len(s));assert s.min()>.1
 return r
def assess14(folder,base='Loch13',coverage=True):
 d=R/folder;X=np.array(read(d/'design.json')['south_court'])
 for grey in (True,False):
  g=detail(folder,grey);dd=d if grey else d/'after'
  r=pass14(g,X)
  assert np.max(abs(np.array(r['treads']['dz'])))<.001
  r['spiral']=spiral14(g,X);r['foundations']=ground14(g)
  r['upper']=uppermarks14(g,X,not grey)
  report=read(d/'layout-walk.json')['gallery'] if grey else read(dd/'placement-checks.json')
  r['saved_checks']={k:report[k]for k in tunnel14(X)}
  assert all(q['max_abs_dz']<.001 and not q['headroom']and not q['centre_obstacles']and not q['misses']for q in r['saved_checks'].values())
  if coverage and not grey:
   m=mountains();r['visibility']=visible14(combine(detail(base),m),combine(g,m))
  dump(dd/'screen-survey.json',r)
if __name__=='__main__':
 if len(sys.argv)>1:assess14(*sys.argv[1:])
 else:
  X=site14();t=preview14(detail('Loch13'),X,False)
  uppermarks14(t,X);spiral14(t,X);print(ground14(t));print([n for n,k,p in choices14()])
