"""Optional recessed stone bearing for the west bridge landing.

The nominal walking planes and openings are unchanged. Add this component
once to detail and once to layout, independently of the layout-only returns.
"""
from src.greybox import promoted_layout as pl
from mason3 import Store

def build(grey):
    b=Store(grey)
    b.tag='STR_SkybridgeArch'
    # Span the drum throat. Key 125 mm into the existing disc and the pier,
    # and 25 mm upward into the crossing paving.
    xy=pl.upper_point(2.685,0.,0.)[:2]
    b.block('LandingBed','wall',xy,109.465,109.905,1.0,4.10,pl.UPPER_ANGLE)
    return b
