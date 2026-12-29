from live19 import *
from winter11 import treads
def seatsAgain19(g):
 doc={}
 ff=Field(g,bed);bw=Field(g,lambda k:k in ['P3_RetainingWalls','STR_RearHighRetaining'])
 solids=['R3_EastGable_Foot','R3_RoundLink_SpringPier','R3_Small_Foot','R3_Rotunda_Foot','R3_Hearth_Shoe','R3_Hearth_Return']
 for key in solids:
  x=g['v'][indices(g,key)]
  v=x[x[:,2]<x[:,2].min()+.003]
  h=(bw if key.endswith('_Shoe')else ff)(v)-v[:,2]
  assert min(h)>.16,(key,h)
  doc[key]=dict(count=len(h),min=h.min(),max=h.max())
 return doc
def compare19(g):
 ref=g['v'][indices(g,'R3_Small_Lights')]
 pt=ref[ref[:,2]<67.54]
 mids=(pt.min(0)+pt.max(0))*.5
 q=g['v'][indices(g,'R3_EastGable_Slate')]
 v=q[(q[:,1]>158.7)&(q[:,2]>70.765)].mean(0)
 pot=g['v'][indices(g,'R3_Hearth_Pot')]
 w=pot[pot[:,2]>70.825].mean(0)
 readings0={'slit':mids,'ridge':v,'stack':w}
 print('actual points',readings0)
 result={}
 for k in 'NC':
  result[k]={}
  for name,p in readings0.items():
   info=survey18(g,k,p[None],reference18('P08' if name=='slit'else 'P07',k,name))
   print(k,name,info['delta'].round(1),info['hit'])
   result[k][name]=info
 return result
def staircheck19(t):
 # Structural ray tests independent of both local geometry builders.
 obs=shell19(t,sample19(t),True)
 assert obs['error']<.003 and obs['head']>=2.18
 old=treads(t,False,1683)
 assert all(x['lost']==0 for x in old.values()),old
 return dict(walk=obs,winter=old,seating=seatsAgain19(t))
def report19(n='Lantern19',prev='Crown18',sight=True):
 report18(n,'Arcade17',False)
 d=R/n
 doc={}
 for key,grey in [('layout',True),('candidate',False)]:
  g=detail(n,grey)
  doc[key]=staircheck19(g) if not grey else dict(walk=shell19(g,sample19(g),True),seating=seatsAgain19(g))
  assert doc[key]['walk']['error']<.003
 doc['obs']=compare19(g)
 doc['visible']=exposed19(g,pairs15()['core'])
 dump(d/'after/landing-check.json',doc)
 if sight:
  sky=mountains()
  doc['coverage']=visible14(combine(detail(prev),sky),combine(g,sky),('R3_RoundLink_','R3_Small_','R3_Rotunda_','R3_EastGable_','R3_Hearth_'),1732,gates16())
  dump(d/'after/landing-check.json',doc)
if __name__=='__main__':
 if sys.argv[1:]==['trial']:
  f=dict(np.load(M/'q19-raw.npz'))
  print(staircheck19(f));compare19(f)
 else:report19(*sys.argv[1:])
