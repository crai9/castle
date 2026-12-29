"""Recessed SE arris for the Winter control. Corresponding seat in both layouts.

Use list(PLACEMENT) in packet4.binder, append edit to ops *after* lantern4.remap,
then append build(grey) to pieces. This keeps the original buried foundation,
head, loop windows and all the surviving crown solids. Only the last ring of
the blind lower shaft is stopped short, for a corner splay facing the gardens.
"""
import numpy as np
from mason3 import Store
from winter_ray4 import PLACEMENT

X,Y,TOP,SCALE,ANGLE,FOOT=PLACEMENT
assert abs(ANGLE)<1.e-8
A,B=3.9*SCALE,4.1*SCALE
BASE=62.915
# Exact local bed plane from the Q→J inverse, for vertices of height 65.45.
NECK=FOOT+(90.-56.)*SCALE
SPRING=80.763
SEAT=NECK-.268
SPLAY=3.126
NORMAL=np.array([11.,-7.])/np.sqrt(170.)
N=16
GROWTH=(SPLAY-.092)/N
PITCH=(SEAT-SPRING)/N
CENTRE=np.array([X,Y])


def edit(key,v,grey=False):
    if key!='R4_HighLantern':
        return v,None,key
    assert abs(v[0,2]-FOOT)<.0001 and np.max(abs(v[12:16,2]-NECK))<.0001
    assert np.max(abs(v[8:12,:2]-rect()))<.0001 and v[8,2]<BASE
    w=v.copy()
    # Weld the old float32 section planes within a hundredth of a mm.
    # Neither the chamber nor the window loops inherit a scale change.
    w[8:12,:2]=w[12:16,:2]=rect()
    w[np.abs(w[:,2]-NECK)<.00002,2]=NECK
    w[12:16,2]=BASE
    return w,None,key


def rect(over=0.):
    return CENTRE+np.array([[-1,1],[-1,-1],[1,-1],[1,1]])*[A+over,B+over]


def outline(splay=SPLAY,over=0.):
    """Convex mitred polygon, with a uniform outside offset on all five faces."""
    nw,sw,se,ne=rect(over)
    d=splay+over*(NORMAL[0]-NORMAL[1]-1.)
    assert 0.<d<min(2*A*NORMAL[0],-2*B*NORMAL[1])
    return np.array([nw,sw,se-[d/NORMAL[0],0.],se-[0.,d/NORMAL[1]],ne])


def ring(z,splay=SPLAY,over=0.):
    return np.c_[outline(splay,over),np.full(5,z)]


def build(grey=False):
    b=Store(grey)
    b.tag='R4_LanternBearing'
    # The chamfer removes ~12% of the wall below the cantilever. Its outer
    # edge is parallel to the left side of the first garden bay's sightline.
    b.layers('Shaft','wall',[ring(BASE),ring(SPRING)])
    # Continuous ashlar overhang. Each stone comes forward by 190 mm over
    # one full-depth through course, with a weathered edge and soffit.
    levels=[ring(SPRING)]
    for j in range(N):
        lo=SPRING+j*PITCH
        di=SPLAY-j*GROWTH
        levels.extend([ring(lo+.074,di-.161),ring(lo+.128,di-GROWTH),
                       ring(lo+PITCH-.016,di-GROWTH),ring(lo+PITCH,di-GROWTH+.009)])
    b.layers('Corbel','wall',levels)
    b.block('Cap','trim',CENTRE,SEAT,NECK,2*A,2*B)
    if grey:
        return b
    # Narrow stopped strings follow the splay. They stay inside its reserve.
    for z in (64.725,71.575,79.060,80.499):
        levels=[ring(z,over=-.008),ring(z+.047,over=.067),ring(z+.141,over=.067),
                ring(z+.177,over=.031),ring(z+.223,over=-.008)]
        # Closed annular moulding. No second core behind it.
        b.layers('Course','trim',levels,ring=True,decor=True)
    for i in range(5):
        # Alternating quoins flush with each wall. The two returns at the
        # splay stay on the original walls to preserve the approach.
        p,q=outline()[[i,(i+1)%5]]
        d=(q-p)/np.linalg.norm(q-p)
        if i==2:
            continue
        angle=np.arctan2(d[1],d[0])
        out=d[::-1]*[1.,-1.]
        for k in range(27):
            z=65.113+k*.527
            if (z<71.798 and z+.503>71.575) or z+.503>79.060:
                continue
            for side,corner in ((1.,p),(-1.,q)):
                width=.462 if (k+i)%2 else .754
                mid=corner+side*d*(.023+width*.5)+out*.016
                b.block('Quoin','wall',mid,z,z+.503,width,.088,angle,decor=True)
    return b
