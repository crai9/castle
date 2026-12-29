"""Independent shore and skyline traces. Metres and native pixel centres, Z=0 at lawn."""
from pathlib import Path
import numpy as np, sys,csv,json
P=Path(__file__).resolve().parents[1];root=P.parents[2];I=P/'inputs';M=P/'measure';R=P/'review';L=P.parent/'l1'
sys.path[:0]=[str(root),str(root/'src')]
def load(f):return json.loads(f.read_text())
def save(f,data): f.write_text(json.dumps(data,indent=2,default=lambda x:x.tolist())+'\n')
def table(path,header,rows):
 with open(path,'w',newline='') as f:
  w=csv.writer(f);w.writerow(header.split(','));w.writerows(rows)
low,high=lakes=['lake26','higher30']
cams={n:load(I/f'{f}.json') for n,f in zip(lakes,['low','high'])}
locks=['above','below','winter','reverse']
views={v['name']:v for v in load(I/'D-recipe.json')['views']}
sizes={n:cams[n]['size'] if n in lakes else v['size'] for n,v in views.items()}
mats={**{n:np.array(c['camera']['matrix']) for n,c in cams.items()},**{n:np.array(m) for n,m in load(L/'D/after/solid-cameras.json').items() if n in locks}}
eye={n:np.array(c['camera']['params'][:3]) for n,c in cams.items()}
Z=-.18
def ray(n,u,v):
 w,h=sizes[n];m=mats[n];x,y=np.broadcast_arrays(np.asarray(u)*2/w-1,1-np.asarray(v)*2/h)
 r=np.stack([x,y,np.ones_like(x)],-1)@np.linalg.inv(m[[0,1,3],:3]).T
 return r/np.linalg.norm(r[...,:2],axis=-1,keepdims=True)
def distance(n,u,v,dz=0.,z=Z):
 return (z-eye[n][2]-dz)/ray(n,u,v)[...,2]
def project(n,p):
 m=mats[n];s=np.asarray(p)@m[:,:3].T+m[:,3]
 return np.array(sizes[n])*.5*(1+s[...,:2]/s[...,3,None]*[1,-1])
def direction(n,u,v):
 a=ray(n,u,v)
 return np.degrees(np.arctan2(a[...,0],a[...,1]))
original={n:[i[:2] for i in load(L/'measure/D-views.json')[n]['shore']] for n in lakes}
# Low left boundary is indistinct. Mark a tonal shelf only, excluding clouds from hard control.
marks={low:{'far water':[(40,2880),(280,2880),(600,2882),(900,2888),(1170,2889),(1390,2887)],'shore':original[low],
 'soft edge / cloud?':[(80,2420),(420,2440),(850,2450),(1070,2510),(1300,2470),(1560,2500)],
 'east':[(6880,1125),(7100,1030),(7390,975)]},
 high:{'left spur':[(25,2010),(180,1968),(265,1950),(410,1876),(487,1865)],'middle spur':[(540,1815),(635,1806),(745,1780)],
 'far water':[(790,1765),(860,1766),(975,1767),(1060,1767)],'right spur':[(1150,1827),(1250,1850),(1440,1900),(1630,1940)],'shore':original[high][1:],
 'left crest':[(20,1462),(170,1466),(315,1491),(470,1566),(660,1614)],'saddle peak':[(820,1517),(900,1533),(1050,1530)],
 'right crest':[(1140,1515),(1340,1448),(1550,1340),(1760,1283),(1930,1280),(2200,1230),(2520,1223),(2680,1216),(2910,1102),(3220,1075)],
 'east':[(5410,507),(5600,432),(5830,336),(6010,301),(6200,216),(6450,197),(6700,158),(6900,185),(7170,162)]}}
shore_keys=['left spur','middle spur','far water','right spur','shore']
def survey():
 rows=[];tests=[]
 for n in [high,low]:
  print(n)
  for label,picks in marks[n].items():
   for u,v in picks:
    a=ray(n,u,v);b=direction(n,u,v);r=distance(n,u,v);xy=eye[n][:2]+a[:2]*r;zt=eye[n][2]+np.array([1000,3000,8000])*a[2]
    bank=label in shore_keys
    rows.append([n,label,u,v,b,a[2],*([r,*xy] if bank else ['']*3),*zt])
    if bank:
     for dz,z,dy in [(0,Z,0),(.5,Z,0),(-.5,Z,0),(0,-1,0),(0,-.05,0),(0,Z,-5),(0,Z,5)]:tests.append([n,label,u,v,dz,z,dy,distance(n,u,v+dy,dz,z)])
    print('%-12s %4d %4d  %5.1f° '%(label,u,v,b), np.round([r,*xy],1) if bank else zt.round(1))
 table(M/'trace.csv','view,group,u,v,bearing,vertical slope,plan m,X,Y,Z at 1 km,Z at 3 km,Z at 8 km',rows)
 table(M/'sensitivity.csv','view,group,u,v,eye dz m,water z m,row perturbation px,plan m',tests)
if __name__=='__main__':survey()
A=P.parent/'l2'
B=P.parent/'l2b'
