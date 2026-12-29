import solid7 as s
from solid7 import *
e,f='Ridge9','Quay9B'
s.sets.extend([e,f]);s.labels.extend(['E   /   Ridge','F   /   Quay'])
def boards9(out='pilots9',model=None):
 if model is None:model=['J','Lantern7',e,f]
 for k in ['solid','grey','canopy']:
  for n in s.locked+['wide','ivy','up','low','high','37','autumn','close','34','36']:
   if all((s.S/f'{name}-{k}-{n}.webp').exists() for name in model):s.board(n,k,models=model,key=out,w=590)
def sheets9(out='pilots9',model=None):
 if model is None:model=['J','Lantern7',e,f]
 for k in ['solid','grey','canopy']:
  for n in range(0,16,4):
   keys=(s.locked+['wide','ivy','up','low','high','37','autumn','close','34','36'])[n:n+4]
   paths=[s.S/f'{name}-{k}-{key}.webp' for key in keys for name in model]
   if not all(file.exists()for file in paths):continue
   width=376;heights=[round(width*Image.open(file).height/Image.open(file).width)for file in paths[::4]]
   canvas=Image.new('RGB',(4*(width+6)+10,sum(heights)+len(heights)*33+8),'#121d23')
   pen=ImageDraw.Draw(canvas)
   y=0
   for j,q in enumerate(keys):
    for i,name in enumerate(model):
     x=8+i*(width+6)
     im=Image.open(paths[j*len(model)+i])
     pen.text((x,y+7),s.labels[s.sets.index(name)]+'     '+s.names5[q],fill='#deebe8',font=font(14,True))
     canvas.paste(im.resize((width,heights[j]),Image.Resampling.LANCZOS),(x,y+30))
    y+=heights[j]+33
   (s.DASH/out).mkdir(exist_ok=True)
   canvas.save(s.DASH/out/f'sheet-{k}{n}.jpg',quality=94,subsampling=0)
if __name__=='__main__':
 boards9();sheets9()
