from barrel19 import *
def ribs19(b):
 # Remove the dial buried by the transverse ChimeLink. Leave the field and south-facing timepieces.
 for item,L in [('DialStone',2),('DialMarks',14)]:
  key='R3_Chimes_'+item
  if key in b.data:
   rows=b.data[key]
   assert len(rows)==4*L
   b.data[key]=rows[L:]
def setup19(d=model15.d12,leaves=False):
 move,forms=setup18(d,leaves)
 def augment(grey):
  a=forms(grey)
  b=next(t for t in a if 'R3_S04_Roof'in t.data)
  ribs19(b);replace19(b)
  return [*a,additions19(grey)]
 return move,augment
def sample19(g):
 u=stairpts19()
 # Rotate the three breadth sections around the centreline. Both sides are
 # tested through the approaches as well as the first and last tread.
 for name,l in lane.paths().items():u[name]=l
 p=np.array([9.8685,153.387])
 steps=np.array([xyz(p-[0,.157+(.5+i)*.321],65.312-(i+1)*(1.298/8))for i in range(8)])
 u['courtSteps']=steps[::-1]
 # The top tread is embedded into the threshold. The closed door lies farther on.
 u['courtSteps']=np.vstack([u['courtSteps'],[9.8685,153.302,65.312]])
 section={}
 for key,line in u.items():
  f=np.gradient(line[:,:2],axis=0);f/=np.linalg.norm(f,axis=1)[:,None]
  section[key]=dict(points=line,offsets=f[:,::-1]*[-1.,1.],width=(.6 if key not in ['north_gallery','turning_bay']else .98))
 return section
def shell19(g,path,verbose=False):
 # Near, crossing and long-gallery faces only. Compare at five lateral stations
 # and three body heights, and sample the empty volume above every landing.
 items=[]
 for k,item in path.items():
  l=item['points'];width=item['width'];v=item['offsets']
  for f in np.linspace(-1.,1.,5):items.append(np.c_[l[:,:2]+v*(width*f),l[:,2]])
 p=np.vstack(items)
 tri=g['v'][g['f']]
 take=np.all(tri.max(1)>=p.min(0)-[.82,.82,1.],axis=1)&np.all(tri.min(1)<=p.max(0)+[.82,.82,8.],axis=1)
 t={**g,'ids':g['ids'][take],'f':g['f'][take]}
 tri=tri[take];lo=tri[:,:,2].min(1);hi=tri[:,:,2].max(1)
 errors={};measured=[];mistakes=[]
 for h in np.unique(p[:,2]):
  q=p[abs(p[:,2]-h)<.00001]
  m=(hi<h+2.58)&(hi>h-.5)
  z,ids,_=Field({**t,'ids':t['ids'][m],'f':t['f'][m]})(q,True)
  h1=(lo>h+.005)&(lo<h+7.5)
  neg,srf,_=Field({**t,'v':t['v']*[1.,1.,-1.],'ids':t['ids'][h1],'f':t['f'][h1]})(q,True)
  delta=abs(z-h);err=delta>.002
  if err.any():
   mistakes.append((h,Counter(ids[err]),q[err][:3],z[err][:3]))
  measured.append((delta.max(),min(-neg-h)))
 if verbose:
  print('passage',len(p),max(e[0]for e in measured),min(e[1]for e in measured),str(mistakes)[:490])
 return dict(checked=len(p),error=max(e[0]for e in measured),head=min(e[1]for e in measured))
def make19(n='Lantern19',tag='q19'):
 prepare17(n,tag,ctor=setup19,extra=dict(hood=hood18,chimney=chim18,courses=heights18,dormers=proposal18(),lights=lightspec18,return_top=cap19,lower_run=z19,steps=24,annex=ridge19,pot=stack19),desc='Lower gallery entering the north stair chamber and small turret, seated gable')
 dump(R/n/'stairs19.json',sample19(None))
if __name__=='__main__':
 if sys.argv[1:]==['trial']:
  for grey in [True,False]:
   g=combine(test19(grey),additions19(grey).model())
   terminal19(g);shell19(g,sample19(g),True)
   if not grey:
    exposed19(g,pairs15()['core'])
    for k in 'NCU':
     n=orig13[k];diag(g,'live19',n,pairs15()['core'][n],674,boxes19[k])
 else:make19(*sys.argv[1:])
