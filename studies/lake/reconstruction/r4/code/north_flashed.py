"""Independent LC lantern and NF hip. Bind edit and build after the Q corrections."""
from math import pi, radians
import numpy as np
from mason3 import Store, towerwall, ringpoints, skinfaces

LC = np.array([-37.950, 157.663])
NF = np.array([-12.520, 164.160])
LC_OLD = np.array([83.253, 83.593, 84.253, 84.473, 84.913, 85.768, 87.863, 88.093, 89.69])
LC_NEW = np.array([83.253, 83.593, 83.935, 84.085, 84.275, 84.805, 87.335, 87.565, 89.69])
HIP = (105.340, -.236, .672, .150, -1.960)
FLUE = np.array([-10.389,163.308])
FRAME = ringpoints(4,1.,pi/16)[:2]


def loggia(b, phase=77., sill=84.44, head=86.53, width=1.44):
    """A truly open octagonal lantern seated on the retained circular deck."""
    b.tag = "R3_S06_Loggia"
    towerwall(b, LC, 2.37, 2.04, 8, radians(phase), 84.275, 87.335,
              [(84.275,87.335,width,sill,head-.50,.50,.038,1,
                dict(glass=None,splay=.012,ns=8,relief=.07))])


def hip_rings(spec=HIP):
    h, dx, rx, ry, dy = spec
    v = ringpoints(8, 1., pi/2-pi/16)
    def level(z, s, off):
        return np.c_[NF+v*np.asarray(s)+[off,0.],np.full(8,z)]
    roof = np.array([level(100.72, 3.01, 0.), level(100.954, 2.92, 0.),
                     level(101.397, 2.657, -.039), level(h, [rx,ry], dx)])
    roof[-1,:,1] += dy
    # Keep the old cornice seat. Retreat above it to clear the adjoining
    # shaft's window head, tracery, stone sill and circular string courses.
    axis = NF - np.array([-22.027, 162.008])
    axis /= np.linalg.norm(axis)
    for ring,dist in zip(roof[1:], (1.622,1.343,1.265)):
        s = (NF-ring[:,:2]) @ axis
        for i,j in ((2,1),(3,4)):
            if s[i]>dist:
                assert s[j]<dist
                ring[i] += ((s[i]-dist)/(s[i]-s[j]))*(ring[j]-ring[i])
    return roof


def flashing(v, spec=HIP):
    # Conform both annular edge loops to the new triangulated hip at the chimney.
    roof = hip_rings(spec)
    f = skinfaces(8,len(roof))
    tri = roof.reshape(-1,3)[f]
    q = v.astype(float).copy()
    z = np.full(len(v), -np.inf)
    for a,b,c in tri:
        B = np.c_[b-a,c-a][:2]
        if abs(np.linalg.det(B))<1e-9:
            continue
        x,y = (np.linalg.inv(B) @ (v[:,:2]-a[:2]).T)
        ok = (x >= -1e-6) & (y >= -1e-6) & (x+y <= 1.+1e-6)
        u = a[2]+x*(b[2]-a[2])+y*(c[2]-a[2])
        z[ok] = np.maximum(z[ok],u[ok])
    assert np.isfinite(z).all()
    q[:,2] = z+np.where(v[:,2]>101., .124, -.072)
    return q


def apron(b, rings, spec):
    # Subdivide each edge at the actual roof crease on either side of the
    # flashing. It remains a single closed annulus with 15 mm lap on masonry.
    b.tag = "R3_Flue"
    corners = np.array([[-1,-1],[1,-1],[1,1],[-1,1]]) @ FRAME
    f = skinfaces(8,len(rings))[:48]
    tri = rings.reshape(-1,3)[f][:,:,:2]
    a = tri.reshape(-1,2)
    d = np.roll(tri,-1,axis=1).reshape(-1,2)-a
    def cross(x,y):
        return x[...,0]*y[...,1]-x[...,1]*y[...,0]
    sides = []
    for i,start in enumerate(corners):
        step=corners[(i+1)%4]-start
        knots=[0.]
        for r in (.294,.348):
            w=a-(FLUE+r*start)
            v=r*step
            den=cross(v,d)
            valid=abs(den)>1e-10
            t=cross(w[valid],d[valid])/den[valid]
            u=cross(w[valid],v)/den[valid]
            knots.extend(t[(t>1e-6)&(t<1-1e-6)&(u>=0)&(u<=1)])
        sides.extend(start+t*step for t in np.unique(np.round(knots,8)))
    p=np.array(sides)
    loops = [np.c_[FLUE+p*r,np.full(len(p),z)] for r,z in
             ((.294,100.),(.348,100.),(.348,102.),(.294,102.))]
    v=flashing(np.vstack(loops),spec)
    b.layers("Boot","lead",v.reshape(4,-1,3),True)


def ridge(b, a, end):
    # Stop the ridge under the apron to leave the entire flue clear.
    x = FRAME @ (a[:2]-FLUE)
    d = FRAME @ (end[:2]-a[:2])
    t0,t1 = 0.,1.
    for p,q in zip(x,d):
        if abs(q)<1.e-10:
            if abs(p)>.322:
                t0,t1 = 1.,0.
                break
            continue
        lo,hi=sorted(((-.322-p)/q,(.322-p)/q))
        t0,t1=max(t0,lo),min(t1,hi)
    spans=[(0.,1.)] if t1<=t0 else [(0.,t0),(t1,1.)]
    for lo,hi in spans:
        if hi-lo>1.e-7:
            b.rod("Ridges","lead",a+lo*(end-a),a+hi*(end-a),
                  .047-.007*lo,.047-.007*hi,6)


def slate(b, spec=HIP):
    rings = hip_rings(spec)
    apron(b,rings,spec)
    b.tag = "R3_Flanker"
    b.layers("Roof", "slate", rings)
    if b.grey:
        return
    for i in range(8):
        for low, high in zip(rings[:-1], rings[1:]):
            ridge(b,low[i],high[i])
    b.layers("Ridges","lead",[rings[-1]-[0,0,.020], rings[-1]+[0,0,.039]])


def edit(k, v, grey=False, *, lantern=True, hip=True, spec=HIP):
    if lantern and k.startswith("R3_S06_"):
        part = k[len("R3_S06_"):]
        if part in ("Shaft","Hoods"):
            keep = v[:,2] < 84.8
            assert (~keep).sum() == (384 if part=="Shaft" else 352)
            return v,keep,k
        if part in ("Table","Brackets","Deck","Parapet","Copes","Cornice","Roof","Ridges"):
            w = v.copy()
            w[:,2] += np.interp(v[:,2], LC_OLD, LC_NEW-LC_OLD, left=0., right=0.)
            return w,None,k
    if hip:
        if k in ("R3_Flanker_Roof","R3_Flanker_Ridges","R3_Flanker_Finial","R3_Flue_Boot"):
            return None,None,None
    return v,None,k


def build(grey=False, *, lantern=True, hip=True, spec=HIP):
    b = Store(grey)
    if lantern:
        loggia(b)
    if hip:
        slate(b,spec)
    return b if b.data else None
