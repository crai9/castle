"""Re-evaluate independent final pairs on the new assembly. Verify western finial sightlines on the real terrain."""
from arcade15 import *
from adjudicate14 import location14
def pairs15():
 data=read(E13/'camera9/cameras.json')['views']
 c=rigs13()
 refs={}
 for n in lake:
  assert data[n]['sha256']==digest(files[n])
 for tag in ['study','recommended','core','shore_strict','paired_primary','comparison']:
  pts={**c['P']}
  for n in lake:
   d=data[n]
   rec=d[tag]if tag in d else d['alternatives'][tag]
   p=np.array(rec['pose'])
   assert len(p) in [7,9]
   pts[n]=p
  refs[tag]=pts
 for s in ('P','D1','Y','H','T'):refs[s]=c[s]
 return refs
def sight15(t,n,p,anchors,finial='S06',samples=1):
 item=anchors[n][finial]
 hit=item['xyz'];goal=item['target']
 xyz=np.array(hit);xy=pixel(n,p,xyz)
 centre_xy=np.rint(xy).astype(int)
 x,y=centre_xy;box=[x-40,y-18,x+40,y+82]
 piece='R3_'+finial+'_Finial'
 piece2='R3_'+finial+'_Roof'
 ids,z=crop3(n,p,box,80*samples,t)
 part=select(t,lambda k:k==piece)
 ii,dd=crop3(n,p,box,80*samples,part)
 vk=np.r_[t['names'],np.array(['sky'])]
 mask=(ii>=0);actual=vk[ids[mask]]
 numbers=Counter(actual.tolist());nvis=(actual==piece).sum()
 depth=1./max(1.e-7,z[18*samples,40*samples])
 return dict(n=len(actual),visible=int(nvis),xy=xy,target=goal,offset=xy-goal,hits=numbers,near=vk[ids[18*samples,40*samples]],distance=depth)
def run15(model='Ward14'):
 data={};cams=pairs15()
 g=detail(model);base=combine(shoregeom(g),mountains())
 m=read(V/'fit/anchors.json')
 pts={n:m[n][model]for n in lake}
 xs={'K':site14(),'M':np.array(read(A15/'choices.json')['estB']['x'])}
 for tag,cam in cams.items():
  k,q,gap,h,d,e,u,sig,mask=lab13(cam)
  rec=dict(sampson=np.median(abs(h[mask])),all=np.median(abs(h)),Q01={key:targets15(x,cam)for key,x in xs.items()})
  for n in lake:
   v=cam[n]
   s=location14(n,v,pts,base)
   if n=='low':
    s['sight']=sight15(g,n,v,pts)
    s['subpixel']=sight15(g,n,v,pts,samples=3)
   rec[n]=s
  data[tag]=rec
  sl=rec['low']['sight'];sp=rec['low']['subpixel']
  print(tag,round(rec['sampson'],2),'S06',sl['visible'],sl['n'],sp['visible'],sp['n'],sl['near'],*[np.round([rec[n][a]for a in ['shared','all','lamp','shore','crest']],1).tolist()for n in lake],flush=True)
  dump(A15/('final-camera-'+model+'.json'),data)
if __name__=='__main__':run15()
