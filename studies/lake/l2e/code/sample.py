from basin import *
from survey import *
def at(xs,ys,z,x,y,diag=None):
 i=(np.searchsorted(xs,x)-1).clip(0,len(xs)-2);j=(np.searchsorted(ys,y)-1).clip(0,len(ys)-2)
 u=(x-xs[i])/(xs[i+1]-xs[i]);v=(y-ys[j])/(ys[j+1]-ys[j])
 a=z[j,i];b=z[j,i+1];c=z[j+1,i+1];d=z[j+1,i]
 cross=a-b+c-d
 uv=np.minimum(u,v)
 if diag is not None:uv=np.where(diag[j,i],uv,np.maximum(0,u+v-1))
 return a+(b-a)*u+(d-a)*v+uv*cross
def slab(a,x,y):return at(a[0,:,0],a[:,0,1],a[...,2],x,y)
main=V['TER_MainCliffCampus'][:181*193].reshape(181,193,3)
def terrain(x,y,vals,diag=None,campus=main):
 near=(x>=-148)&(x<=188)&(y>=-210)&(y<=105)
 z=at(*vals,x,y,diag)
 if np.any(near):
  z[near]=np.maximum(z[near],slab(campus,x[near],y[near]))
 return z
def check(k,vals,diag=None):
 a=ribbon(k);y=np.arange(a[0,0,1],a[-1,0,1],.25)
 for j in (0,1,2):
  x=np.interp(y,a[:,0,1],a[:,j,0]) if j<2 else np.mean(channel(y,k),axis=0)
  z=terrain(x,y,vals,diag)
  bad=z<Z+.01 if j<2 else (z>Z)&(y>-509)&(y<banks[k][-1][0]-10)
  print(k,j,'min z',round(z.min(),1),'breaks',sum(bad),[(round(y[b[0]],1),round(y[b[-1]],1),round(x[b[0]],1)) for b in np.split(np.where(bad)[0],np.where(np.diff(np.where(bad)[0])>1)[0]+1) if len(b)][:16])
if __name__=='__main__':
 for k in banks:check(k,land(k))
