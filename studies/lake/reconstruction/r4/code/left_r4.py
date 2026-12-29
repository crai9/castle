"""Optional left garden drum probe. Detail-only, after garden_r4.edit. Pure numerical operation."""
import garden_r4 as g
import numpy as np
C=np.array([-4.89,.45])
def edit(key,v,grey):
 if grey or key!=g.GA[0]:return v,None,key
 assert len(v)==50350
 w=v.copy()
 for i,(turn,top,width) in enumerate([(-7.5,84.23,.88),(-1.,84.36,.72),(-8.,84.33,.65)]):
  a=37438+1748+i*632
  p=g.local(v[a:a+308])
  assert abs(p[:154,2].max()-81.885)<.001 and abs(p[154:,2].max()-86.585)<.001
  q=p[:154]
  t=np.deg2rad(-90+i*45);d=np.array([np.cos(t),np.sin(t)])
  r=np.deg2rad(turn);rot=np.array([[np.cos(r),np.sin(r)],[-np.sin(r),np.cos(r)]])
  q[:,:2]=C+(q[:,:2]-C)@(np.eye(2)*width+(1-width)*np.outer(d,d))@rot
  q[:,2]=83.515+(q[:,2]-79.915)*(top-83.515)/1.97
  p[154:,2]+=.58
  w[a:a+308]=g.world(p)
 return w,None,key
def build(grey):
 b=g.Store(grey);b.tag=g.GA[int(grey)]+'_Drum'
 if not grey:
  # Return to the old shaft on each side. The drum has 32 sides and radius 2.69.
  for i in range(16):
   d=g.fac(np.deg2rad(-180+np.array([i,i+1])*11.25))
   s=[]
   for z,r in [(84.695,2.73),(84.775,2.84),(84.905,2.84),(84.96,2.73)]:
    outer=np.where(np.isin([i,i+1],[0,16]),2.665,r)
    p=np.vstack([C+2.632*d[::-1],C+outer[:,None]*d])
    s.append(g.world(np.c_[p,np.full(4,z)]))
   b.layers('Belt','trim',s,decor=True)
 return b
