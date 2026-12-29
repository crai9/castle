from live18 import *
from scipy.optimize import linear_sum_assignment
def ridges18(g):
 p=g['v'][indices(g,'R3_S04_DormerRoof')]
 p=p[p[:,2]>p[:,2].max()-.001]
 r=np.linalg.norm(p[:,:2]-center18,axis=1)
 return np.unique(p[r>r.max()-.0003],axis=0)
def litglass18(g):
 p=g['v'][indices(g,'R3_S04_SpandrelLight')]
 v=(np.rad2deg(np.arctan2(*(p[:,:2]-center18).T[::-1]))+4.)%360.
 cluster=np.rint((v-(12.109 if p[:,2].min()<107 else 4.))/22.5).astype(int)%16
 return np.array([p[cluster==j].mean(0)for j in range(16)])
def survey18(g,k,points,target):
 n=orig13[k];pose=pairs15()['core'][n];obs=np.array(target)
 uv=pixel(n,pose,points)
 kvec=project18(k,{n:pose},points)
 dist=np.linalg.norm(uv[None]-obs[:,None],axis=2)
 # Exclude points on the rear of the tower if the sleeve blocks them.
 if len(points)>8:
  x=points[:,:2]-center18
  dist[:,np.sum(x*(pose[:2]-points[:,:2]),axis=1)<0.]+=1000
 else:
  if len(points)>2:dist[:,~lit18(points,pose)]+=540
 which=linear_sum_assignment(dist)[1]
 pick=uv[which]
 delta=pick-obs
 lo=pick.min(0)-6;hi=pick.max(0)+6
 w=min(1954,int(5*(hi[0]-lo[0])))
 ids,d=crop3(n,pose,[*lo,*hi],w,g)
 x,y=((pick-lo)*w/(hi[0]-lo[0])).astype(int).T
 geom=np.r_[g['names'],np.array(['sky'])]
 first=geom[ids[y,x]]
 return dict(xyz=points[which],uv=pick,reference=obs,rms=float(np.sqrt(np.mean(np.sum(delta**2,axis=1)))),delta=delta,hit=first.tolist(),max=float(np.linalg.norm(delta,axis=1).max()))
def heightsurvey18(g,new=True):
 out={}
 jets=ridges18(g)
 assert len(jets)==(5 if new else 4)
 for k in 'NCLH':
  row=out[k]={}
  row['Dormer']=survey18(g,k,jets,reference18('D02',k,'dormL dorm dormR'))
  if k in 'NC':
   row['Lamp']=survey18(g,k,litglass18(g),reference18('D01',k,'light1 light2 light3 light4 light5 light6'))
   if new:
    for name,obj,building,point in [('Hood','R3_Cowl_Pike','P04','tip'),('Chimney','R3_Flue_Cowl','D05','stack')]:
     u=g['v'][indices(g,obj)]
     mark=u[u[:,2]>u[:,2].max()-.0001].mean(0)
     row[name]=survey18(g,k,mark[None],reference18(building,k,point))
    if k=='C':
     # Sash position on the lit chamber. The two panes meet at the mullion.
     a=alpha18*np.pi/180.
     row['Chamber']=survey18(g,k,points18(1,alpha18,7.681,98.223),reference18('D01',k,'warmWindow'))
  print(k,[(r,round(q['rms'],2),q['hit'])for r,q in row.items()])
 return out
def checkroof18(g):
 v=g['v'][indices(g,'R3_S04_Roof')]
 tri=g['f'][g['ids']==g['names'].tolist().index('R3_S04_Roof')]
 edges=Counter(tuple(t)for f in tri for t in zip(f,np.roll(f,1)))
 assert all(count==1 and edges[b,a]==1 for (a,b),count in edges.items())
 euler=len(v)-len(edges)//2+len(tri)
 assert euler==-10
 # Check where daylight can enter each real opening. The line passes through the
 # centre and both jambs at two levels along the external normal to the dormer.
 plates=select(g,lambda k:k=='R3_S04_Roof')
 faces=plates['v'][plates['f']]
 def ray(u,z,off):
  p=xyz(center18+np.array([-u[1],u[0]])*off,z)
  a,b,c=(faces-p).transpose((1,0,2));d=xyz(u)
  e=b-a;f=c-a;h=np.cross(d,f);i=np.sum(e*h,axis=1)
  good=abs(i)>1.e-8
  inv=np.where(good,1./np.where(good,i,1.),0.)
  q=np.cross(-a,e)
  x=np.sum(-a*h,axis=1)*inv;y=(q@d)*inv;hit=np.sum(f*q,axis=1)*inv
  return int(sum(good&(x>=0)&(y>=0)&(x+y<=1)&(hit>2.1)))
 tests=[]
 for a in (np.arange(5)*72+proposal18()[1]):
  u=plane(np.deg2rad(a))[0]
  for z in [119.,119.466]:
   for x in [-.329,.0,.329]:
    tests.append(ray(u,z,x))
    assert not tests[-1]
   for x in [-1.211,1.211]:
    tests.append(ray(u,z,x))
    assert tests[-1]==2
 return dict(euler=euler,triangles=len(tri),clear=tests.count(0),slate=tests.count(2))
def report18(folder,base='Arcade17',sight=True):
 after17(folder,base,False)
 d=R/folder
 r={}
 for grey,k in [(True,'layout'),(False,'candidate')]:
  g=detail(folder,grey)
  r[k]=dict(cowl=feet18(g,grey),roof=checkroof18(g))
 prev=detail(base)
 r['previous']=heightsurvey18(prev,False);r['current']=heightsurvey18(g)
 dump(d/'after/crown-check.json',r)
 if sight:
  sky=mountains()
  r['first_hits']=visible14(combine(prev,sky),combine(g,sky),('R3_Cowl_','R3_Flue_','R3_S04_','R3_S05_Light'),1740,gates16())
  dump(d/'after/crown-check.json',r)
if __name__=='__main__':
 if sys.argv[1:]==['trial']:
  t=detail('Arcade17');s=pilot18(False,t)
  print(checkroof18(s))
  heightsurvey18(t,False);heightsurvey18(s)
 else:report18(*sys.argv[1:])
