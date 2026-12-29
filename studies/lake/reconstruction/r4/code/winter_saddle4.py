"""Lawn-safe alternate retaining the original J lantern head and cap profiles.

Use list(PLACEMENT), remap, edit, build(grey) as a single set. No part from
winter_bearing4 should be included. Requires winter_shade4 and winter_ray4.
"""
from math import pi
import numpy as np
from winter_ray4 import site,EYE
from winter_shade4 import PLACEMENT,edit as base_edit,build as base_build

# Seat the small roof lantern on the back end of the great east dormer.
# Its vertical socket passes through the hip into that same roof chamber.
CUPOLA=site(34.75)
C=np.asarray(PLACEMENT[:2])
D=np.asarray(CUPOLA[:2])
SC=PLACEMENT[3]
SD=CUPOLA[3]
SOCKET=EYE[2]+(127.81-EYE[2])*SD
TOP=EYE[2]+(128.06-EYE[2])*SC


def edit(key,v,grey=False):
    w,mask,name=base_edit(key,v,grey)
    if 'R4_HighLantern' not in key:
        return w,mask,name
    # Rigid uniform scales about the winter eye, one per complete component.
    # All existing slates, leadwork and dormer slopes remain on their roofs.
    if 'R4_HighLanternCap' in key:
        moving=np.ones(len(v),bool)
    elif key=='R4_HighLantern':
        j=(v[:,2]-PLACEMENT[2])/SC+134.62
        moving=(j>127.80)&(abs(j-128.06)>.001)&(np.linalg.norm(v[:,:2]-C,axis=1)<1.32*SC)
        assert moving.sum()==(305 if grey else 440)
        w[(j>127.80)&~moving]=v[(j>127.80)&~moving]
    else:
        return v,mask,name
    w[moving]=EYE+(v[moving]-EYE)*(SD/SC)
    return w,mask,name


def build(grey=False):
    b=base_build(grey)
    b.tag='R4_LanternSaddle'
    z0=EYE[2]+(122.43-EYE[2])*SC
    phi=pi/8.
    # Hide the foot in the main hip, centred directly above the east
    # chamber. Its relieved collar seats the full octagonal plinth.
    b.axial('Socket','wall',D,[(z0,1.068),(SOCKET-.662,1.068),
        (SOCKET-.457,1.118),(SOCKET-.199,1.118),(SOCKET-.074,1.163),
        (SOCKET+.048,1.163)],8,phi)
    # Close the former square roof crest with a pitched lead saddle.
    b.block('Crest','lead',C,TOP-.102,TOP+.034,1.578,1.578)
    b.block('Crest','lead',C,TOP+.034,TOP+.171,1.578,1.578,top=(.09,.09))
    if not grey:
        for z,r in ((SOCKET-.455,1.157),(SOCKET-.096,1.193)):
            b.band('Binding','lead',D,z,z+.074,1.096,r,8,phi,True)
        for a in np.arange(8)*(pi/4.)+phi:
            u=np.array([np.cos(a),np.sin(a)])
            b.rod('Roll','lead',np.r_[D+u*1.076,z0+.327],
                  np.r_[D+u*1.076,SOCKET-.431],.031,n=6)
        for x in (-1.,1.):
            for y in (-1.,1.):
                b.rod('Roll','lead',np.r_[C+[.786*x,.786*y],TOP+.031],
                      np.r_[C+[.071*x,.071*y],TOP+.169],.026,n=6)
    return b
