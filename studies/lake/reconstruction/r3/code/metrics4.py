from terrace4 import *
def inventory():
 for grey in [True,False]:
  n='layout' if grey else 'candidate'
  src={**dict(np.load(M/f'J-{n}-raw.npz')),**dict(np.load(M/f'J-{n}-extra.npz'))}
  cat=catalogue(grey);C=Counter()
  go=edited4('arcade')
  print(n)
  for k,m in cat.items():
   if k.startswith('L3_'):continue
   if k not in src:continue
   v=src[k]
   if k=='TER_DistantValley':v=finer(grey)['v']
   w,sel,name=go(k,v,grey,'arcade')
   if w is None or sel is not None or k!=name:print(k,name,None if sel is None else (len(sel),int(sel.sum())))
   if sel is not None:
    t=sel[src[k+'_f']]
    assert np.all(t.all(1)==t.any(1)),k
   if w is None or sel is not None or k!=name or not np.array_equal(w,v):
    if m['links']!=1 or m['modifiers']:print('links',k,m['links'],m['modifiers'])
    C[part(k)]+=1
  print('touched',sum(C.values()))
  b=pieces4('arcade',grey);print('pieces',sum(len(z.data)for z in b))
def loads4(g,record=None):
 samples=[]
 for k in g['names']:
  if (k.startswith(('R3_','West_'))and k.endswith(('_Foot','_Podium','_Plinth','_Foundation','_SpringPier','_Buttress','_Base','_Pier','_Spine','_Core','_Apron','_Access','_Cheek','_Retaining','_HillBase','_Stand','_Post')))or k in ('P3_HighLantern','P3_HighRange','R3_WestLantern','P4_MiddleSpire','STR_CampusPlateauSlabs','STR_RearHighLantern','STR_RearHighGallery','P3_HighBlock','P3_HighFarPeak','STR_EastGothicWing','STR_EastSpireTower','STR_EastConicalTower','STR_ClockBellTower','STR_TallGrandTower','P3_RetainingWalls','STR_RearHighKeep','STR_RearHighFarPeak'):
   v=g['v'][indices(g,k)]
   sel=v[:,2]<v[:,2].min()+.001
   if v[sel,2].min()>65.1:continue
   samples.append((k,v[sel]))
 f=Field(g,bed)
 pts=np.vstack([v for k,v in samples]);h,q,sl=f(pts,True);d=h-pts[:,2];j=0;out={}
 for name,points in samples:
  i=j;j+=len(points);a=d[i:j]
  out[name]=dict(z=points[:,2].min(),min=a.min(),max=a.max(),count=j-i,soil=sorted(set(q[i:j])),worst=points[a.argmin()])
  if a.min()<-.001:print(name,round(a.min(),2),round(a.max(),2),points[a.argmin()].round(1),q[i+a.argmin()])
 if record:dump(M/(record+'-support.json'),out)
 return out
def test():
 inventory()
 for m in ['west','arcade']:
  for grey in [False,True]:
   g=dry4(m,grey)
   print('support',m,grey,len(g['names']))
   loads4(g,'trial-'+m+'-'+str(grey))
if __name__=='__main__':test()
