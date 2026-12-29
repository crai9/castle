from survey14 import *
from battlement14 import build14,stations,z0,z1,z2,da,co,si,thick,plane
def site14():return np.array(read(study14/'screen.json')['P0.78']['x'])
def rampart14(v,X):
 # Grade only the original exposed soil protruding through the new chambers on the southern shelf.
 phi,c,u,t,a,b=stations(X)
 pts=v[:,:2]
 delta=pts-c
 along,side=delta@u,delta@t
 r=np.linalg.norm(pts-a,axis=1)
 rp=np.maximum(abs(along)-X[4]*4.,abs(side)-X[7])
 mask=np.maximum.reduce([np.clip((6.95-r)/1.77,0.,1.),np.clip((3.87-rp)/1.45,0.,1.)])
 w=v.copy()
 w[:,2]-=mask*np.maximum(0.,v[:,2]-(z0-.087))
 return w
def setup14(d=d12,leaves=False,blueprint=None,site=None):
 move,forms=setup13(d,leaves,blueprint)
 X=site14()if site is None else site
 def terrain(k,v,grey,m):
  w,sel,n=move(k,v,grey,m)
  if k=='TER_MainCliffCampus':w=rampart14(w,X)
  return w,sel,n
 def wing(grey):return [*forms(grey),build14(X,grey)]
 return terrain,wing
def tunnel14(X):
 angle,c,u,t,a,b=stations(X)
 ray=plane(angle+4*da)[0]
 wp=np.array([v['xyz']for v in read(repo/'specs/masterplan.json')['playable_walkthrough_path']])
 # The entrance walk is directly contiguous to WP10-WP11.
 h,j=wp[9:11,:2];d,v=np.linalg.solve(np.array([ray,h-j]).T,h-a)
 assert 0<v<1 and 3.<d<9.
 entry=a+ray*d
 out={}
 def strip(key,s,e,n,z,w):
  out['court_'+key]=dict(points=np.c_[np.linspace(s,e,n),np.full(n,z)],width=w)
 strip('entry',entry,a,83,z0,.896)
 for name,z in [('cross',z0),('upper',z1),('roof',z2)]:strip(name,a,b-u*1.776,219,z,.918)
 return out
def turn14(X):
 phi,c,u,t,a,b=stations(X);p=phi+np.pi
 q=[];g=[]
 for i,(z,h,n)in enumerate([(z0,z1,27),(z1,z2,26)]):
  phase=np.pi/4
  arc=(2*np.pi-2*phase)/n
  for j in range(n):
   ang=p+phase+arc*(j+.5)
   for r in (1.067,1.695,2.283):
    pos=b+plane(ang)[0]*r;level=z+(h-z)*(j+1)/n
    q.append([*pos,level]);g.append([i,j,r,arc*r])
 return np.array(q),np.array(g)
def fraction14(t,obs):
 # Cast within 2.55 m of the walking surface. Discard roofs, keep threshold obstruction faces.
 data={}
 v=t['v'];tri=v[t['f']]
 for key,info in obs.items():
  line=info['points'];p=np.r_[line[0,:2],line[0,2]]
  if not isinstance(line,np.ndarray):line=np.array(line)
  travel=line[-1,:2]-line[0,:2];v=travel/np.linalg.norm(travel);cross=np.array([-v[1],v[0]])
  q=np.vstack([line+np.r_[cross*info['width']*sign,0.]for sign in (-1.,0.,1.)])
  zz=p[2]+2.59
  ok=(tri[:,:,2].max(1)<zz)&(tri[:,:,2].max(1)>p[2]-3.)
  s={**t,'f':t['f'][ok],'ids':t['ids'][ok]}
  y,m,o=Field(s)(q,True)
  delta=y-q[:,2];u=abs(delta)>.002
  data[key]=dict(maximum=abs(delta).max(),bearing=Counter(m.tolist()),bad=Counter(m[u].tolist()),bad_at=q[u][:4])
 return data
def pass14(t,X):
 q,j=turn14(X)
 tr=Field(t,lambda k:k=='R3_ScreenEast_Treads')
 err=[]
 for i in (0,1):
  ids=np.flatnonzero(t['names']=='R3_ScreenEast_Treads')[0];sel=(t['ids']==ids)
  fs=t['f'][sel]; tri=t['v'][fs];nor=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
  f=fs[((tri[:,:,2].max(1)>z1+.05)==bool(i))&(nor[:,2]>1.e-7)]
  v=q[j[:,0]==i];z=Field({**t,'f':f,'ids':np.full(len(f),ids,dtype=int)})(v)
  err.extend(z-v[:,2])
 r=fraction14(t,tunnel14(X))
 for k,item in r.items():print(k,round(item['maximum'],5),item['bearing'].most_common(10),item['bad_at'][:1])
 print('spiral',len(err),np.min(err),np.max(err))
 return dict(walk=r,treads=dict(dz=err,stations=q,landing=j))
def preview14(g,X,grey=False):
 g={**g,'v':g['v'].copy()}
 ix=indices(g,'TER_MainCliffCampus')
 g['v'][ix]=rampart14(g['v'][ix],X)
 return combine(g,build14(X,grey).model())
def pilot14():
 X=site14()
 for grey in (False,True):
  g=detail('Loch13',grey)
  t=preview14(g,X,grey)
  s=pass14(t,X)
  dump(study14/('trial-'+str(int(grey))+'.json'),s)
  if grey:continue
  k='L14'
  for n,box in [('low',[4688,600,6214,1536]),('high',[4480,460,5640,1298]),('autumn',[240,358,754,784]),('below',None),('above',None)]:
   for tn,gg in [('K',g),('L',t)]:diag(gg,tn+'14',n,rigs13()['P'][n],1108,box)
  topmap(t,'L14Plan',[-38,-3,-33,-4],28,{'entrance':[*tunnel14(X)['court_entry']['points'][0]]})
  from metrics4 import loads4
  data=loads4(t)
  print({k:v['min']for k,v in data.items()if 'Screen'in k})
if __name__=='__main__':pilot14()
