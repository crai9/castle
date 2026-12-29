from solid7 import *
from wooded4 import preview
def fore(folder,keys=locked+['wide','ivy','close','autumn','up','low','high','34','36','37']):
 g=detail(folder);k0=len(g['names'])
 tag=read(R/folder/'design.json')['stand']if folder!='J'else ''
 v=dict(np.load(M/(tag+'-forest.npz'))) if tag else {}
 # Include the entire frozen tree layer over both scenes. Geometry only. Treat each of the sprays as opaque.
 woods=replace_forest(dict(np.load(M/'J-trees.npz')),v)
 if tag:woods=combine(woods,preview(dict(np.load(R/folder/'packet/grove.npz'))))
 f=combine(g,woods,mountains());del woods,v
 from geom3 import color
 nm=np.r_[f['names'],np.array(['sky'])]
 rc=np.array([art(k) for k in nm],float)
 summ={};orig=folder=='J'
 for key in keys:
  m,w,h=cam5(key,min(1656,int(size[namebase.get(key,key)][0])))
  a0,d=raster_faces(g,m,w,h);ids0=np.r_[g['ids'],-1][a0]
  a,d=raster_faces(f,m,w,h);ids=np.r_[f['ids'],-1][a]
  alpha=1.-.119*((np.roll(ids,1,axis=0)!=ids)|(np.roll(ids,1,axis=1)!=ids))
  im=Image.fromarray(np.uint8(rc[ids]*alpha[...,None]))
  im.save(S/f'{folder}-canopy-{key}.webp',quality=89,method=2)
  summ[key]={}
  for name in ['field','S01','S02','S03','S04','S05','S06','S07','S09','S10','S11','glass','oriel','clock','gate','watch','hall','spire']:
   mask=np.char.startswith(nm,'R3_'+name)|np.char.startswith(nm,'West_'+name)
   pref=dict(field=('L3_',)if orig else('R3_Field_',),S04=('P3_HighNeedle',)if orig else('R3_S04',),glass=('R3_Suns','R3_Porch','R3_Propagation','R3_GlassWalk','R3_Orangery'),oriel=('R3_Range_',),clock=('STR_ClockBellTower','Rear_Bell','Rear_BelfryCrown'),gate=('STR_HillsideGatehouse','STR_Wisteria'),watch=('R3_Watch_',),hall=('STR_GreatHall',),spire=('STR_EastSpireTower',)).get(name)
   if pref:mask=np.array([k.startswith(pref)for k in nm])
   plain=np.count_nonzero(mask[ids0]);seen=np.count_nonzero(mask[ids])
   if plain:summ[key][name]=[plain,seen,round(100*seen/plain,2)]
  print(folder,key,'field',summ[key].get('field'),'glass',summ[key].get('glass'),'S09',summ[key].get('S09'),flush=True)
 dump(R/folder/'after/canopy-masks.json',summ)
if __name__=='__main__':
 for folder in sys.argv[1:]:fore(folder)
