from pathlib import Path
import json,sys, numpy as np
root=Path(__file__).resolve().parents[3]
def get(file):return json.loads(Path(file).read_text())
def dump(filename,data):Path(filename).write_text(json.dumps(data,indent=2,default=lambda x:x.tolist())+'\n')
def geometry(layout=False):return dict(np.load('measure/layout.npz' if layout else 'frozen/before/geometry.npz'))
def each(g):
 ids=g['ids']
 for i,name in enumerate(g['names']):
  a,b=np.searchsorted(ids,[i,i+1])
  if b>a:
   f=g['f'][a:b]
   yield str(name),g['v'][f.min():f.max()+1]
if __name__=='__main__':
 for layout in [True,False]:
  g=geometry(layout)
  print(len(g['names']),g['f'].shape)
  with open('measure/'+('grey' if layout else 'full')+'.txt','w') as out:
   for name,v in each(g):
    print(name,*np.round(v.min(0),2),*np.round(v.max(0),2),len(v), file=out)
