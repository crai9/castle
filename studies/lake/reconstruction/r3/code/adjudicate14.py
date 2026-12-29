"""Challenge the independent estimates against the worked model, the 2D evidence and fixed camera controls."""
from survey14 import *
def poses14(key='camera7'):
 packet=read(E13/key/'cameras.json')['views']
 cams=rigs13()
 out={k:cams[k]for k in ['P','H','D1','Y']}
 for w in ['recommended','shore_strict','station_dry','joint_station','paired_stereo','shore_level','physical','centred','level','paired_weak']:
  out[w]={**cams['P']}
  for n in packet:
   a=packet[n]
   if w=='recommended':p=a['recommended']
   elif w in a['alternatives']:p=a['alternatives'][w]
   else:continue
   out[w][n]=np.array(p['pose'])
 return out
def location14(n,p,anchors,t):
 r=anchors[n];marks=stats9(r,n,p);allm=stats9(r,n,p,True)
 rms=lambda a:np.mean(np.sum(a*a,axis=1))**.5
 out=dict(shared=rms(marks),all=rms(allm),median=np.median(np.linalg.norm(allm,axis=1)),n=len(allm))
 if n in lake:
  lm=lampmiss(n,p);w,r,_=shorecast(t,n,p,div=2.75)
  out.update(lamp=rms(lm),offset=np.mean(lm,0),shore=w['mean'],crest=r['mean'],station=p)
 return out
def trial14(folder='Loch13',cams=None,save='optics'):
 if cams is None:cams=poses14()
 anchors={n:a[folder]for n,a in read(V/'fit/anchors.json').items()}
 t=combine(shoregeom(detail(folder)),mountains())
 data={}
 for code,cam in cams.items():
  k,q,g,h,d,e,u,sig,mask=lab13(cam)
  res=dict(epi=np.percentile(abs(h[mask]),[50,90]),all=np.percentile(abs(h),[50,90]))
  x=fit14(cam,.78)
  res.update(X=x,post=posts14(x),clear=clearance14(x),score=score14(x,cam))
  for n in lake+['autumn','up','ivy','wide','close']:
   if n in cam:res[n]=location14(n,cam[n],anchors,t)
  data[code]=res
  print(code,'epi',np.round(res['epi'],1),'L/H [shared,all,quay,water,crest]',*[np.round([res[n][a]for a in ['shared','all','lamp','shore','crest']],1).tolist()for n in lake],'A,U,I',np.round([res[n]['all']for n in ['autumn','up','ivy']],1), 'site',x[:5].round(2),flush=True)
 dump(study14/(save+'.json'),data)
 return data
if __name__=='__main__':trial14()
