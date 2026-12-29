from screen4 import *
def swale5(v,k):
 x,y,z=v.T
 south=ease(-100.,-73.,y)*ease(-15.,-41.,y)
 land=ease(-137.,-117.,x)*ease(-77.,-96.,x)
 v0=4.54+.058*(y+71)+.55*np.sin(x*.30-y*.22)+.431*np.cos(x*.16+y*.24)
 dz=south*land*ease(-1.,5.,z)*np.maximum(0,z-v0)*.724
 if k=='TER_L2e_Bedding':
  # Never flatten an outcrop. The stone moves with its central bedding station.
  h=np.max(dz.reshape(-1,57),axis=1)
  dz=h.repeat(57)
 q=v.copy();q[:,2]-=dz
 return q
def switch5(key,q):
 old=shelter(key,q);x,y,z=q.T
 if key=='low':
  u,v=pixel(key,TEST[key],q).T
  ward=(u>3500.)&(u<4550.)&(y< -31.)&(x< -82.)&(y> -120.)
  cover=np.interp(u,[3500,3560,3660,3780,3890,4020,4140,4220,4310,4460,4550],[1690,1960,2090,2120,2070,1910,1870,1880,1790,1470,1280])
 else:
  u,v=pixel(key,TEST[key],q).T
  ward=(u>3910.)&(u<4490.)&(y< -32.)&(x< -93.)&(y> -106.)
  cover=np.interp(u,[3910.,3990.,4068.,4140.,4240.,4370.,4490.],[1450.,1610.,1670.,1675.,1647.,1555.,1360.])
 return np.where(ward,np.minimum(old,v-cover),old)
def clip5(t,v,tag,d,mode):
 from grove4 import extras
 rec=extras(t,v,tag,d,mode)
 pts=rec['pos'].copy();pts[:,2]+=rec['h']*1.077
 sel=(switch5('low',pts)>-3.)&(switch5('high',pts)>-3.)
 if not sel.all():
  rec={k:w[sel]for k,w in rec.items()};np.savez(d/'packet/grove.npz',**rec)
  table(d/'grove.csv','zone,x,y,ground,height,embed,tint,grade',([name,*pt,h,c,int(i),s]for name,pt,h,c,i,s in zip(rec['label'],rec['pos'].round(3),rec['h'].round(3),rec['cover'].round(3),rec['tint'],rec['slope'].round(3))))
 return rec
