"""Cross-sections on the existing western rock. All stations and grades in metres."""
from trace import *
from variant import V
ids=['S01','S02']
def smooth(a,b,x):
    s=np.clip((x-a)/(b-a),0,1)
    return s*s*(3-2*s)
def retreat(v,amount=1):
    x,y,z=v.T
    # Keep western shelf, south tower and the high court bedding. Set the
    # high face farther east round the north corner, opening into the ravine.
    # The main mesh is sampled every 1.75m. Use a broad transition, no slit.
    lip=-85.8+11*smooth(54,74,y)
    ledge=22.4+.095*(y-30)+.09*(x+104)+.71*np.sin(.41*y+.15*x)+.48*np.sin(.89*x-.14*y)
    edge=lip-x+.48*np.sin(.43*y+.15*x)
    new=ledge+smooth(7.2,0,edge)*(60.42-ledge)
    weight=smooth(-110,-104,x)*smooth(lip+0.6,lip-0.6,x)*smooth(18,32,y)*smooth(90,74,y)
    out=v.copy()
    out[:,2]-=np.maximum(z-new,0)*weight*amount
    return out
def tri(a,name):
    j=list(a['names']).index(name)
    return np.unique(a['f'][a['ids']==j])
def preview(a,amount=1):
    q=tri(a,'TER_MainCliffCampus')
    v=a['v'].copy()
    v[q]=retreat(v[q].astype(float),amount)
    return dict(a,v=v)
def pair_at(y1,y2,s1=.65,s2=.65):
    # Ratio is the fraction of the way from the higher to the lower ray on a northing plane
    out={}
    for tag,y,s in zip(ids,[y1,y2],[s1,s2]):
        a,b=[eye[n]+r*(y-eye[n][1])/r[1]for n,p in zip(eyes,pairs[tag]) for r in [ray(n,p)]]
        out[tag]=a*s+b*(1-s)
    return out
def dims(pos):
    out=dict(V)
    for tag,(x,y,Z) in pos.items():
        X,Y,r,F,E,T=V[tag]
        out[tag]=(x,y,r,Z-T+F,Z-T+E,Z)
    return out
def shift(v,tag,towers):
    dx,dy,_,_,_,dz=np.subtract(towers[tag],V[tag])
    return v+[dx,dy,dz]
