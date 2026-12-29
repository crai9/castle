"""Ground withheld tests and sensitivity. No camera-conditioned scene edits."""
from bench12 import *
from water9 import shorecast
import importlib.util
from src.refinement.run import digest
from copy import deepcopy
E13=R/'inputs/investigations'
T13=E13/'terrain3'
A13=A/'thirteen';A13.mkdir(exist_ok=True)
si=importlib.util.spec_from_file_location('uplift3',str(T13/'propose.py'))
geo=importlib.util.module_from_spec(si);si.loader.exec_module(geo)
tp=geo.parameters_from(T13/'terrain_parameters.json')
northern=tuple(tp['object_data'])
dx12=d12[:10]-d11[:10]
def part(kind='whole'):
 t=deepcopy(tp)
 if kind!='whole':
  if 'ridge'not in kind:t['ranges']=[]
  if 'inlet'not in kind:t['bend']['enabled']=False
  if 'ledge'not in kind:t['ledges']=[]
 return t
def revised(t,settings,check=False):
 a={**t,'v':t['v'].copy()}
 if check:
  assert digest(T13/'terrain_proposal.npz')==tp['npz_sha256']
  ar=np.load(T13/'terrain_proposal.npz')
 for k in northern:
  ix=indices(a,k);v=t['v'][ix]
  w,_=geo.propose_terrain(v,[],k,settings)
  if check:
   same=ar[k+'__vertices']
   print(k,len(w),np.max(abs(w-same)),np.max(abs(w-v),axis=0),flush=True)
  a['v'][ix]=w
 return a
def pivot13(recalc=False):
 f=A13/'pivot.json'
 if recalc or not f.exists():
  out={}
  for n in lake:
   out[n]=dict(lock=poses[n],H=TEST[n],C=cam0[n])
   for k,opt in [('D',{}),('D1',dict(weight=.68,light=1.8,east=.46)),('D2',dict(fixed=.84 if n=='low' else 22.)),('D3',dict(fixed=1.12 if n=='low'else 25.)),('D4',dict(weight=3.1,light=.78,east=0.,base=TEST[n]))]:
    out[n][k]=station12(n,dx12,**opt)['c']
  dump(f,out)
 return {n:{k:np.array(p)for k,p in v.items()}for n,v in read(f).items()}
def test13():
 t=combine(shoregeom(detail('Court12')),mountains())
 c=pivot13()
 data={}
 for kind in ['whole','base','ridge','inlet','ledge','ridge+inlet']:
  tc=revised(t,part(kind),kind=='whole')
  data[kind]={}
  for n in lake:
   for k,p in c[n].items():
    if kind in ['inlet','ledge','ridge+inlet']and k not in ['H','D','D1','D2']:continue
    r=report12(n,p,dx12,tc)
    data[kind][n+k]=r
    print(kind,end=' ');info12(k,n,r)
  dump(A13/'survey.json',data)
if __name__=='__main__':test13()
