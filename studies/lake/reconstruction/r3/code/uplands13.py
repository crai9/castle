"""Closed bank variants, with extra lateral room in the intervening reaches and protected western watershed."""
from meander13 import *
def rigs13():
 s=read(A13/'shared.json')
 pc={'H':rig13('H'),'D1':rig13('D1')}
 for name,ref in [('T','3-1.00'),('Y','6-1.56'),('M','2-1.00')]:
  pc[name]={**pc['H'],**{n:np.array(p)for n,p in s[ref]['study'].items()}}
 pc['P']={**pc['H'],**{n:(pc['D1'][n]*.47+pc['Y'][n]*.53)for n in lake}}
 return pc
def refine13(kk=0):
 f=way13('G')
 f[:,1]=[-261,-246,-251,-236,-226,-229,-240,-234,-211,-211,-205,-216,-283,-298,-259,-207,-188,-173,-153,-262,-395,-424,-425,-441,-447,-461,-515,-601,-634]
 f[:,2]=[-99,-98,-101,-118,-136,-151,-143,-149,-139,-134,-127,-124,-120,-117,-116,-111,-103,-97,-86,-77,-70,-70,-60,-58,-68,-96,-115,-182,-275]
 if kk in [1,2,5]:
  f[2:12,1]=[-248,-234,-224,-227,-236,-231,-212,-211,-209,-215]
  f[16:21,1]=[-181,-162,-163,-280,-368]
 if kk in [2,4,7]:
  f[10:22,2]=np.array([-129,-129,-124,-128,-118,-117,-115,-98,-88,-79,-76,-73])
 if kk in [3,4,5,6,7]:
  f[5:13,1]=[-226,-244,-245,-216,-213,-204,-207,-222]
  f[14:22,1]=[-249,-227,-208,-173,-173,-193,-321,-415]
 if kk in [6,7]:
  f[2:5,1]=[-250,-236,-223]
  f[7:14,1]=[-235,-209,-208,-212,-219,-226,-264]
  f[15:19,1]=[-202,-188,-170,-164]
 t=grid13(f)
 # Keep a natural western descent above the channel. Reduce deformation well before the old watershed.
 t['wing']=True
 return t
def uplift(v,k,p):
 if k=='TER_L2e_Bedding':
  old=v.reshape(-1,57,3)
  q=old.mean(1).astype(float);v1=uplift(q,'bedding',p)
  return (old+(v1-q)[:,None,:]).reshape(-1,3).astype(v.dtype)
 w=deform13(v,k,p)
 if not p.get('wing'):return w
 c,l,r,d,e=np.array(p['bend']['samples']).T
 x,y,z=v.T
 w[:,0]=x+(w[:,0]-x)*geo.ramp(-350,-20,x-np.interp(y,c,l))
 return w
def adapt13(t,p):
 g={**t,'v':t['v'].copy()}
 for k in northern:
  ix=indices(t,k)
  g['v'][ix]=uplift(t['v'][ix],k,p)
 return g
def quick13():
 # terrain-only test includes all masks that contribute to shorecast.
 cams=rigs13()
 t=combine(shoregeom(detail('Court12B')),mountains());samples={}
 for k in range(8):
  par=refine13(k);t1=adapt13(t,par);r=check13(t,t1);wet={}
  for cid in ['P','D1','T','H']:
   p=cams[cid]['high']
   out,hi,_=shorecast(t1,'high',p,div=3.34)
   wet[cid]=dict(shore=out,crest=hi)
   print(k,cid,round(out['mean'],2),round(hi['mean'],2),string(out['delta'][:18]),flush=True)
  samples[k]=dict(controls=par['bend'],squeeze=r,water=wet)
  dump(A13/'bend.json',samples)
if __name__=='__main__':quick13()
