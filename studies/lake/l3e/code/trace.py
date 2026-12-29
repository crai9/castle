from pathlib import Path
import numpy as np,json,sys,csv
P=Path(__file__).resolve().parents[1];root=P.parents[2];I=P/'inputs';M=P/'measure';R=P/'review';E=P.with_name('l2e')
sys.path[:0]=[str(root),str(root/'src')]
def load(f):return json.loads(f.read_text())
def save(f,x):f.write_text(json.dumps(x,indent=1,default=lambda v:v.tolist()))
def tab(f,h,rows):
 with open(M/f,'w') as t:
  w=csv.writer(t);w.writerow(h.split(','));w.writerows(rows)
lo,hi=eyes=['lake26','higher30']
cam={n:load(I/(k+'-lake-camera.json')) for n,k in zip(eyes,['l0','l0_higher'])}
boxes={lo:[1230,1990,2520,3010],hi:[1550,1250,2700,2120]}
sz={n:c['size'] for n,c in cam.items()};mat={n:np.array(c['camera']['matrix']) for n,c in cam.items()};eye={n:np.array(c['camera']['pose'][0]) for n,c in cam.items()}
def ray(n,uv):
 d=np.linalg.solve(mat[n][[0,1,3],:3],np.r_[(2*np.array(uv)/sz[n]-1)*[1,-1],1]);return d/np.linalg.norm(d)
def uv(n,p):
 s=np.asarray(p)@mat[n][:,:3].T+mat[n][:,3];return (1+s[...,:2]/s[...,3,None]*[1,-1])*sz[n]/2

pairs={'S01':([2938,1718],[3099,1104]),'S02':([3066,1524],[3196,946]),'S03':([3230,1947],[3245,1312]),'S04':([3548,730],[3544,304]),'S05':([3426,1138],[3430,632]),'S06':([3352,1348],[3397,865]),'S07':([3584,1210],[3923,1047]),'S09':([3761,2004],[4104,1626]),'S10':([3900,1900],[4200,1530]),'S11':([4148,1766],[4360,1361]),'eave1':([2935,2009],[3100,1327]),'eave2':([3064,1735],[3196,1108]),'band':([3586,1491],[3920,1244])}
if __name__=='__main__':
 out=[];series=[]
 for name,(a,b) in pairs.items():
  A,B=map(ray,eyes,[a,b]);t,u=np.linalg.lstsq(np.array([A,-B]).T,eye[hi]-eye[lo],rcond=None)[0]
  p=eye[lo]+A*t;q=eye[hi]+B*u;x=(p+q)/2;gap=np.linalg.norm(p-q)
  out.append([name,*a,*b,t,u,gap,*x,*uv(lo,x),*uv(hi,x)]);print(name,np.round([t,u,gap,*x,*uv(lo,x),*uv(hi,x)],1))
  for n,v,o in [(lo,A,hi),(hi,B,lo)]:
   for r in range(50,651,5):
    y=eye[n]+r*v;series.append([name,n,r,*y,*uv(o,y)])
   if v[2]<0:print('water',n,(eye[n]+v*((-.18-eye[n][2])/v[2])).round(2))
 tab('pairs.csv','hypothesis,lx,ly,hx,hy,low m,high m,gap m,X,Y,Z,Lx,Ly,Hx,Hy',out);tab('depth.csv','hypothesis,from,depth,X,Y,Z,other u,other v',series)
def dense(line):
 p=np.array(line).reshape(-1,2)
 return np.vstack([*(np.linspace(a,b,max(1,int(np.ceil(np.linalg.norm(a-b)/5))),endpoint=False) for a,b in zip(p,p[1:])),p[-1]]).round().astype(int).tolist()
