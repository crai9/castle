"""Independent lawn-safe winter placement. No dependencies on the old bearing.
Use list(PLACEMENT) in packet4, append edit after lantern4.remap and add
build(grey). Do not also use winter_bearing4. All dimensions in metres.
"""
import numpy as np
from mason3 import Store
from winter_ray4 import site

PLACEMENT=site(38.65)
X,Y,TIP,SCALE,ANGLE,FOOT=PLACEMENT
C=np.array([X,Y])
H=np.array([11.,-7.])/np.sqrt(170.)
K=np.array([7.,11.])/np.sqrt(170.)
CUT=80.746
NECK=104.224
HALF=np.array([3.90,4.10])*SCALE
COUNT=45
STAND=(-5.67,1.697,-5.72,1.480)
RISE=(NECK-CUT)/COUNT


def outline(over=0.):
    a,b,c,d=STAND
    hk=np.array([[a-over,d+over],[a-over,c-over],[b+over,c-over],[b+over,d+over]])
    return C+hk@np.stack([H,K])


def level(xy,z):
    return np.c_[xy,np.full(len(xy),z)]


def edit(key,v,grey=False):
    if 'R4_HighLantern' not in key:
        return v,None,key
    w=v.copy()
    # Preserve the lantern chamber and all loop lights. The lawn shadow
    # requires a shallower octagonal cap and a 0.532 m reduction in its cage.
    j=(v[:,2]-TIP)/SCALE+134.62
    near_axis=np.linalg.norm(v[:,:2]-C,axis=1)<1.61
    w[:,2]-=np.interp(j,[127.81,130.77,134.62],[0.,.532,1.666])*near_axis
    if key!='R4_HighLantern':
        return w,None,key
    assert abs(j[0]-56.)<.0001 and abs(j[12]-90.)<.0001
    # Retain the actual battered shaft as the lower support, resetting the
    # first twelve points to the four planes of this site's pier.
    for i,(ov,z) in enumerate([(.235,FOOT),(.155,v[4,2]),(0.,v[8,2]),(0.,CUT)]):
        w[4*i:4*(i+1)]=level(outline(ov),z)
    # Replace the covered lower bosses, shorten the drain to its first
    # exposed fixing, and raise the bottom rings of the upper shell.
    base=(abs(j-90.)<.0001)&(np.arange(len(j))>=16)
    assert base.sum()==20
    drain=(abs(j-99.26)<.0001)&(np.linalg.norm((v[:,:2]-C)/SCALE-[3.99,3.94],axis=1)<.071)
    use=(v[:,2]>=NECK)|base|drain
    use[:16]=True
    w[base,2]=NECK
    w[drain,2]=NECK+.078
    return w,use,key


def clip(poly,normal,limit):
    out=[]
    d=poly@normal-limit
    for i in range(len(poly)):
        if d[i-1]*d[i]<0.:
            s=d[i-1]/(d[i-1]-d[i])
            out.append((1.-s)*poly[i-1]+s*poly[i])
        if d[i]<=0.:
            out.append(poly[i])
    return np.array(out)


def cap_outline(z):
    # Five controlling shoulders. Keep the garden drum free through the top
    # of its parapet. Only above that crest may the shaft return north.
    a,b,c,d=STAND
    x,y=HALF
    def ramp(*pts):
        return np.interp(z,*zip(*pts))
    east=ramp((CUT,2.286),(83.,2.893),(97.6,2.895),(NECK,x))
    west=ramp((CUT,-7.99),(NECK,-x))
    north=ramp((CUT,5.03),(NECK,y))
    south=ramp((CUT,-6.019),(NECK,-y))
    plan=np.array([[west,north],[west,south],[east,south],[east,north]])
    for normal,dim in [(H,ramp((CUT,b),(NECK,6.59))),
            (-H,ramp((CUT,-a),(NECK,6.59))),
            (K,ramp((CUT,d),(93.775,2.337),(94.62,2.337),(NECK,6.60))),
            (-K,ramp((CUT,-c),(NECK,6.60)))]:
        plan=clip(plan,normal,dim)
    return plan+C


def build(grey=False):
    b=Store(grey)
    b.tag='R4_LanternTransfer'
    # A solid corbelled head with full-width through courses. The overhang
    # is limited by both the roof of the Far Peak and the end drum.
    for k in range(COUNT):
        lo=CUT+k*RISE
        hi=lo+RISE
        p=cap_outline(hi)
        c=p.mean(0)
        inset=.008 if k<COUNT-1 else 0.
        b.layers('Bonds','trim' if k in (0,1,19,20,43,44) else 'wall',
                 [level(p,lo),level(p,hi-.057),level((p-c)*(1-inset)+c,hi)])
    if not grey:
        for z in (64.561,71.295,78.893,80.403):
            b.layers('WaterTable','trim',[level(outline(ov),z+h)
                      for ov,h in ((-.019,0.),(.059,.063),(.059,.161),(.022,.209),(-.019,.252))],
                      ring=True,decor=True)
        # Narrow bonded quoins on each return. Joint reveals are closed
        # against the face of the existing solid rather than paper planes.
        poly=outline()
        for i in range(4):
            p,q=poly[i],poly[(i+1)%4]
            u=(q-p)/np.linalg.norm(q-p);n=u[::-1]*[1.,-1.]
            for j in range(28):
                z=64.918+j*.503
                if (z<71.55 and z+.484>71.295) or z+.484>78.893:continue
                w=.543 if (i+j)%2 else .762
                for corner,d in ((p,1.),(q,-1.)):
                    b.block('Quoin','wall',corner+d*u*(.023+w*.5)+n*.012,z,z+.484,w,.062,
                            np.arctan2(u[1],u[0]),True)
    return b
