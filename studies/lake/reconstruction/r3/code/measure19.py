"""Photometric sampling of native references and native Cycles views. No change to the plates."""
from pathlib import Path
from PIL import Image
import numpy as np,csv,json,sys
def samples(path,x,y):
 m=np.asarray(Image.open(path).convert('RGB'))
 for label,box in [('air',(1430,42,1630,224)),('dark',(1620,580,1720,923)),('key',(1860,614,1930,937)),('moon',(1974,641,2033,1022)),('veil',(2082,502,2161,673)),('peak',(1637,472,1919,557)),('front',(1742,705,1789,751)),('eaves',(1763,392,1861,443))]:
  l,t,r,b=box
  if l<x or t<y or r>x+m.shape[1] or b>y+m.shape[0]:continue
  v=m[t-y:b-y,l-x:r-x].reshape(-1,3);grey=np.median(v@np.array([.2126,.7152,.0722]))
  print(label,np.median(v,axis=0).astype(int),np.percentile(v,[5,95,99]).astype(int))
def read(name='r3_crown18'):
 d=Path('build/refinements')/name
 for key in json.loads((d/'recipe.json').read_text())['views']:
  if key['light']!='night':continue
  print(key['name'])
  n=key['name']+'.png'
  for sub in ['reference/','after/cycles-']:
   f=d/(sub+n)
   if f.exists():samples(f,*key['crop'][:2])
if __name__=='__main__':read(*sys.argv[1:])
