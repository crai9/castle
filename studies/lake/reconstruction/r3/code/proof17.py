from live17 import *
def slots17(g,X):
 readings=rays17();q=g['v'][indices(g,'R3_ScreenCourt_ArrowLoops')]
 phi,c,u,t,a,b=stage17(X)
 y=(q[:,:2]-X[:2])@t;x=(q[:,:2]-X[:2])@u
 marks=[]
 for j,off in enumerate(arc17):
  tr=q[(abs(y)<.001)&(abs(x-off)<.948)&(q[:,2]>z0+.01)&(q[:,2]<z1-.29)]
  top=tr[tr[:,2].argmax()]
  assert abs(top[2]-heights17[j])<.001
  uv=pixel('below',TEST['below'],top);target=readings['arc'+str(j+1)]
  marks.append(dict(id=j+1,xyz=top,uv=uv,target=target,error=np.linalg.norm(uv-target)))
 print('lower arch errors B',np.round([e['error']for e in marks],2))
 return marks
def hinge17(g,grey):
 f=Field(g,bed)
 v=g['v'][indices(g,'R3_ScreenEast_Knuckle')]
 p=v[v[:,2]<v[:,2].min()+.0001]
 chk=np.vstack([np.linspace(x,y,66)for x,y in zip(p,np.roll(p,1,axis=0))])
 margin=f(chk)-chk[:,2];assert margin.min()>.08
 return dict(sampled=len(chk),minimum=margin.min(),maximum=margin.max())
def after17(folder,base='Postern16',sight=True):
 d=R/folder
 X=np.array(read(d/'design.json')['south_court'])
 model15.wall=ward17
 model15.verify15(folder,base,False)
 proof16(folder,base,False)
 s={}
 for grey in (True,False):
  g=detail(folder,grey)
  row=inspect17(g,X,grey,preview=False)
  row.update(bearing_knuckle=hinge17(g,grey),lower=slots17(g,X))
  s['layout'if grey else'candidate']=row
 if sight:
  m=mountains()
  s['coverage']=visible14(combine(detail(base),m),combine(g,m),('R3_Screen',),1710,gates16())
 dump(d/'after/arcade-check.json',s)
if __name__=='__main__':after17(*sys.argv[1:])
