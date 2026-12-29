"""S metres and local coordinates for the two banks. See stadium3.Plan."""
import numpy as np
from mason3 import Store

C=np.array([-71.43992008383394,247.57995800968249])
angle=np.deg2rad(1.7084688221125963)
s,c=np.sin(angle),np.cos(angle)
basis=np.array([[s,-c],[c,s]])
F=21.542691918578598
AISLES=(1,5,10,14)
def local(p):
    return (np.asarray(p)[...,:2]-C)@basis.T
def world(x,y):
    return C+np.stack(np.broadcast_arrays(x,y),axis=-1)@basis
def pos(t,r,z,side=1):
    t,r,z=np.broadcast_arrays(t,r,z)
    d=r*(1.5 if side<0 else 1.)
    return np.concatenate([world((55.5+d)*np.sin(t),side*(25.5+d)*np.cos(t)),(F+z)[...,None]],axis=-1)

def water_coordinates(v):
    """Invert the oval for vertices in the regular water-side stands, where the flare is 1.5."""
    x,y=local(v).T
    d=np.full_like(x,18.)
    for _ in range(7):
        a=55.5+d;b=25.5+d
        d+=((x/a)**2+(y/b)**2-1)/(2*((x/a)**2/a+(y/b)**2/b))
    return np.arctan2(x/(55.5+d),-y/(25.5+d)),d/1.5

# Constrained fit. Two straight, equally pitched, parallel rows on the sand pads.
# Height is a witness. Neither the head fittings nor their shape are resolved.
def goal_xy():
    j=np.tile([1.,0.,-1.],2)
    return world(np.repeat([-46.01,44.65],3)+.564*j,np.repeat([.27,-.37],3)+5.735*j)

GOAL_HEIGHT=5.70
def goals(b,height=GOAL_HEIGHT):
    for p in goal_xy():
        b.cyl('Goal','oak',p,F-.67,F+.008+height,.087,.068,N=12)

# Northern shelter. Mirror the southern station. Move the roof as a rigid body,
# shorten the four posts and keep each foot on the original water-side Deck.
NORTH=-.4929342420239174
SOUTH=.4286414086728611
CAP_T=-SOUTH
CAP_R=12.
CAP_DROP=1.
CAP_PARTS={'TurretPosts','Lintel','Eaves','Hips','Crown','HipTrim'}
def cap_move(v,t=CAP_T,r=CAP_R,lower=CAP_DROP):
    def tangent(a,d):
        # Water side has a 1.5 longitudinal/radial scale at these stations.
        return np.arctan2((25.5+1.5*d)*np.sin(a),(55.5+1.5*d)*np.cos(a))
    a=tangent(t,r)-tangent(NORTH,12.)
    ca,sa=np.cos(a),np.sin(a)
    mat=np.array([[ca,sa],[-sa,ca]])
    w=v.copy()
    m=local(v)[:,0]<0.
    w[m,:2]=(v[m,:2]-pos(NORTH,12,0,-1)[:2])@mat+pos(t,r,0,-1)[:2]
    w[m&(v[:,2]>F+.01),2]-=lower
    return w


# Lower masonry heads only. Leave both deck courses, gallery, shaft and foot intact.
DROP=4.25
def arch_edit(part,v,drop=DROP):
    if not drop or part not in {'WaterArch','OuterRib','Vault','Impost'}:
        return v
    crown=F-4.37-drop
    rise=2.35
    spring=crown-rise
    w=v.copy()
    if part=='Impost':
        # Only the intermediate trim moves with the spring. Base and top stay in S.
        m=(v[:,2]>15.)&(v[:,2]<16.)
        # Extend across the shaft to both springers. Keep the nosing behind the reed.
        t,r=water_coordinates(v[m])
        u=np.round(t/.08)*.08
        w[m]=pos(u+.0135*np.sign(t-u),np.where(r>15.2,15.21,14.97),v[m,2]-F+spring-(F-6.06),-1)
        return w
    # Derive the voussoir stations from the actual plan, independent of vertex order.
    t,_=water_coordinates(v)
    mid=(np.floor(t/.08)+.5)*.08
    u=np.abs(t-mid)/.028
    assert np.max(abs(6*u-np.round(6*u)))<.0008
    u=np.round(6*u)/6
    # Two circular arcs in the vertical section. Half-span comes from each outer chord.
    hw=.5*np.linalg.norm(pos(mid+.028,15,0,-1)-pos(mid-.028,15,0,-1),axis=-1)
    shift=(rise**2-hw**2)/(2*hw)
    z=spring+np.sqrt(np.maximum(0,(hw+shift)**2-(hw*u+shift)**2))
    head=v[:,2]<17.27
    if part=='OuterRib':
        w[:,2]=z+np.where(head,-.02,.31)
    else:
        w[head,2]=z[head]+(.075 if part=='Vault' else 0.)
    return w

def clearance(part,v):
    # Recess the inherited water-side rake beams that came through the step edges.
    # Keep the aisle width, treads, deck and every footing where they are.
    t,_=water_coordinates(v)
    boundary=np.array([-.56,-.48,-.24,-.16,.16,.24,.48,.56])
    m=(np.min(abs(t[:,None]-boundary),axis=1)<.005)&(local(v)[:,1]<0.)
    w=v.copy()
    if part=='Stringer':w[m,2]-=.245
    if part=='Posts':
        w[m&(v[:,2]>F+.10),2]-=.06
        w[m&(v[:,2]>F+.10)&(v[:,2]<F+1.),2]=F+.30
    return w

def edit(k,v,grey=False,*,cap=True,drop=DROP,raised=True,recess=True,cap_r=CAP_R,lower=CAP_DROP):
    """edit4 operation. Always pair the same raised flag with build()."""
    if recess and k in ('R3_Field_Stringer','R3_Field_Posts'):
        v=clearance(k[9:],v)
    if raised and k.startswith("R3_Field_") and k[9:] in HILL_PARTS:
        return v,local(v)[:,1]<0.,k
    if k.startswith('R3_Field_') and k[9:] in CAP_PARTS and cap:
        return cap_move(v,r=cap_r,lower=lower),None,k
    return (arch_edit(k[9:],v,drop) if k.startswith("R3_Field_") else v),None,k

def build(grey=False,*,height=GOAL_HEIGHT,raised=True):
    """New parts only. Use once alongside edit(), never on an already patched assembly."""
    b=Store(grey).select('Field')
    if height:goals(b,height)
    if raised:hill(b)
    return b

# Above-deck parts shared by the two banks in S. Keep the complete water half.
HILL_PARTS=set('BackRail Braces Cross Fence Frame Handrail Plank Posts RailCap RakeEdge Row Seat Stringer Treads Upright'.split())
L=4.32               # 24 risers from HillDeck to the field-facing promenade
SPLIT=L+2.16         # 6 lower rows followed by a level cross-aisle
LAST=SPLIT+1.44      # 4 upper rows
DOGS=(2,13)
def hill(b):
    # z is height above the existing HillDeck. All new feet key into that slab.
    def slab(k,a,c,r,R,z,h,mat='wood',decor=False):
        assert a<c and r<R and z<h
        v=pos([a,c,c,a],[r,r,R,R],np.array([[z],[h]]))
        b.layers('Hill'+k,mat,v,decor=decor)
    def beam(k,p,q,w=.18,mat='oak',decor=False):
        a=pos(*p);c=pos(*q)
        d=c-a;d/=np.linalg.norm(d)
        u=np.cross(d,[0,0,1] if abs(d[2])<.96 else [1,0,0])
        u*=.5*w/np.linalg.norm(u);v=np.cross(d,u)
        b.layers('Hill'+k,mat,[x+np.array([-u-v,u-v,u+v,v-u]) for x in (a,c)],decor=decor)
    def pier(t,r,h,z=-.065):
        slab('Pier',t-.002,t+.002,r-.115,r+.115,z,h,'oak')
    def rail(a,c,r,z,box=False):
        # Guard envelope plus separate cap. A low solid toe avoids a floating rail.
        slab('Toe',a,c,r-.062,r+.062,z-.04,z+.19)
        for t in [a+.0014,(a+c)*.5,c-.0014]:
            slab('Baluster',t-.001,t+.001,r-.07,r+.07,z+.1,z+1.06,'oak')
        for h in [.54,1.02]:
            slab('Rail',a,c,r-.066,r+.066,z+h-.045,z+h+.045,'oak')
        if box:
            m=(a+c)*.5
            for x,y in [(a,m),(m,c)]:
                beam('BoxBrace',(x+.001,r,.20+z),(y-.001,r,1.+z),.091)
                beam('BoxBrace',(y-.001,r,.20+z),(x+.001,r,1.+z),.091)
            slab('BoxCap',a,c,r-.13,r+.13,z+1.06,z+1.138,'oak',True)
    def dog(j,a,m,c):
        # One stair per interruption. Mirrored opening on the opposite half of the bank.
        sign=1 if j==DOGS[0] else -1
        for side in (-1,1):
            outward=sign*side
            for i in range(12):
                r=5.5+i*.34
                # The first three steps splay into the entrance, remaining entirely on HillDeck.
                f=.036+(.0018*max(0.,1-i/3) if side<0 else 0.)
                l,h=sorted([m+outward*.001,m+outward*f])
                H=(i+1)*.18 if side<0 else L-i*.18
                slab('Flight',l,h,r,r+.34,max(-.015,H-.23),H)
            z,h=(.18,2.16) if side<0 else (L,2.34)
            for f in [.002,.034]:
                t=m+outward*f
                beam('Carriage',(t,5.53,z-.24),(t,9.55,h-.24),.19)
            for f in [.0007,.036]:
                t=m+outward*f
                for i in [0,5,11]:
                    H=(i+1)*.18 if side<0 else L-i*.18
                    slab('Newel',t-.00082,t+.00082,5.59+i*.34,5.71+i*.34,H-.08,H+1.01,'oak')
                beam('Rail',(t,5.64,z+1.),(t,9.39,h+1.),.098)
        cuts=[a+.002,m-.036,m-.001,m+.001,m+.036,c-.002]
        for l,h in zip(cuts,cuts[1:]):slab('Turn',l,h,9.58,11.34,1.9,2.16)
        for t in [a+.004,c-.004]:
            for r in [9.72,11.21]:pier(t,r,1.98)
            slab('Cheek',t-.0009,t+.0009,9.58,11.33,2.1,3.21)
        rail(a+.002,c-.002,11.25,2.16)
        # Short return to the top tread. Preserve an actual void up to the fourth row.
        for t in [m,m+.038*sign]:
            beam('Rail',(t,5.58,L+1.),(t,8.42,SPLIT+.19),.10)
            for r,z in [(5.63,L),(8.4,L+1.44)]:
                slab('Newel',t-.0009,t+.0009,r-.06,r+.06,z-.16,z+1.09,'oak')
    for j in range(16):
        a=(j-8)*.08;m=a+.04;c=a+.08
        isle=j in AISLES
        box=6<=j<=9
        cuts=[a,m-.036,m-.001,m+.001,m+.036,c] if j in DOGS else [a,m,c]
        for l,h in zip(cuts,cuts[1:]):slab('Promenade',l,h,4.08,5.5,L-.23,L)
        for l,h in [(a,m),(m,c)]:
            slab('Aisle',l,h,10.06,11.58,SPLIT-.23,SPLIT)
            if box and abs((l+h)*.5)>.04:slab('Box',l,h,5.5,7.02,L-.23,L)
        rail(a,c,4.19,L,box)
        # The centre stair divides the box into two accessible platforms.
        left,right=(a,m) if j==7 else (m,c) if j==8 else (a,c)
        if not isle:rail(left+.001,right-.001,10.19,SPLIT)
        for r,z in [(4.31,L),(5.38,L),(10.21,SPLIT),(11.43,SPLIT),(14.46,LAST)]:
            slab('Ledger',a,c,r-.11,r+.11,z-.52,z-.207,'oak')
        for t in ([a] if j else [a+.0065])+([c-.0065] if j==15 else []):
            for r,z in [(4.31,L),(5.38,L),(10.21,SPLIT),(11.43,SPLIT),(14.46,LAST)]:
                pier(t,r,z-.47)
        for l,h in [(a,c),(c,a)]:
            beam('RearBrace',(l,14.47,.21),(h,14.47,LAST-.38),.19)
            if j in (3,4,6,9,11,12):
                beam('Brace',(l,4.31,.13),(h,4.31,L-.37),.19)
            else:
                beam('Knee',(l,4.31,L-1.35),(l+(h-l)*.23,4.31,L-.36),.16)
        # Keep the back guard on the original radial boundary.
        slab('Back',a,c,14.77,15,LAST-.39,LAST+1.04)
        slab('BackTie',a,c,14.51,14.81,LAST-.48,LAST-.24,'oak')
        slab('Coping',a,c,14.71,15.06,LAST+1.028,LAST+1.17,'oak',True)
        if j in DOGS:dog(j,a,m,c)
        mid=m-.0018 if j==DOGS[0] else m+.0018 if j==DOGS[1] else m
        for t in (a+.002,mid,c-.002):
            omit=4 if (j==DOGS[0] and t>m) or (j==DOGS[1] and t<m) else 2 if box and abs(t)>.04001 else 0
            start=5.5+omit*.76
            # Stringers meet the transverse ring beams. Shortened ones have their own headers.
            z0=L+omit*.36
            beam('Stringer',(t,start-.09,z0-.22),(t,10.2,SPLIT-.225),.225)
            beam('Stringer',(t,11.42,SPLIT-.23),(t,14.49,LAST-.32),.225)
        if box:
            slab('Header',left,right,6.89,7.12,L+.40,L+.62,'oak')
            slab('Ledger',left,right,6.90,7.07,L-.51,L-.20,'oak')
            for t in [left+.002,right-.002]:pier(t,6.99,L+.50)
        if j in DOGS:
            l,h=(m,c) if j==DOGS[0] else (a,m)
            slab('Header',l,h,8.4,8.61,L+1.14,L+1.34,'oak')
            # Vertical load at the two cheeks of the clear upper flight.
            for t in (l+.0006,h-.0006):
                slab('Jamb',t-.001,t+.001,8.43,8.57,-.06,L+1.22,'oak')
        for i in range(10):
            r=5.5+.76*i+(1.52 if i>=6 else 0.)
            z=L+(i+1)*.36
            if isle:
                for u,H in [(r,z-.18),(r+.38,z)]:
                    for l,h in [(a,m),(m,c)]:slab('Stair',l,h,u,u+.38,H-.225,H)
            else:
                for l,h in [(a,m),(m,c)]:
                    if i<6 and abs((l+h)*.5)<.04:
                        for u,H in [(r,z-.18),(r+.38,z)]:
                            slab('Stair',l,h,u,u+.38,H-.225,H)
                        continue
                    if box and i<2:continue
                    if i<4 and ((j==DOGS[0] and l==m) or (j==DOGS[1] and l==a)):continue
                    slab('Row',l,h,r,r+.76,z-.22,z)
                    slab('Seat',l,h,r+.388,r+.75,z-.012,z+.4)
                    slab('Board',l,h,r+.36,r+.76,z+.392,z+.455,'oak',True)
    for sign in [-1,1]:
        a,c=sorted([.0404*sign,.043*sign])
        slab('BoxSide',a,c,5.51,7.02,L-.05,L+1.035)
        a,c=sorted([.157*sign,.1596*sign])
        slab('BoxSide',a,c,5.51,7.02,L-.05,L+1.035)
        a,c=sorted([.636*sign,.6398*sign])
        for r,R,z,Z in [(4.08,5.5,L,L),(5.5,10.06,L,SPLIT),(10.06,11.58,SPLIT,SPLIT),(11.58,14.62,SPLIT,LAST)]:
            beam('EndRail',((a+c)/2,r,z+1.08),((a+c)/2,R,Z+1.08),.14)
            beam('EndRail',((a+c)/2,r,z+.65),((a+c)/2,R,Z+.65),.12)
            slab('Newel',a,c,r,r+.11,z-.08,z+1.10,'oak')
        slab('Newel',a,c,14.53,14.65,LAST-.06,LAST+1.12,'oak')
