"""A stepped masonry return on the northern flank stair of the round tower.

Separate, reversible addition to the R snapshot. The roof and its finial stay
in place, preserving the lawn and paired northern silhouettes. The inner bed
rides the existing faceted cylinder and its upper taper. Units are metres.
"""
from math import pi
import numpy as np
from mason3 import Store, xyz, portal

CX, CY = 17.96, 36.0

def _box(b,key,material,left,right,south,north,low,high,decor=False):
    b.block(key,material,[(left+right)/2,(south+north)/2],low,high,
            right-left,north-south,decor=decor)

def _apron(b,key,material,steps,decor=False):
    """Closed loft of horizontal U profiles around the old masonry."""
    if b.grey and decor:return
    w=np.linspace(0.,1.,17)
    n=len(w)
    rings=[]
    for z,west,east,y,r,ymin in steps:
        x=west+(east-west)*w
        back=CY+np.sqrt(np.maximum(.001,r*r-(x-CX)**2))
        back=np.maximum(back,ymin)
        assert (back+.03<y).all()
        rings.append(np.r_[np.c_[x,back,np.full(n,z)],np.c_[x,np.full(n,y),np.full(n,z)][::-1]])
    faces=[]
    for a in range(len(rings)-1):
        for i in range(2*n):
            s=a*2*n+i;t=a*2*n+(i+1)%(2*n)
            faces.extend([(s,t,t+2*n),(s,t+2*n,s+2*n)])
    for i in range(n-1):
        j=2*n-1-i
        for p in ((i,i+1,j-1),(i,j-1,j)):
            faces.append(tuple(reversed(p)))
            faces.append(tuple(v+(len(rings)-1)*2*n for v in p))
    b.add(key,material,np.vstack(rings),faces,decor)

def _base(b):
    # Concave back faces sit about 50 mm into the 24-sided masonry.
    _apron(b,'Wing','wall',[(63.24,14.855,21.226,40.88,3.55,36.88),
           (66.8,14.892,21.208,40.816,3.55,36.88),
           (96.39,14.892,21.208,40.816,3.55,36.88),
           (96.68,14.852,21.31,40.98,3.55,36.876),
           (99.52,14.852,21.31,40.98,3.55,36.876)])
    # A deeper square pier under the ashlar shoulder, with openings on its return.
    _box(b,'Pier','dark',15.216,19.974,40.794,43.742,63.175,66.255)
    # The deeper return is a three-storey hollow bay with lateral openings.
    _box(b,'Ward','wall',15.361,19.813,43.061,43.541,66.237,96.052)
    for level in range(3):
        base=66.242+level*9.936
        _box(b,'Flights','stone',15.395,19.784,40.806,43.107,base,base+.206)
        for x,a in ((15.383,pi),(19.793,0.)):
            portal(b,'SideLances',[x,41.945],a,-.476+.004*(level%2),.004*(level%2),
                   1.134-.002*(level%2),1.134-.002*(level%2),
                   base-.002,base+9.94,base+3.38,base+6.175,.875,.85,
                   glass='leaded',windows=1,shape=.43,ns=10,splay=.053)
    for x in (16.02,17.60,19.16):
        _box(b,'Vents','recess',x-.112,x+.112,43.512,43.598,79.46,80.565,True)
        _box(b,'Labels','trim',x-.186,x+.186,43.507,43.672,80.553,80.671,True)
    for i in range(4):
        low=66.247+i*7.439
        portal(b,'Lances',[20.616,40.974],pi/2,-.171+.004*(i%2),.092+.004*(i%2),
               .801-.002*(i%2),.801-.002*(i%2),
               low,low+7.442,low+1.217,low+4.076,.744,.667,
               glass='leaded',windows=1,shape=.34,ns=10,splay=.033)
    b.frieze('Shed','lead',[(40.86,95.97),(43.65,95.97),(43.65,96.13),
            (40.86,96.43)],[0,0],0,15.265,19.941)
    # Three shallow setbacks match the reference returns below the bridge.
    _apron(b,'Shoulder','wall',[(99.497,14.878,21.304,40.966,3.55,36.878),
            (99.959,14.922,21.161,40.327,3.55,36.89),
            (103.312,14.922,21.161,40.327,3.55,36.89),
            (103.612,15.12,20.578,40.227,3.55,37.288)])
    # A vertical reveal beside the lower service lancet.
    for x in (15.86,17.74,19.37):
        portal(b,'UpperLances',[x,40.401],pi/2,-.095,.034,.482,.482,
               99.978,103.319,100.7,102.112,.453,.465,
               glass='leaded',windows=1,shape=.37,ns=8,splay=.028)
    for i,(z,w,e,y) in enumerate(((73.52,15.27,19.917,43.66),(81.51,15.28,19.916,43.665),
                                    (89.62,15.27,19.91,43.665),(95.744,15.284,19.913,43.712),
                                    (96.422,14.727,21.408,41.115),(99.462,14.718,21.452,41.186),
                                    (103.262,14.865,21.291,40.562))):
        _box(b,'Drips','trim',w,e,y-.338,y,z,z+.161,True)
        _box(b,'Weathering','coping',w-.034,e+.034,y-.311,y+.046,z+.147,z+.218,True)
    for i,x in enumerate((15.64,19.485)):
        _box(b,'Quoins','wall',x-.137,x+.137,43.506,43.688,66.232,95.94,True)
    for i in range(12):
        b.block('Corbels','trim',[15.07+i*.541,41.021],99.073,99.487,.168,.208,0,True,(1.42,1.36))
    for i in range(7):
        x=15.37+.724*i
        b.rod('Seams','lead',[x,40.864,96.451],[x,43.637,96.158],.03,n=8)

def _upper(b):
    _apron(b,'Lantern','wall',[(103.592,15.219,20.572,40.22,3.55,37.386),
            (104.195,15.47,20.329,39.834,3.55,37.493),
            (105.33,15.70,20.032,39.843,3.55,37.911),
            (106.207,15.70,20.032,39.891,3.741,37.901),
            (107.993,15.70,20.032,38.931,2.53,37.472),
            (109.045,15.70,20.032,38.715,1.843,37.452)])
    _box(b,'Cap','trim',15.58,20.131,37.439,38.776,109.031,109.241)
    _box(b,'HoodLead','lead',15.552,20.162,37.405,38.805,109.236,109.320,True)
    for i in (15.92,17.985,19.713):
        _box(b,'HighLights','recess',i-.117,i+.117,38.708,38.941,108.051,108.836,True)
        _box(b,'Labels','trim',i-.188,i+.188,38.724,38.995,108.831,108.926,True)
    for i in (16.247,18.812):
        b.block('Stops','trim',[i,38.17],109.303,109.545,.401,.543,0,True,
                top=(.887,.92))
    for z,e,y in ((103.57,20.641,40.281),(104.24,20.434,39.961)):
        _box(b,'Rings','trim',15.29,e,y-.19,y,z,z+.147,True)
    for x in np.linspace(15.92,19.841,5):
        b.rod('Hips','lead',[x,39.923,106.216],[x,38.956,108.012],.039,n=7)

def build(grey=False,upper=True):
    b=Store(grey)
    b.tag='R4_BridgeHood'
    _base(b)
    if upper:_upper(b)
    return b
