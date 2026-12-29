"""Small dark slotted openings on S05 and courses below the surviving hood sills.

Independent of north_flashed. Pass identical options to edit and build.
"""
from math import cos, sin, pi, radians, tan
import numpy as np
from mason3 import Store, plane, portal, arch

DS = np.array([-32.027, 162.285])
R = 7.665/2-.39
COURSES = (77.345,84.775,91.305)
SLOTS = ((89.265,131.,.45,1.225), (97.588,128.30,.414,.538))


def slit(b,z,az,width,high,bottom,top):
    # Two-stage reveal, 215 mm deep sandstone jamb with an inset dark light.
    # Follow the face of the 16-gon so the narrow jamb stays inside its bay.
    a = 3*pi/4
    u,t = plane(a)
    co,si = cos(pi/16),sin(pi/16)
    r = R*co
    ri = (R-1.15)*co
    e = .215
    slope = 1.414
    shift = r*tan(radians(az)-a)
    sill, spring = z-high/2,z+high/2-.14
    assert abs(shift)+width/2+.041 < R*si
    def box(d):
        return d*tan(pi/16)
    def aperture(half,squeeze):
        return arch(half-squeeze,sill+squeeze,spring,.14-squeeze,.19,8)
    def pts(xz,d,offset):
        return np.c_[DS+u*d+t*(xz[:,0,None]+offset),xz[:,1]]
    def layer(d,offset,squeeze):
        w = box(d)
        assert abs(offset)+width/2-squeeze<w
        x = np.r_[-w,np.linspace(-w,w,9),w]
        y = np.r_[bottom,np.full(9,top),bottom]
        return [pts(np.c_[x,y],d,0.),pts(aperture(width/2,squeeze),d,offset)]
    rear = shift+slope*e
    front,middle,back = layer(r,shift,0.),layer(r-e,rear,.005),layer(ri,rear,.030)
    b.frame("Shaft","wall",front,middle)
    b.frame("Shaft","wall",middle,back)
    if b.grey:
        return
    def trim(d):
        inner=arch(width/2-.012,sill+.012,spring,.128,.19,8)
        outer=arch(width/2+.038,sill-.038,spring,.178,.19,8)
        return [pts(inner,d,shift+slope*(r-d)),pts(outer,d,shift+slope*(r-d))]
    b.frame("Hoods","trim",trim(r-.012),trim(r+.015),True)
    glass=aperture(width/2,.005)
    b.layers("Lights","recess",[pts(glass,r-e-.028,rear),pts(glass,r-e,rear)],False,True)


def shoulder(b):
    b.tag="R3_S05"
    co,si = cos(pi/16),sin(pi/16)
    ri = R-1.15
    phi = pi/2-pi/16
    rows=[(z,z+3.10,4,None)for z in (77.4,84.85,92.1,99.55)]
    rows += [(88.,90.7,2,SLOTS[0]),(96.7,98.55,2,SLOTS[1])]
    last=76.
    for low,high,bay,slot in sorted(rows):
        assert low>last
        b.band("Shaft","wall",DS,last,low,ri,R,16,phi)
        for j in range(16):
            a=pi/2+j*pi/8
            u,t=plane(a)
            if j!=bay:
                xy=[DS+u*d*co+t*q*d*si for d,q in ((ri,-1),(R,-1),(R,1),(ri,1))]
                b.layers("Shaft","wall",[np.c_[xy,np.full(4,h)]for h in (low,high)])
            elif slot:
                slit(b,*slot,low,high)
            else:
                # Keep all four existing west lights at their old dimensions.
                portal(b,"Shaft",DS,a,ri*co,R*co,R*si,ri*si,low,high,
                       low+.42,low+1.95,.78,.66,shape=.58,glass="recess",ns=6)
        last=high
    b.band("Shaft","wall",DS,last,102.847,ri,R,16,phi)
    for z in COURSES:
        b.band("Course","trim",DS,z,z+.154,R-.016,R+.100,16,phi,True)


def edit(k,v,grey=False,*,slots=True,bands=True):
    if slots and k in ("R3_S05_Shaft","R3_S05_Hoods","R3_S05_Lights","R3_S05_Course"):
        return None,None,None
    if bands and k=="R3_Flanker_Course":
        w=v.copy()
        for z,h in zip((78.,86.,94.),COURSES):
            w[np.abs(v[:,2]-z)<.22,2]+=h-z
        return w,None,k
    return v,None,k


def build(grey=False,*,slots=True,bands=True):
    b=Store(grey)
    if slots:
        shoulder(b)
    return b if b.data else None
