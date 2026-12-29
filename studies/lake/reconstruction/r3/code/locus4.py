from forest4 import *
from green3 import replace_forest
def occlusion(t,f,c,n,box,tag):
 use=combine(t,f)
 a,d=crop3(n,c,box,705,t)
 b,e=crop3(n,c,box,705,use)
 tags=np.r_[t['names'],np.array(['.'])];s=np.r_[use['names'],np.array(['.'])]
 sel=(np.char.startswith(tags,'R3_Field_')[a])if tag=='oval' else ((np.char.startswith(tags,'R3_')|np.char.startswith(tags,'West_'))[a])
 shadow=(b!=a)&sel
 print(n,tag,'lost',round(100*shadow.sum()/max(1,sel.sum()),1),'% of',sel.sum(),Counter(s[b[shadow]].tolist()).most_common(6))
 for pos in [a,b]:
  mask=sel if pos is a else shadow
  if not mask.any():continue
  y,x=np.where(mask);X=x*(box[2]-box[0])/705+box[0];Y=y*(box[2]-box[0])/705+box[1]
  q=c[:3]+rays(n,c,np.c_[X,Y],False)/(e if pos is b else d)[y,x,None]
  print('  bounds',*np.percentile(q,[10,50,90],0).round(1).tolist())
def visible(g,n,c,u,v):
 a,d=crop3(n,c,(0,0,*size[n]),1536,g)
 x=np.rint(np.asarray(u)/size[n][0]*1536).astype(int);y=np.rint(np.asarray(v)/size[n][0]*1536).astype(int)
 for j,q in zip(u,x):
  sel=(a[:,q]!=-1)
  dd=np.where(sel)[0]
  z=c[:3]+rays(n,c,np.c_[[j]*len(y),v],False)/np.maximum(1e-7,d[y,q,None])
  print(j,*(('%d/%d/%d'%(p[0],p[1],p[2])if i>=0 else '-')for i,p in zip(a[y,q],z)))
def run():
 mode='arcade';t=full4(mode);cam=cams4(mode)
 v=dict(np.load(M/'leaf4-forest.npz'))
 f=replace_forest(dict(np.load(M/'J-trees.npz')),v)
 for n,box,tag in [('low',[1350,2140,2247,2798],'oval'),('high',[1540,1325,2580,2050],'oval'),('low',[2480,997,4020,2250],'west'),('high',[2850,600,4240,1627],'west')]:
  occlusion(t,f,cam[n],n,box,tag)
 print('low');visible(t,'low',cam['low'],[1970,2710,3065,3530,3890,4200,4400,4580,4920,5240,5490,6059,7020],[855,1010,1260,1480,1770,2070,2270,2420,2710,2840])
 print('high');visible(t,'high',cam['high'],[2420,2840,3360,3760,4170,4650,5380,6130,6670],[700,910,1250,1460,1690,1960,2140])
 print('36');visible(t,'36',cam['36'],[170,293,410,515,680],[60,120,210,340])
 for name in [k for k in v if ('Bank' in k or 'Rear' in k or 'Scree' in k)and not 'Grove'in k and not 'Spec' in k][:20]:
  x,y,z=v[name].T;sel=(y>176)&(y<295)&(x>-89)&(x<-24)&(z>21)
  if sel.any():print(name,sel.sum(),len(v[name]),v[name][sel].min(0).round(1),v[name][sel].max(0).round(1))
if __name__=='__main__':run()
