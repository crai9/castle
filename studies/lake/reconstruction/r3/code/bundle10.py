"""Independent optics challenge. Solve the core with loose west seats, then see where the other angles place them."""
from water9 import *
from solve3 import span, widths, rims, tips
fitRoot=A/'tenth';fitRoot.mkdir(exist_ok=True)
records=read(V/'fit/anchors.json')
cam0={n: np.array(q['fixed']['camera'])for n,q in read(coast/'sweep9.json').items()}
witness=['S01','S02','S04','S05','S06','S07','Field 0','Field 1']
def origin(n,j):return np.array(records[n]['Ridge9'][j]['xyz'])
def source(n):
 q=dict(records[n]['Quay9B']);q0=records[n]['Ridge9']
 for j in q0:q[j]=q0[j]
 return q
def sample(n):
 q=source(n)
 return list(q.keys()), np.array([x['xyz']for x in q.values()]),np.array([x['target'] for x in q.values()])
raw={n:sample(n)for n in records.keys()}
def delta(n,d):
 k,v,uv=raw[n];w=v.copy()
 for i,j in enumerate(k):
  if j.startswith('Keep '):w[i]+=d[8:11]
  if j.startswith(('Hall','Lantern')):w[i,2]+=d[11]
  if j=='Watch':w[i]=d[12:15]
  if j in ('Drum tip','Round pinnacle'):w[i,2]+=d[0]
  if j in ('Bell tip','Belfry tip'):w[i]+=d[1:4];w[i,2]+=d[4]
  if j in ('Dial','North dial','Clock north','Clock south'):w[i]+=d[1:4]
  if j.startswith('East '):w[i]+=d[5:8]
 return w
def coast10(n,p):
 q=read(coast/'sweep9.json')[n]['fixed']['shore'];xyz=np.array(q['xyz']);xyz[:,2]=-.18
 return xyz,np.array(q['obs'])[:,1]
controls={n:coast10(n,cam0[n])for n in cam0}
def waterloss(n,p):
 xyz,marks=controls[n]
 return (pixel(n,p,xyz)[:,1]-marks)/(22 if n=='low'else 56)
def solve10(n,d,west=1.,hydro=1.,tilt=1.,focus=1.,drift=1.,show=False):
 k,x,y=raw[n];v=delta(n,d);lo=n=='low';q=cam0[n]
 std=np.array([26,31,.92 if lo else 8.,7.,4.7,1.,3.8,415.,340.])
 scale=np.array([[32.,32.] if j.startswith(('S0','Field'))else [61.,69.] if j=='Watch'else[38.,41.]for j in k],float)
 mask=np.isin(k,witness);scale[mask]/=max(west,.0005)
 sd=np.array([.3 if lo else 5.,6. if lo else 38.])
 def fun(z):
  p=q+z*std
  u=pixel(n,p,v);e=(u-y)/scale
  eye=max(sd[0]-p[2],0)+max(p[2]-sd[1],0)
  rim=span(n,p,[40.93,35.6,113.],16.8)
  gl=pixel(n,p,lamps8()[[0,-1]])-lamp[n][[0,-1]]
  return np.r_[e.ravel(),slope(n,p)*tilt,(rim-(346 if lo else 228))/27.*focus,gl.ravel()*hydro/[62.,30.,62.,30.],waterloss(n,p)*hydro,eye*35.,z*drift,max(0.,abs(p[7])-1128.)/81.,max(0.,abs(p[8])-591.)/56.]
 opt=least_squares(fun,np.zeros(9),max_nfev=200,loss='soft_l1',f_scale=1.67)
 p=q+opt.x*std
 e=pixel(n,p,v)-y
 rms=lambda err:np.sqrt((err**2).sum(1).mean())
 out=dict(eye=p,core=rms(e[~mask]),west=rms(e[mask]),water=np.mean(abs(waterloss(n,p)))*(22 if lo else 56),lamps=rms(lampmiss(n,p)),errors=dict(zip(k,e)),e=e,target=y,keys=k)
 if show:print(n,' '.join(k1+' '+str(np.rint(u1).astype(int).tolist())for k1,u1 in zip(k,e)))
 return out
def solvepair(d,*args,show=False):
 result={n:solve10(n,d,*args,show=show)for n in cam0}
 pair={n:result[n]['eye']for n in cam0}
 k=witness[:-1];uv={n:np.array([source(n)[j]['target']for j in k])for n in cam0}
 p,g,r,t=tri('low',pair['low'],'high',pair['high'],uv['low'],uv['high']);oldp=np.array([origin('low',j)if j in records['low']['Ridge9']else records['low']['Quay9B'][j]['xyz']for j in k])
 tri0=dict(zip(k,np.c_[p,g,r,t,p-oldp]))
 if show:
  print('tri',np.c_[p,g,p-oldp].round(2))
  print('camera',pair['low'].round(2),pair['high'].round(2))
 return dict(d=d,pair=result,tri=tri0)
types={
 'old':[0,0,0.,0.,0,0,0,0,0,0,0,0,51.,6.,99.],
 'F':[-8.3,-2.6,-19.8,-12.42,-4.69,1.76,11.01,-2.51,0,0,0,0,51.09,6.45,108.84],
 'G':[-8.85,-4.11,-20.3,-12.4,-4.84,1.31,8.6,-1.6,-1.24,2.17,1.28,.04,65.,16.,108.64],
 'elev':[-10.,-2.58,-19.8,-12.4,-4.84,1.71,11.1,-3.2,-1.49,1.88,1.09,0.,51.,6.,99.],
 'castle':[-6.01,-1.59,-16.,-8.6,-2.02,.8,6.65,-.44,-1.36,1.61,1.33,0,65.,16.,109.],
 'true':[-12.,-4.3,-20.65,-17.,-4.72,2.85,12.8,-6.1,-2.21,2.,.45,.0,62.,16.,104.],
 'Jclock':[-8.,0.,0.,-4.5,-3.8,1.31,8.5,-1.7,-1.62,2.,1.35,.0,51.,6.,99.]
}
def batches():
 data={};rows=[]
 for tag,t in types.items():
  d=np.array(t);data[tag]={}
  for mode,args in {'witness':[1.,1.],'settle':[.51,.59],'core':[.09,.39],'gentle':[.63,.32,.64,.66,.59],'unlocked':[.01,.008,.33,.25,.23]}.items():
   res=solvepair(d,*args);data[tag][mode]=res
   a=np.array([[qa[k] for k in ('core','west','water','lamps')]for qa in res['pair'].values()]);s=np.rint(a.mean(0)).astype(int)
   t0=res['tri']['S04'];v=np.rint(t0[[0,1,2,3]]).astype(int)
   print(tag,mode,s,v,flush=True)
   rows.append([tag,mode,*a[0],*a[1],*t0[:4]])
 dump(fitRoot/'free.json',data)
 table(fitRoot/'cost.csv','case,regime,lowCore,lowWest,lowShore,lowLights,highCore,highWest,highShore,highLights,x,y,z,separation',rows)
if __name__=='__main__':batches()
