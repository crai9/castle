"""Ivy-facing stepped ranges immediately behind the transverse roof.

Dimensions are metres, in the Q world frame. The bearings reference the Q
Step_LinkCap at 77.2. The covered service lane and its end door stay clear.
No reads, scene operations, writes or registration changes on import.
"""
from math import atan2, radians, pi
import numpy as np
from mason3 import Store, xyz, plane, portal

# The rear transverse gable of the chimney range supplies this common datum.
O = np.array([39.91831691,82.45])
PHI = radians(-2.90)
U,V = plane(PHI)
GRADE = 64.
CAP = 76.996  # Structural crown. The detail ashlar beds recess through the 200 mm cap.
FRONT = .195
JOINT = -5.78
BEAM = 82.09
HIGH = 82.625
LOW = 79.135
X0,X1 = -3.465,10.904
MAIN = (-3.68,10.974,-16.16,-6.295,-11.185,87.077,90.353)
HIP = (-3.764,3.85,-5.222,-.496,-3.752,87.593,88.886,-.899,1.772)
FLUE = (.654,-11.05,92.607)
MERLONS = np.array([-3.891,-2.486,-1.162,.156,1.475,2.803,3.985])
BASES = ((-3.466,-4.562,1.385,1.46),(9.307,-13.721,1.952,3.53))
SEATS = ((-2.03,-14.38,1.62,1.68),(.06,-9.69,1.64,1.72),
         (3.032,-12.768,1.7,1.78),(3.02,-7.88,1.48,1.524),
         (5.634,-10.46,1.57,1.64))

def xy(i,j):
    return O+i*U+j*V

def point(i,j,z):
    return xyz(xy(i,j),z)

def rect(b,label,m,x0,x1,y0,y1,z0,z1,decor=False,top=(1,1)):
    b.block(label,m,xy((x0+x1)*.5,(y0+y1)*.5),z0,z1,x1-x0,y1-y0,PHI,decor,top)

def _foundations(b):
    # New ground contact stays on the two empty sides of the retained Step.
    # The east wall bridges back over the diagonal lane from the southern pier.
    for t,(i,j,w,d) in enumerate(BASES):
        h=BEAM if t else 78.584
        b.block('Feet','dark',xy(i,j),61.94,64.44,w+.18,d+.20,PHI)
        b.block('Buttresses','wall',xy(i,j),64.43,h-.66,w,d,PHI,top=(.916,.946))
        b.block('Springs','trim',xy(i,j),h-.675,h+.02,w*.95,d*.967,PHI,top=(1.25,1.147))
        for z in (64.51,68.65,73.29,h-.72):
            b.block('Offsets','coping',xy(i,j),z,z+.152,w+.085,d+.093,PHI,True)
    # Two openings pierce the foundation spine from the grade up, south of the cross.
    for i in (-2.036,2.036):
        portal(b,'Undercroft',xy(i,-.538 if i<0 else -.530),PHI+pi/2,-1.245,0.,2.0365,2.0365,
               62.224 if i<0 else 62.225,78.61 if i<0 else 78.612,63.387,72.148,2.14,2.692,glass=None,ns=14,shape=.44)
    for i in (-3.685,0.,3.685):
        b.block('Respond','trim',xy(i,-1.836),63.4,72.113,.74,.46,PHI,True)
        b.block('Impost','coping',xy(i,-1.836),72.103,72.30,.79,.52,PHI,True,top=(1.20,1.10))
    # Stone corbels carried on the interior of the existing cap, away from the
    # lead margins, merlons, wall lamps, lights and service threshold.
    for i,j,w,d in SEATS:
        b.block('StepBeds','wall',xy(i,j),CAP-.015,80.943,w,d,PHI)
        b.block('StepSprings','trim',xy(i,j),80.931,BEAM+.018,w+.066,d+.061,PHI,top=(1.48,1.46))
        b.block('StepBelts','coping',xy(i,j),80.864,81.035,w+.16,d+.163,PHI,True)
    # A short bearing on the Step supports the third corner of the low block.
    b.block('StepBedding','trim',xy(1.684,-5.212),CAP-.012,78.610,1.19,1.097,PHI,
            top=(1.176,1.18))
    # Under the east overhang the bracket follows the back slope of RightReturn.
    b.frieze('Transfer','wall',[(-12.42,78.63),(-10.895,78.63),(-6.18,82.036),
              (-6.18,82.121),(-12.42,82.121)],O,PHI,9.282,10.224)
    rect(b,'Transfer','wall',-2.83,9.843,-14.633,-13.591,81.352,BEAM+.036)
    rect(b,'Transfer','wall',-.649,9.756,-10.611,-9.844,81.448,BEAM+.028)
    rect(b,'HighFloor','stone',X0-.021,X1+.022,-15.883,JOINT+.016,BEAM,HIGH)
    rect(b,'LowFloor','stone',-4.343,4.429,JOINT-.026,-.387,78.576,LOW)
    rect(b,'LowEdge','wall',-4.33,4.41,-.433,FRONT,78.622,LOW-.006,top=(1.,1.035))

def _walls(b):
    # A single deep partition between the wings. Keep the measured face blind
    # where the hipped transverse branch weathers into the masonry.
    rect(b,'Partition','wall',-4.323,4.419,JOINT,JOINT+.643,LOW-.018,87.453)
    rect(b,'HighFront','wall',X0,X1,JOINT-.627,JOINT+.009,HIGH-.014,87.013)
    rect(b,'Front','wall',-4.337,4.417,-.478,FRONT,LOW-.018,87.487)
    # The low roof springs from a four-sided wall around an empty room.
    for i,q in [(-4.328,pi),(4.412,0.)]:
        # Two splayed lights per exposed side, recessed behind the corner piers.
        for n,j in enumerate((-3.979,-1.642)):
            portal(b,'LowerLights',xy(i,j),PHI+q,-.67+.006*n,.006*n,1.171,1.171,
                   LOW-.012+.003*n,87.475-.002*n,80.886,83.633,1.105,1.037,
                   ns=12,shape=.39,glass='leaded',windows=2,deco=1,splay=.057)
    for a,h in [(85.914,.077),(86.747,.168),(87.055,.149),(87.427,.103)]:
        # Stop bands clear of the transverse flashing at z85.33.
        rect(b,'FrontBands','trim',-4.424,4.509,FRONT-.053,FRONT+.068,a,a+h,True)
        for i in (-4.33,4.419):
            rect(b,'FrontBands','trim',i-.077,i+.077,JOINT+.031,FRONT+.006,a+.002,a+h-.002,True)
    # The weathered high gable wall and its return range.
    for i,q in [(X0,pi),(X1,0.)]:
        for n,j in enumerate(np.linspace(-14.295,-7.965,3)):
            portal(b,'HighLights',xy(i,j),PHI+q,-.608+.005*n,.005*n,1.066,1.066,
                   HIGH-.016+.002*n,87.024-.002*n,83.528,85.129,.818,.867,
                   ns=10,shape=.4,glass='leaded',windows=1,deco=1,splay=.046)
    # Close the small strip between the high windows and the front return.
    for i in (X0+.304,X1-.304):
        b.block('HighQuoins','wall',xy(i,-6.615),HIGH-.022,87.026,.658,.636,PHI)
    for i in range(5):
        k=(X1-X0)/5
        portal(b,'RearLights',xy(X0+(i+.5)*k,-15.862),PHI-pi/2,-.61+.005*(i%2),.005*(i%2),k/2+.001,k/2+.001,
               HIGH-.018+.002*i,87.065-.002*i,83.574,85.246,.824,1.081,
               ns=10,shape=.35,glass='leaded',windows=2,deco=1,splay=.047)
    # Solid gable ends, exposed pale skew and projecting cornice.
    a,c,d,e,r,z,h=MAIN
    for i,j in ((X0+.017,X0+.602),(X1-.596,X1-.017)):
        b.frieze('Gable','wall',[(d+.295,86.865),(e-.213,86.865),
                 (e-.213,z-.115+.213*(h-z)/(e-r)),(r,h-.111),
                 (d+.295,z-.113+.295*(h-z)/(r-d))],O,PHI,i,j)
    rect(b,'Eaves','wall',X0-.015,X1+.018,d+.025,d+.464,86.847,z+.013)
    rect(b,'Eaves','wall',X0-.023,X1+.031,e-.241,JOINT+.046,86.818,z+.002)
    for j in (JOINT,-15.862):
        rect(b,'EaveDrip','trim',X0-.069,X1+.062,j-.105,j+.115,86.842,87.007,True)
        rect(b,'EaveDrip','coping',X0-.078,X1+.074,j-.16,j+.176,87.003,87.096,True)
    # A raised lead-lined bed beneath the smaller hip, with open attic space above.
    rect(b,'Plate','stone',-4.363,4.44,JOINT+.02,FRONT-.04,87.342,87.502)
    # A light stone, barely crenellated parapet resolves as seven copes on the plate.
    for i in MERLONS:
        b.block('Merlons','wall',xy(i,-.172),87.474,87.842,.812,.732,PHI)
        b.block('Copes','coping',xy(i,-.168),87.824,87.916,.91,.813,PHI)
        b.block('Throats','trim',xy(i,-.168),87.797,87.844,.866,.785,PHI,True)
    for i in (-4.035,4.114):
        for j in (-1.347,-2.618,-3.89,-5.162):
            b.block('Merlons','wall',xy(i,j),87.469,87.841,.595,.791,PHI)
            b.block('Copes','coping',xy(i,j),87.822,87.953,.682,.875,PHI)
    if b.grey:return
    for i in np.linspace(-4.058,4.135,15):
        b.block('Brackets','trim',xy(i,FRONT+.047),86.42,86.773,.165,.196,PHI,True,top=(1.45,1.31))

def _fields():
    a,c,d,e,r,z,h=MAIN
    high=np.array([[a,d,z],[c,d,z],[c,e,z],[a,e,z],[a,r,h],[c,r,h]])
    a,c,d,e,r,z,h,left,right=HIP
    lower=np.array([[a,d,z],[c,d,z],[c,e,z],[a,e,z],[left,r,h],[right,r,h]])
    # The observed lean-to enters the older steep roofs. Finish with a
    # turned lead apron just above their first intersection.
    flank=np.array([[4.444,JOINT-.062,84.392],[10.998,JOINT-.062,84.392],
                    [10.998,-4.542,83.642],[4.444,-4.542,83.642]])
    return [('High',high,[(0,1,4,5),(3,2,4,5)]),
            ('Lower',lower,[(0,1,4,5),(3,2,4,5),(0,3,4,4),(1,2,5,5)]),
            ('Lean',flank,[(3,2,0,1)])]

def _deck(b,label,w,fields):
    # Shared indexed ridge and hip lines, closed at all outside corners.
    exterior={}
    faces=[]
    for a,c,d,e in fields:
        idx=list(dict.fromkeys((a,c,e,d)))
        v=w[idx]
        if np.sum(v[:,0]*np.roll(v[:,1],-1)-v[:,1]*np.roll(v[:,0],-1))<0:
            idx.reverse()
        for j in range(1,len(idx)-1):
            faces.append((idx[0],idx[j],idx[j+1]))
        for k,j in zip(idx,idx[1:]+idx[:1]):
            if (j,k) in exterior:del exterior[j,k]
            else:exterior[k,j]=True
    v=np.array([point(*p) for p in w])
    n=len(v)
    f=faces+[(c+n,j+n,i+n) for i,j,c in faces]
    for i,j in exterior:
        f.extend([(j,i,i+n),(i+n,j+n,j)])
    b.add(label+'Deck','slate',np.vstack([v,v-[0.,0.,.111]]),f)

def _slates(b,label,field,seed):
    a,c,d,e=field
    rng=np.random.default_rng(seed)
    axis=(c-a)/np.linalg.norm(c-a)
    run=d-a-axis*((d-a)@axis)
    length=np.linalg.norm(run)
    dx=np.linalg.norm(c-a)
    x0,x1=(d-a)@axis,(e-a)@axis
    shades=['slateTawny','slateDark','slate','slatePale','slateTawny','slateSmoked']
    if label=='Lower':shades=['slateDark','slate','slateSmoked','slateDark','slate','slateSmoked']
    rows=max(3,round(length/.19))
    pitch=dx/max(3,round(dx/.228))
    for j in range(rows):
        y=j/rows
        t=min(.9991,(j+1.11)/rows)
        x=-pitch*(.5 if j%2 else 0.)
        while x < dx-1.e-6:
            m,M=x+.002,x+pitch-.002
            x+=pitch
            # Fractional courses on the four sloping edges are cut to the lead roll.
            p,q=max(m,x0*y),min(M,dx+(x1-dx)*y)
            f,g=max(m,x0*t),min(M,dx+(x1-dx)*t)
            if q-p<.003:continue
            r=(p+q)*.5
            at=a+r*axis+y*run
            if label=='High' and abs(at[0]-FLUE[0])<.59 and abs(at[1]-FLUE[1])<.675:continue
            if g-f<.003:
                f=(p+q)*.5
                poly=[(p,y),(q,y),(f,t)]
            else:poly=[(p,y),(q,y),(g,t),(f,t)]
            height=rng.uniform(0.,.004)
            v=np.array([point(*(a+i*axis+k*run+[0.,0.,height+.029*(t-k)/(t-y)])) for i,k in poly])
            b.layers(label+'Slates',shades[rng.integers(6)],[v,v+[0.,0.,.018]],False,True)

def _weather(b):
    a,c,d,e,r,z,h=MAIN
    # A broad, inclined stone verge observed at each gable.
    for x in (a+.135,c-.135):
        for end in (d,e):
            join=r+.001 if end==d else r
            foot=end+(.003 if end==e else -.003)
            profile=[(foot,z-.121),(join,h-.106),(join,h+.428),(foot,z+.270)]
            b.frieze('Skews','trim',profile,O,PHI,x-.151-.002*(end==e),x+.151+.002*(end==e))
            if b.grey:continue
            for j in range(8):
                t=j/8 + (.00031 if j==0 else 0.)
                k=(j+1)/8-.0012
                def at(s,offset):
                    return (r+(end-r)*s,h+.428+(z+.270-h-.428)*s+offset)
                b.frieze('SkewCaps','coping',[at(t,-.016),at(k,-.016),at(k,.077),at(t,.077)],
                         O,PHI,x-.17,x+.17,True)
    # Shallow apron brackets, over the existing lower roof but clear of its tip.
    for i in (4.786,6.112,7.423,8.91,10.295):
        b.frieze('LeanBrackets','wall',[(JOINT-.020,82.86),(-4.627,83.524),(-4.627,83.605),
                 (JOINT-.020,84.280)],O,PHI,i-.064,i+.064)
    if b.grey:return
    for i0,i1,j,k in ((a+.214,FLUE[0]-.47,r,h),(FLUE[0]+.47,c-.214,r,h),
                        (HIP[7],HIP[8],HIP[4],HIP[6])):
        b.rod('RidgeRoll','lead',point(i0,j,k+.052),point(i1,j,k+.052),.068,n=12)
        length=i1-i0
        n=max(1,round(length/.69))
        for edge in (-1.,1.):
            fall=(h-z)/abs(r-(d if edge<0 else e)) if j==r else (HIP[6]-HIP[5])/abs(HIP[4]-(HIP[2] if edge<0 else HIP[3]))
            for q in range(n):
                i=i0+length*q/n
                profile=[(j+.008*edge,k+.038),(j+.182*edge,k+.038-.182*fall),
                         (j+.182*edge,k+.061-.182*fall),(j+.008*edge,k+.082)]
                b.frieze('RidgeSheets','lead',profile,O,PHI,i+.001,i+length/n-.001,True)
    _,w,_=_fields()[1]
    for k,j in ((0,4),(3,4),(1,5),(2,5)):
        b.rod('HipLead','lead',point(*w[k])+[0,0,.041],point(*w[j])+[0,0,.059],.074,n=10)
    for i in (4.46,6.043,7.647,9.243,10.968):
        b.rod('LeanLead','lead',point(i,JOINT-.05,84.464),point(i,-4.526,83.687),.047,n=8)
    rect(b,'LeanFlashing','lead',4.431,11.024,JOINT-.041,JOINT+.051,84.342,84.617,True)
    rect(b,'LeanFlashing','lead',4.441,10.989,-4.598,-4.52,83.506,83.69,True)
    for j in (e,d):
        b.rod('EaveLead','lead',point(a+.218,j,z+.039),point(c-.228,j,z+.039),.062,n=10)

def _flue(b):
    i,j,top=FLUE
    p=xy(i,j)
    b.block('Stack','wall',p,89.755,90.517,1.071,1.035,PHI)
    b.block('StackShoulder','trim',p,90.499,90.803,1.173,1.121,PHI,top=(.886,.884))
    b.block('Stack','wall',p,90.795,top-.298,.901,.885,PHI)
    # The square cap has a real, dark throat between the four raised lips.
    def loop(x,y,z):
        return [point(i+s*x,j+t*y,z) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
    b.layers('StackCap','trim',[loop(.476,.469,top-.317),loop(.583,.574,top-.092),
              loop(.583,.574,top),loop(.361,.338,top),loop(.361,.338,top-.317)],True)
    if b.grey:return
    b.block('StackLining','recess',p,top-.299,top-.284,.751,.697,PHI,True)
    b.layers('StackEdge','coping',[loop(.558,.549,top-.11),loop(.604,.592,top-.109),
              loop(.604,.592,top-.014),loop(.558,.549,top-.012)],True,True)
    b.block('BreastBand','trim',p,90.725,90.837,1.182,1.16,PHI,True)
    b.block('BreastBand','coping',p,90.783,90.846,1.198,1.185,PHI,True)
    for z in (91.201,91.684,92.181):
        b.block('StackBands','wall',p,z,z+.047,.933,.917,PHI,True)
    a,c,d,e,r,z,h=MAIN
    for sign,end in [(-1,d),(1,e)]:
        fall=(h-z)/abs(r-end)
        y=j+sign*.507
        k=h-abs(y-r)*fall
        b.frieze('StackApron','lead',[(y,k+.034),(y+sign*.211,k+.034-.211*fall),
            (y+sign*.211,k+.069-.211*fall),(y,k+.083)],O,PHI,i-.615,i+.615,True)
        rect(b,'StackApron','lead',i-.603,i+.603,y-.035,y+.035,k+.015,k+.191,True)

def build(grey=False,detail=True):
    b=Store(grey)
    b.tag='R4_Middle'
    _foundations(b)
    _walls(b)
    _weather(b)
    _flue(b)
    for i,(label,w,fields) in enumerate(_fields()):
        _deck(b,label,w,fields)
        if detail and not grey:
            for k,field in enumerate(fields):
                _slates(b,label,w[list(field)],193089+i*10+k)
    return b

if __name__=='__main__':
    for grey in (True,False):
        g=build(grey).model()
        print(grey,len(g['v']),len(g['f']),g['v'].min(0),g['v'].max(0))
