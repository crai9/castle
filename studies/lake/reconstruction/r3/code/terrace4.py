from grade4 import *
def face4(t,b):
 # Model the cut below the flight as joints in displaced rock instead of a single steep ramp.
 seed=np.random.default_rng(517449)
 soil=Field(t,bed)
 wall=Field(t,lambda k:not bed(k)and not k.startswith(('STUDY_','L2_','West_')))
 seeds=seed.uniform([21.2,0.],[51.5,1.],(490,2))
 aa,rr=seeds.T
 r0=np.sqrt(1-(aa/70.5)**2)*40.75
 rr=r0+2.89+rr*5.2
 g=p3.mid+aa[:,None]*p3.axis+rr[:,None]*p3.inland
 alt=soil(g);q=wall(g)
 ht=seed.uniform(.9,3.9,len(aa));mix=seed.uniform(.25,.82,len(aa))
 base=np.minimum(alt-17.,seed.uniform(2.,6.,len(aa)))
 ss=seed.uniform(.55,2.,len(aa));rd=ss*seed.uniform(.83,1.86,len(aa))
 # radial latitude beyond the last upper bench and clear of the hillside stair stringer.
 reach=np.minimum(2.45,np.maximum(.32,(rr-r0-1.07)/1.52))
 rd=np.minimum(rd,reach)
 allow=(alt>22.)&(alt<49.8)&(alt+ht<51.)&(q<0.)
 ivec=np.array([plane(.021+x/121.)[0]for x in aa])
 for dv in ringpoints(8,1.):
  test=g+dv*np.maximum(rd,ss)[:,None]*1.17
  allow&=wall(test)<0.
  allow&=(lowerpath(*test.T)<.36)|(alt+ht<47.36)
 b.tag='TER_R3'
 for i in np.flatnonzero(allow):
  c=np.r_[g[i],alt[i]]
  # Long embedded roots unify the fractured face and connect the lower toe.
  scar(b,c,ivec[i],rd[i],ss[i],ht[i],.17*rd[i],seed,seed.choice(['stonebed','rock','crag']),'Face',base[i]+.42,i%3!=0)
 return b
def base4(mode,tag):
 g,b=export_rocks(tag,mode)
 face4(g,b)
 return g,b
def whole4(mode,tag):
 g,b=base4(mode,tag)
 return combine(g,b.model())
if __name__=='__main__':
 mode,tag=sys.argv[1:3]
 t=whole4(mode,tag)
 v,rec=forest4(t,mode,tag)
 c=TEST
 F=alltrees(t,v,mode)
 for n in ['36','37','up','low','high','below','autumn','ivy','winter']:
  a,k,h=plantmap(F,n,tag,c[n],w=1050 if n in ['low','high']else 790)
  print(n,round(1./h.max(),2))
 diag(t,tag+'-plain','36',c['36'],w=920)
