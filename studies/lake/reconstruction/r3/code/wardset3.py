"""Private replacements at measured interfaces. Reuse by name and verify every vertex before editing."""
from ward3 import *
from court3 import *
from functools import lru_cache
from src.rear.upper.common import ShellBuilder
from src.rear.geometry import towers,landing,terraces,banks,curtain,steps
from src.greybox.rear_layout import terrace_parts
from src.greybox.rear_high_layout import layout_parts
@lru_cache(None)
def catalogue(grey):return read(M/('J-layout.json' if grey else 'J-candidate.json'))
@lru_cache(None)
def tagged(grey):
 if grey:
  a={n:{k:(v,f)for k,(v,f) in b.parts.items()} for n,b in layout_parts().items()}
  a['STR_RearTerraces']=terrace_parts().parts
  return a
 b=ShellBuilder();towers.build(b);steps.build(b);banks.build(b);curtain.build(b);terraces.build(b);landing.build(b)
 return {n:{k:(v,f)for k,(v,f) in b.parts.items() if k.startswith(inc) and (exc is None or not k.startswith(exc))}for n,inc,exc in [('P3_HighLantern','HighLantern','HighLanternCap'),('P3_RetainingWalls','Retaining',None)]}
def carve(grey,n,v):
 # Every affected unit is a disjoint complete solid, checked against the exact builder data.
 tags=tagged(grey)[n];i=len(v)-sum(len(p) for p,f in tags.values())
 assert i in [0,9984],(n,i)
 use=np.ones(len(v),bool)
 for k,(p,f)in tags.items():
  j=i+len(p)
  assert abs(v[i:j]-p).max()<1e-4,(n,k,i)
  if k.startswith(('HighLantern_Fore','HighLantern_Stack','Retaining_Outshot','Retaining_Oriel','Retaining_Head','Retaining_Flank','Retaining_UpperWatch','Retaining_WatchSlit','Retaining_WatchSill','Retaining_WatchLintel','Retaining_WatchJamb')):use[i:j]=False
  i=j
 return use
T0=np.array([6.58056,129.91177]);T1=np.array([-25.6,119.86])
def resize(v,za,zb,h):
 w=v.copy();w[:,2]-=np.maximum(0,v[:,2]-za)*(zb-h)/(zb-za);return w
@lru_cache(None)
def hold_paths():
 b=ShellBuilder();steps.build(b);curtain.build(b)
 return set(b.parts)
@lru_cache(None)
def stair_ids():
 b=ShellBuilder();curtain.build(b);return set(b.parts)
OFFSET=16.0
def lower_mass(v,n,grey):
 # Leave the main stair and apron in place. Lower the entire freestanding secondary flight and its two landings together.
 w=resize(v,58.55,98.,68.87)
 i=0
 for k,(m,f) in tagged(grey)[n].items():
  j=i+len(m)
  assert abs(v[i:j]-m).max()<1e-4,(n,k,i)
  if k in hold_paths() or k.startswith(('MidSlopeRetaining_','IntermediateCourtyard','UpperLanding','NWLanding')):w[i:j]=v[i:j]
  if k in stair_ids():
   zi=v[i:j,2]
   w[i:j,2]=zi-OFFSET*np.clip((zi-44.)/20.,0.,1.)
  i=j
 assert i==len(v)
 return w
def transform(k,v,grey,mode):
 # Return (position, retained vertices, changed object name)
 n=part(k)
 if mode=='bank':return v,None,k
 if remove(k,'full'):return None,None,None
 if n=='P3_RetainingWalls' and k!=n:return None,None,None
 if n in ['P3_RetainingWalls','STR_RearHighRetaining']:
  mask=carve(grey,n,v)
  if mode=='arcade':
   w=lower_mass(v,n,grey)
  else:w=v.copy()
  return w,mask,k
 if mode=='arcade' and n=='STR_RearTerraces':
  # Only elevated wall solids, never the lower walks or the castle stair.
  return lower_mass(v,n,grey),None,k
 if n in ['P3_HighBlock','STR_RearHighKeep']:
  w=modify(k,v,'full')
  if mode=='arcade':w=resize(w,68.,115.,100.5)
  return w,None,k
 if mode=='arcade':
  if n in ['P3_HighRange','P3_HighRidge','STR_RearHighGallery']:return None,None,None
  if n in ['P3_HighLantern','P3_HighLanternCap','STR_RearHighLantern']:
   mask=None
   if k in ['P3_HighLantern','STR_RearHighLantern']:mask=carve(grey,k,v)
   if n!=k:
    if np.max(v[:,2])<99:return None,None,None
    # Lead around both roofs can coexist in one data block. Above the clear separation only.
    if np.min(v[:,2])<99:
     mask=v[:,2]>=99
     if not mask.any():return None,None,None
   w=v.copy();w[:,:2]+=T1-T0
   # Retain the complete lantern roof, pull the short blind lower chamber down to the skyline break.
   w[:,2]=np.interp(w[:,2],[48,56,90,111.1,134.62,155],[48,56,65.45,76.55,96.04,115.42])
   return w,mask,('R3_WestLantern' if n in ['P3_HighLantern','STR_RearHighLantern'] else 'R3_WestLanternCap')if k==n else k.replace('P3_HighLantern','R3_WestLantern')
  if n in ['P3_HighFarPeak','P3_HighFarPeakCap','STR_RearHighFarPeak']:
   return resize(v,66.,131.91,102.15),None,k
  if n in ['P3_GardenArcadeRear','STR_RearHighGardenReturn']:
   return resize(v,73.,108.,97.5),None,k
  if n in ['P4_MiddleSpire','P4_MiddleSpireCap','STR_RearMiddleSpire']:
   w=v.copy();w[:,:2]-=[4.98,5.73]
   w[:,2]+=np.clip((v[:,2]-85)/23,0,1)*.46
   return w,None,k
 return v,None,k
def addition_name(k,grey):
 if k.startswith('R3_Arcade_'):return 'STR_RearHighGallery' if grey else 'P3_HighRange'
 if k.startswith('R3_Landing_'):return 'STR_RearHighLantern' if grey else 'P3_HighLantern'
 return k
def ward(p,b,mode):
 if mode=='bank':return
 north(p,b,'west');cheek(b,p)
 if mode not in ['west','rim']:
  bell(b.select('Chimes'),p['left'])
  for name in ['mid','small']:cone(b.select(name.capitalize()),p[name],name)
  cupola(b.select('Rotunda'),p['dome'])
  if mode not in ['inner']:
   cupola(b.select('Observatory'),p['eastDome'],True)
   crossing(b,p['left'][:2],p['eastDome'][:2])
  oriel(b.select('Range'),p['range'])
  links(b,p)
  if mode=='arcade':
   gallery(b,p);landingtower(b);range_section(b)
def updated(g,mode,grey=False,func=None):
 # Simulate Blender changes on frozen triangles and assert each mask uses whole components.
 vs=[];fs=[];names=[];ids=[];off=0
 for index,k in enumerate(g['names']):
  l,r=np.searchsorted(g['ids'],[index,index+1]);tri=g['f'][l:r]
  if len(tri)==0:continue
  i,j=tri.min(),tri.max()+1
  v=g['v'][i:j];f=tri-int(i)
  if func:pos,mask,name=func(k,v,grey,mode)
  else:pos,mask,name=transform(k,v,grey,mode)
  if name is None:continue
  if mask is not None:
   sub=mask[f];assert np.all(sub.all(axis=1)==sub.any(axis=1)),k
   f=(np.cumsum(mask,dtype=np.int32)-1)[f[sub.all(axis=1)]];pos=pos[mask]
  vs.append(pos);fs.append(f+off);off+=len(pos);names.append(name);ids.append(len(f))
 return dict(names=np.array(names),ids=np.repeat(np.arange(len(names),dtype=np.int32),ids),v=np.vstack(vs),f=cv(np.vstack(fs)))
def merged(b,grey):
 z=Store(grey)
 for k,a in b.data.items():z.data[addition_name(k,grey)].extend(a)
 return z
def test(modes):
 from geom3 import diag,topmap
 J=detail();cam,p=stations()
 for mode in modes:
  b=Store(False);ward(p,b,mode);g=merged(b,False).model()
  w=updated(J,mode);t=combine(w,g);print(mode,len(t['names']),len(t['f']),flush=True)
  topmap(t,mode+'-site',[-60,52,80,209],8)
  for n in ['wide','ivy','up','winter','close','high','low','above','below','autumn']:
   diag(t,mode,n,cam[n],w=1340 if n in ('ivy','wide')else 1080);print(mode,n,flush=True)
if __name__=='__main__':test(sys.argv[1:])
