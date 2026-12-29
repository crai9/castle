"""Seated main keep course, with a 3 mm reveal and two short return beds.

Apply edit once to raw Q and include build once per material pass. The replacement
belongs to the MK group by prefix. No additional edit is required on any other object.
"""
import numpy as np
from mason3 import Store
from lawn_south4 import SHELL
from lawn_south4 import edit as south

# (top of parapet, top of merlon, merlon width, pitch, centre of course)
SECTION=(96.64,97.375,.96,1.56,-11.56)

def edit(k,v,grey=False,*,section=SECTION):
    if k!=SHELL:
        return v,None,k
    drop=97.378-section[0]
    w,_,_=south(k,v,grey,drop=drop,teeth=drop)
    block=np.arange(len(v))//8
    keep=~((block>=38)&(block<=52)&(block%2==0))
    assert keep.sum()==620 and len(v)==684
    return w,keep,k

def build(grey=False,*,section=SECTION):
    base,tip,width,pitch,centre=section
    assert .70<tip-base<1.50
    assert .65<width<pitch-.45
    b=Store(grey)
    b.tag=SHELL
    for u in range(-5,6):
        x=centre+pitch*u
        assert -20.40<x-width/2 and x+width/2< -2.60
        b.block('SouthCourse','trim',(x,12.503),base-.012,tip,width,.80)
    # The original side merlon feet start at y12.645. The shafts carry them
    # through y13.077 and the side parapets resume at y13.5. Close that span.
    for x in (-20.,-3.):
        b.block('ReturnBed','wall',(x,13.285),base-.012,97.390,.794,.45)
    return b
