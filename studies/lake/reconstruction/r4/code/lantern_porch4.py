"""Second High Lantern option. Closed metre-scale solids only, no side effects.

Use placement=list(PLACEMENT) with the existing lantern4.remap callback, and
append build(grey) to the packet. Keep lantern4.trial('empty',grey) for the
lookout in either design. This file only adds the southeast supporting works.
"""
from math import pi, sin, cos
import numpy as np

from mason3 import Store, portal

# Half-turn faces the offset projection west. The whole original winter
# assembly lands on the table, retaining the remapper's head proportions.
PLACEMENT = (49.630,7.780,106.840,.720,pi,78.810)
X = 45.610
CLEAR = 1.930
L,R = X-CLEAR, X+CLEAR
WINDOW_PITCH = 9.50/3.
W,E = 2*(X-WINDOW_PITCH)-L,52.820
A,B = 9.460,10.930
C,D = 51.140,4.570
N = 46.535
SPRING,APEX,SPINE = 71.710,76.315,77.020
TABLE = 78.210
FOOT = 55.320


def box(b,key,mat,x0,x1,y0,y1,z0,z1,detail=False):
    b.block(key,mat,[(x0+x1)*.5,(y0+y1)*.5],z0,z1,x1-x0,y1-y0,decor=detail)


def rectangle(v,z):
    i,j,a,c=v
    return [[i,a,z],[j,a,z],[j,c,z],[i,c,z]]


def base_rects(offset=0.):
    """Independent porch pier, and an L-shaped buttress in two abutting runs."""
    a=offset
    return [(W-a,L+a,A-a,B+a),(R-a,E+a,A-a,B+a),(C-a,E+a,D-a,A-a)]


def groundwork(b):
    b.tag='R4_LanternPorch'
    for i in range(3):
        for label,m,z0,z1,d0,d1 in [
                ('Foot','dark',FOOT,63.508,.117,.117),
                ('Scarp','wall',63.508,64.481,.117,.077),
                ('Ashlar','trim',64.481,64.759,.077,.020),
                ('Ashlar','coping',64.759,64.831,.020,0.)]:
            b.layers(label,m,[rectangle(base_rects(d)[i],z) for d,z in ((d0,z0),(d1,z1))])
    # The outer two north lights of the South Range remain real daylight
    # openings. Do not back them up with a solid mass of masonry.
    for x0,x1 in [(W,L),(R,2*(X+WINDOW_PITCH)-R)]:
        w=(x1-x0)*.5
        box(b,'Abutment','wall',x0,x1,A,B,64.831,68.388)
        portal(b,'NorthReveal',[(x0+x1)/2.,0.],pi*.5,A,B,w,w,
               68.388,73.209,68.805,71.785,.823,2.018,shape=.275,
               ns=14,glass=None,deco=2,relief=.115)
        box(b,'Abutment','wall',x0,x1,A,B,73.209,SPINE)
    box(b,'Abutment','wall',2*(X+WINDOW_PITCH)-R,E,A,B,64.831,SPINE)


def porch(b):
    """Open entry over the full existing walk. The crest clears the gable rose."""
    def point(t,d=0.):
        r=(1.-.38)*cos(t)+.38*max(0.,1.-abs(sin(t)))**.69
        return X+(CLEAR+d)*sin(t), SPRING+(APEX-SPRING+d)*r

    def section(t):
        x,z=point(t)
        return [[x,A,z],[x,B,z],[x,B,SPINE],[x,A,SPINE]]
    ts=np.linspace(-pi*.5,pi*.5,41)
    b.layers('Vault','wall',[section(t) for t in ts])
    # The broad table over the west part also closes the ends of the
    # relieving arch. It returns into the raised landing at its east end.
    box(b,'String','trim',W-.068,E+.019,A-.080,B+.054,SPINE,77.176)
    box(b,'Cope','coping',W-.098,N,A-.109,B+.091,77.176,77.306)
    # North end of the transfer block, seated directly over the vault.
    box(b,'Return','wall',N,E,A,B,77.176,TABLE)
    if b.grey:
        return
    # Individual stones on both faces with radial mortar joints.
    for yy,sgn in [(A,-1),(B,1)]:
        def wedge(t):
            x,z=point(t)
            xe,ze=point(t,.289)
            return [[x,yy-sgn*.045,z],[x,yy+sgn*.092,z],
                    [xe,yy+sgn*.127,ze],[xe,yy-sgn*.045,ze]]
        for i,(t0,t1) in enumerate(zip(ts[:-1],ts[1:])):
            b.layers('Voussoirs','trim' if i%5 else 'coping',
                     [wedge(t0+.00096),wedge(t1-.00096)],decor=True)
        box(b,'Key','coping',X-.127,X+.127,yy-.151,yy+.151,APEX-.041,APEX+.475,True)
        for x,side in [(L,-1),(R,1)]:
            q=np.array([x+side*.161,yy+sgn*.045])
            b.rod('Respond','trim',np.r_[q,65.086],np.r_[q,SPRING-.078],.100,n=10)
            b.block('Capital','trim',q,SPRING-.136,SPRING+.034,.364,.313,0,True,top=(1.18,1.18))
            b.block('Capital','coping',q,SPRING+.034,SPRING+.122,.435,.374,0,True)
            b.block('Base','trim',q,64.830,65.116,.367,.351,0,True,top=(.78,.78))
        # The end piers have stopped strings. No band crosses the opening.
        for x0,x1 in [(W-.068,L+.042),(R-.042,E+.015)]:
            if sgn==-1 and x1>E-.1:
                x1=C
            for z,dz in [(66.31,.136),(68.24,.085),(73.024,.151)]:
                box(b,'Course','trim',x0,x1,yy-.061,yy+.061,z,z+dz,True)
    # The terminal coping sheds water away from the south gable.
    for side in (-1.,1.):
        y=(A+B)/2
        b.frieze('Weathers','coping',[(y,77.301),(y,77.428),
                  (y+side*.867,77.374),(y+side*.867,77.301)],(0,0),0,W-.080,N,True)


def flank(b):
    # Light well through the east buttress, opposite the northmost
    # upper window of the South Range. Existing glazing remains untouched.
    b.tag='R4_LanternSeat'
    y=6.5736
    end=2*y-D
    box(b,'Core','wall',C,E,D,A,64.831,68.082)
    portal(b,'EastReveal',(0.,y),0.,C,E,y-D,y-D,68.082,73.216,
           68.562,71.410,1.174,1.918,shape=.283,ns=14,
           glass=None,deco=2,relief=.139)
    box(b,'Core','wall',C,E,end,A,68.082,73.216)
    box(b,'Crown','wall',C,E,D,A,73.216,TABLE)
    if b.grey:
        return
    for y in [D+.104,y-1.366,y+1.366,A-.104]:
        q=np.array([E+.042,y])
        b.block('Buttress','wall',q,64.828,72.920,.197,.189,0,True)
        b.block('Buttress','trim',q,72.920,73.102,.253,.236,0,True,top=(1.19,1.16))
        b.block('Buttress','coping',q,73.102,73.230,.315,.289,0,True)
    for z,h in [(65.44,.113),(72.909,.113),(73.127,.097),(77.009,.161)]:
        box(b,'Belt','trim',E-.061,E+.110,D-.054,B+.019,z,z+h,True)
        box(b,'Belt','trim',C-.041,E-.061,D-.054,D+.064,z,z+h,True)
    # Corbel heads and a short line of blind arcading just under the table.
    pitch=(B-D)/9
    for i in range(9):
        y=D+(i+.5)*pitch
        portal(b,'Lombard',(0.,y),0.,E-.018,E+.095,pitch/2,pitch/2,
               75.352,76.972,75.453,76.291,.335,.532,shape=.095,ns=8,glass=None,deco=1)
        b.block('Modillion','coping',[E+.08,y],76.937,77.218,.192,.238,0,True,top=(1.14,1.44))


def soffit(x,y):
    # Compound rake transfers the southwest projection both to the east
    # buttress and back to the porch. Keep air above the existing slate.
    return 73.140+.862*(C-x)+.136*(A-y)


def transfer(b):
    # A solid haunch with a continuous upper bed, spanning to both returns.
    def course(y):
        return [[N,y,soffit(N,y)],[C,y,soffit(C,y)],[C,y,TABLE],[N,y,TABLE]]
    b.layers('Haunch','wall',[course(D),course(A)])
    # Dressed blocks follow the rake above the old roof, with projecting ribs
    # keyed into the buttress and stopping below the west-facing bed arris.
    if not b.grey:
        def rib(y):
            a,c=N+.014,C+.018
            return [[a,y,soffit(a,y)-.173],[c,y,soffit(c,y)-.173],
                    [c,y,soffit(c,y)+.029],[a,y,soffit(a,y)+.029]]
        for y in [D+.065,D+1.597,D+3.221,A-.105]:
            b.layers('Rib','trim',[rib(y-.105),rib(y+.105)],decor=True)
        for i in range(8):
            a=N+(C-N)*i/8.
            c=a+(C-N)/8.-.016
            def strip(y):
                return [[a,y,soffit(a,y)-.038],[c,y,soffit(c,y)-.038],
                        [c,y,soffit(c,y)+.048],[a,y,soffit(a,y)+.048]]
            b.layers('Stones','wall' if i%2 else 'trim',[strip(D-.018),strip(A)],decor=True)
    # Fully covered 6.12 x 6.408 m bed with a 26 mm socket into the lamp.
    x,y,top,scale,rot,z=PLACEMENT
    dx,dy=4.25*scale,4.45*scale
    def ring(over,h):
        return rectangle((x-dx-over,x+dx+over,y-dy-over,y+dy+over),h)
    b.layers('Table','trim',[ring(.016,TABLE),ring(.057,78.432),ring(.057,78.537)])
    b.layers('Table','coping',[ring(.057,78.537),ring(.103,78.701),ring(.103,78.836)])
    if not b.grey:
        b.layers('Lip','trim',[ring(.059,78.488),ring(.098,78.516),ring(.098,78.556)],decor=True)


def build(grey=False):
    b=Store(grey)
    groundwork(b)
    porch(b)
    flank(b)
    transfer(b)
    return b
