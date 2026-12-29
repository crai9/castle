"""Move the one surviving winter assembly. The low Watch is removed in each trial."""
from site4 import *
from functools import partial
from mason3 import Store,plane
import math
O=np.array([6.58056,129.91177]);W=np.array([-25.6,119.86])
u=np.array([.9488842,-.3156245]);t=np.array([-u[1],u[0]])
D=np.array([47.5,17.0])
axis=math.atan2(*u[::-1])
def option(key):
 if isinstance(key,(tuple,list)):return key
 if key=='winter':return [*O,134.62,1.,0,56.]
 if key=='back':return [-24.0,105.12,141.0,1.11,0,51.]
 if key=='mid':return [-14.07,113.12,138.92,1.07,0,51.]
 if key=='water':return [*list(D+u*5.43),108.9,.832,axis,84.48]
 if key=='high':return [*list(D+u*5.43),112.5,.834,axis,84.48]
 if key=='lake':return [*list(D+u*5.43),103.4,.745,axis,84.48]
 if key=='east':return [58.74,25.58,115.98,.884,-.04,62.]
 if key=='empty':return None
 raise ValueError(key)
def baseheight(w,z,target):
 # Exact inverse of Q's two-stage height map above the plinth.
 src=np.array([48.,56.,65.45,76.55,96.04,115.42])
 if target>=125:
  dst=np.array([z-8,z,90.0,111.1,134.62,155])
  if abs(target-134.62)>.001:dst[2:]=z+(dst[2:]-56.)*(target-z)/(134.62-56)
 else:
  cap=min(1.,(target-z)/26.)
  dst=np.array([z-8,z,max(z+1.28,target-28.),target-20.57*cap,target,target+20.])
 return np.interp(w,src,dst)
def remap(k,v,grey=False,key='winter'):
 if k.startswith('R3_Watch_'):return None,None,None
 if 'R3_WestLantern' in k:
  par=option(key)
  if par is None:return None,None,None
  x,y,h,sc,rot,z=par
  w=v.astype(float).copy()
  w[:,:2]=(v[:,:2]-W)@np.stack(plane(rot))*sc+[x,y]
  w[:,2]=baseheight(v[:,2],z,h)
  return w,None,k.replace('R3_WestLantern','R4_HighLantern')
 return v,None,k
def cap(b):
 b.select('Entry');b.tag='R4_Entry'
 def block(k,m,l,h):
  mid=(np.array(l)+h)*.5
  b.block(k,m,mid[:2],l[2],h[2],h[0]-l[0],h[1]-l[1])
 block('Abutment','dark',[38.870,-4.793,50.],[39.170,-2.441,63.584])
 block('Guard','wall',[38.829,-4.833,64.],[39.129,-2.401,64.981])
 block('Coping','coping',[38.799,-4.803,64.981],[39.159,-2.431,65.066])
 return b
def trial(key,grey=False):
 b=cap(Store(grey))
 if key in ('water','high','lake'):
  x,y,h,sc,ang,z=option(key)
  b.select('Lantern');b.tag='R4_Lantern'
  b.block('Slab','trim',[x,y],84.29,84.62,8.5,7.5,ang)
  b.block('Plinth','wall',[x,y],84.58,85.32,7.9,7.1,ang)
 return b
def unit(key='winter',grey=False):
 from edit4 import transform
 return transform(subset(geometry('Q',grey),'R3_WestLantern'),[partial(remap,key=key)],grey)
def check(key):
 n=option(key)
 p=np.array([*n[:2],n[2]])
 print(key,p.round(2))
 for v,t in [('autumn',[828,483]),('low',[6292,670]),('high',[5602,477]),('lowcore',[6292,670]),('highcore',[5602,477]),('winter',[3991,22]),('wide',None),('below',None)]:
  proj=uv(v,p);print(v,proj.round(1),'delta',np.rint(proj-t).astype(int) if t else '—')
if __name__=='__main__':
 for key in ['winter','water','east']:check(key)
