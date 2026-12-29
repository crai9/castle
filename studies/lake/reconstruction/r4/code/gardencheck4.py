"""Retain and test competing fits on the actual model at its exact registered camera."""
from edit4 import *
import garden_r4 as ga, csv,sys
from section4 import Region
from functools import partial
def tests(g,stage,grey):
 marks=[r for r in csv.DictReader((N/'evidence/garden.csv').open())if r['stage']==stage and r['layer'] in ('a','d','h','H','s','b')]
 assert len(marks)==34,len(marks)
 p=np.array([[float(r[k])for k in ('world_x','world_y','z')]for r in marks]);ref=np.array([[float(r[k])for k in ('observed_x','observed_y')]for r in marks])
 err=np.linalg.norm(uv('above',p)-ref,axis=1)
 picks=np.rint(ref).astype(int)
 tags=np.array([code(k,'Y')for k in g['names']]+['sky'])
 sel=select(g,lambda k:k==ga.GA[int(grey)])
 from scipy.spatial import cKDTree
 physical=np.array([r['note']=='actual crown vertex'for r in marks])
 d=cKDTree(sel['v']).query(p[physical])[0]
 ix,z=cast(g,'above',box=[0,0,1780,1100])
 lab=tags[ix[picks[:,1],picks[:,0]]]
 score=dict(rms_px=float(np.sqrt(np.mean(err**2))),part=dict(Counter(lab)),actual_heads=len(d),max_head_miss_m=d.max())
 print(stage,grey,score,flush=True)
 if stage=='old':return score
 if not grey:assert score['part']['GA']>=33 and d.max()<.001,score
 # Include all scene triangles, not just the two ranges. Two independent walk reserves.
 r=Region(g,[-26,60,55],[26,124,105])
 for h in (79.20,83.13):
  for j,(x,y,d0,d1)in enumerate([(.24,10.,.72,3.06),(10.,36.95,.72,5.60)]):
   xx,yy=np.meshgrid(np.linspace(x,y,165),np.linspace(d0,d1,45))
   v=ga.world(np.c_[xx.ravel(),yy.ravel(),np.zeros(xx.size)])
   a,fa=r.vertical(v,h+.005,h-.3,walkable=True)
   b,fb=r.vertical(v,h+.012,h+10)
   pt=ga.world([[x,(d0+d1)/2,h],[y,(d0+d1)/2,h]])
   hit,who=r.sweep(pt,(d1-d0)/2,.005,2.60)
   key=f'{h}/{j}'
   score[key]=dict(count=len(a),max_out=np.max(abs(a-h)),min_head=float(np.min(b-h)),blocked=dict(Counter(who)))
   print(stage,key,score[key],flush=True)
   assert not len(hit) and np.min(b-h)>2.599 and np.max(abs(a-h))<.002
 return score
def audit(m='Y',experiment=True):
 result={}
 for grey in [False,True]:
  g=geometry(m,grey);row={};result[str(grey)]=row
  if experiment:
   row['before']=tests(g,'old',grey)
   g=merge(transform(g,[partial(ga.edit,option='seat')],grey),ga.build(grey,'seat'))
  row['seat']=tests(g,'seat',grey)
 save(M/f'garden-{m}.json',result)
if __name__=='__main__':audit(sys.argv[1],sys.argv[1]=='Y')
