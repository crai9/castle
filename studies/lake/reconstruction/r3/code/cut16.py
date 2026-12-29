from portal16 import *
X16=np.array(read(A16/'portal.json')['core0.0']['x'])
u16,t16,p16,q16=group16(X16)
B16=np.array([u16,t16])
z16=X16[3]
def local16(v):
 return (v[:,:2]-p16)@B16.T
def pos16(x,y,z):
 return np.r_[p16+np.array([x,y])@B16,z+z16]
def scope16(g):
 a=local16(g['v'])
 use=(abs(a[:,0]+2.5)<12)&(abs(a[:,1]-2)<9)&(abs(g['v'][:,2]-z16)<15)
 for k,j in Counter(g['names'][g['ids'][np.any(use[g['f']],axis=1)]]).most_common(40):
  vv=g['v'][indices(g,k)]
  print(k,j,len(vv))
 v=np.c_[np.arange(-10,7,1)]
 p=p16+np.stack(np.meshgrid(v.ravel(),np.arange(-6,10)),axis=-1)@B16
 for fn in [lambda k:k=='TER_MainCliffCampus',bed,None]:
  h,m,s=Field(g,fn)(p,True)
  print(Counter(m.tolist()).most_common(7))
  print(np.round(h.reshape(p.shape[:2])-z16).astype(int))
if __name__=='__main__':scope16(detail('Cloister15'))
