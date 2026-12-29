"""Two layout-only masonry returns inside V's existing detailed portal jambs.

Append build() to layout pieces only. No raw edits or detail piece.
One Store group under the existing Skybridge prefix.
"""
from src.greybox import promoted_layout as pl
from mason3 import Store

def build(grey=True):
    assert grey, 'The detailed bridge already contains the two portal jambs.'
    b=Store(True)
    b.tag='STR_SkybridgeArch'
    # Bed 120 mm into the flags, return 25 mm into the original parapets
    # with a 5 mm recess. The top sheds water away from the walking surface.
    for sign in [-1.,1.]:
        layers=[]
        for base,outer in [(109.92,109.92),(110.905,110.825)]:
            layers.append([pl.upper_point(u,sign*v,z) for u,v,z in (
                (2.565,1.705,base),(5.025,1.705,base),
                (5.025,1.905,outer),(2.565,1.905,outer))])
        b.layers('PortalReturns','wall',layers)
    return b
