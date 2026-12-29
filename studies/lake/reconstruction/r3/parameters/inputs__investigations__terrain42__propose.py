"""Metre-space terrain transformations. NumPy only. No camera inputs at application time."""
from pathlib import Path
import json
import numpy as np
DEFAULT_FILE=Path(__file__).resolve().parents[1]/'terrain_parameters.json'
def parameters_from(path=DEFAULT_FILE):
 return json.loads(Path(path).read_text())
def ramp(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*(3.-2.*t)
def union(a,b,k):
 return np.maximum(a,b)+np.maximum(k-np.abs(a-b),0.)**2/(4*k)
def divide(s,r):
 y=np.full_like(s,r['intercept'],dtype=float)+r['tilt']*s
 for a,w,p in r['folds']:y+=a*np.sin(s/w+p)
 return y
def coordinates(x,y,r):
 return (x,y) if r['axis']=='x' else (y,x)
def ridge(x,y,z,r):
 """Folded watershed with asymmetric cross-section, tributary ribs and finite saddles."""
 s,t=coordinates(x,y,r)
 a,b=r['limits'];width=r['width']
 m=(s>a)&(s<b)&(np.abs(t-divide(s,r))<max(1.65,1.33*r["back"])*width)&(z>-120)
 if not m.any():return z
 s=s[m];d=t[m]-divide(s,r);old=z[m]
 u,h=np.array(r['stations']).T
 # The drainage lines branch out from the divide and flatten into its apron.
 f=np.abs(d)/np.where(d<0,width,width*r['back'])
 p=s+.32*d+width*.031*np.sin(s/(width*.23)-d/(width*.32))
 rib=.72*np.cos(p/(width*.155))+.38*np.sin(p/(width*.061)+.8)+.19*np.sin((s-.3*d)/(width*.032))
 q=np.interp(s+.13*d,u,h)
 # Rounded crown with planar mid-slopes. Shoulder variation decreases to zero at the divide.
 fall=(np.sqrt(f*f+.0025)-.05)*(1.16-.104*rib)
 surface=q-(q-r['floor'])*fall+r['rough']*(.48*np.sin(.031*s+.009*d)+.24*np.sin(.071*s-.039*d))
 mix=ramp(a,a+r['feather'],s)*ramp(b,b-r['feather'],s)*ramp(1.33,.79,f)
 out=z.copy();out[m]=old+mix*(union(old,surface,r['blend'])-old)
 return out
def apply_valley(v,p):
 q=np.array(v,dtype=float,copy=True);x,y,z=q.T
 for r in p['ranges']:
  if r['enabled'] and r['object']=='TER_DistantValley':
   target=ridge(x,y,z,r)
   if r['name'] in ('west','north','saddle'):
    edge=np.interp(y,*np.array(p['east_water_limit_yx']).T)
    target=z+(target-z)*ramp(68,284,x-edge)
   z[:]=target
 if p.get('ledges'):
  q=ledge_z(q,p['ledges'])
 return q
def propose_terrain(vertices, faces, object_name, parameters=None):
 """World xyz, metres. Return copies, retaining input precision, face and vertex order.

 Pass the unmodified source once. Use world vertices, never unapplied object-local transforms.
 """
 p=parameters_from() if parameters is None else parameters
 v=np.array(vertices,copy=True);f=np.array(faces,copy=True)
 if v.ndim!=2 or v.shape[1]!=3 or v.dtype.kind!='f' or v.dtype.itemsize<4 or not np.isfinite(v).all():raise ValueError('Expected finite floating N x 3 world vertices')
 if f.size and (f.ndim!=2 or f.shape[1]<3 or f.dtype.kind not in 'iu' or f.min()<0 or f.max()>=len(v)):raise ValueError('Invalid local face indices')
 if object_name=='TER_DistantValley':
  w=apply_valley(v,p)
  if not np.all(np.isfinite(w)) or np.any(np.abs(w[:,2]-v[:,2])>p['max_delta_m']):raise ValueError('outside tested displacement')
  v[:,2]=w[:,2]
 if object_name in ('TER_DistantValley','L2_Water','TER_L2e_Bedding'):
  w=sweep(v,p)
  if not np.isfinite(w).all() or np.any(abs(w[:,0]-v[:,0])>p.get('max_plan_m',500)):raise ValueError('outside tested plan shift')
  v[:,0]=w[:,0]
 return v,f

def sweep(xyz,p):
 """Continuous plan warp, C0 through stored cross sections. Keeps all original heights."""
 q=np.array(xyz,dtype=float,copy=True);b=p.get('bend',{})
 if not b.get('enabled'):return q
 y0,l,r,a,d=np.array(b['samples']).T
 x,y=q[:,:2].T
 s=(y>y0[0])&(y<y0[-1])&(x>-1870)&(x<1260)
 x=x[s];y=y[s]
 f=lambda v:np.interp(y,y0,v)
 left,right=f(l),f(r)
 u=np.clip((x-left)/(right-left),0.,1.)
 delta=(1.-u)*f(a)+u*f(d)
 # Limit shear at both dry margins, away from the navigable section.
 delta*=ramp(-1780,-680,x)*ramp(1170,48,x)
 if b.get('shelter_west'):
  delta*=1.-ramp(0,93,left-x)*(1.-ramp(580,730,y))
 q[s,0]+=delta
 return q


def ledges():
 return [
 dict(name='south_point',x=-139.6,y=-21.8,skew=-.42,length=17.,width=6.8,rise=.24),
 dict(name='west_fan',x=-141.2,y=79.,skew=.45,length=24.,width=34.,rise=-.05)]
def ledge_z(v,ledges):
 x,y,z=v.T;old=z.copy()
 for a in ledges:
  u=x-a['x'];d=y-a['y']-u*a['skew']
  s=(u>-1.1*a['length'])&(u<2*a['length'])&(np.abs(d)<2*a['width'])&(z>-60)
  if not s.any():continue
  h=u[s];t=d[s]
  # Joint-parallel ribs, narrow west tips, talus tails dipping into existing bed.
  rib=.053*np.sin(.37*t+.37*h)+.023*np.cos(.84*t-.21*h)
  plan=np.hypot((h-.46*a['length'])/(.76*a['length']),t/(a['width']*1.08))
  crest=a['rise']+rib-.42*plan**3-.68*np.maximum(0.,plan-.86)**1.6
  m=ramp(1.88,1.01,plan)*ramp(-.18,-.43,old[s])
  if a["name"]=="west_fan":m*=ramp(53.,69.,y[s])
  z[s]+=m*(union(z[s],crest,.53)-z[s])
 return v

def profile(name='full', path=DEFAULT_FILE):
 """Return independent parameters for a single application. 'core' needs no tree moves.
 'bend' and 'full' require the three meshes and their plant anchors as a set.
 """
 p=parameters_from(path)
 choices=('full','core','ridges','autumn','ledges','south_point','west_fan','bend')
 if name not in choices:raise ValueError('Unknown profile. Choose one of '+', '.join(choices))
 if name!='full':
  p['bend']['enabled']=name=='bend'
  p['ledges']=[r for r in p['ledges'] if name in ('ledges',r['name'])]
  for r in p['ranges']:
   r['enabled']=bool(name=='ridges' or (name=='core' and r['name']!='inner_east') or (name=='autumn' and r['name']=='inner_east'))
 p['active_profile']=name
 return p

def mesh_sha256(vertices,faces):
 """Content identity for the per-object triangle extraction, independent of NPZ metadata."""
 import hashlib
 h=hashlib.sha256()
 for a,dtype in [(vertices,'<f4'),(faces,'<i4')]:
  h.update(np.asarray(a,dtype=dtype,order='C').tobytes())
 return h.hexdigest()

def checked_proposal(vertices,faces,object_name,parameters=None):
 """Fail closed for the supplied frozen topology. Later revisions use propose_terrain + fresh checks."""
 p=parameters_from() if parameters is None else parameters
 info=p['object_data'].get(object_name)
 if info is None:raise ValueError('Unlisted mesh')
 if mesh_sha256(vertices,faces)!=info['source_sha256']:raise ValueError('Unexpected source mesh or order')
 return propose_terrain(vertices,faces,object_name,p)
