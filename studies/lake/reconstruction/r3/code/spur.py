"""Regional mass trial. No remapping, reference crops, or local generators changed."""
from design import *
from rings import step
TERRAIN='TER_R1_WestRidge'
def finish(k):
    # Keep exact S01 plan gap to the last north curtain and exact tower separation.
    # P changes only roof proportion and its immediate seat. G joins the deep
    # positions to the opposite slope, R combines the two, U tests the forebank.
    deep=k in ('G','R','U','Y','X')
    form=k in ('P','R','U','Q','Y','X')
    p=selected() if deep else {i:np.array(V[i])[[0,1,5]]for i in ids}
    spec=proposal(k,0,p)
    for i in ids:
        x,y,r,F,E,Z=spec['towers'][i]
        if form:
            rise=14.25 if i=='S01' else (Z-E)
            F+=Z-E-rise;E=Z-rise
        spec['towers'][i]=[x,y,r,F,E,Z]
    if k in ['Y','X']:
        spec['towers'].update(load(M/'fit-mass.json')['cases']['0.4'])
        spec['tip_positions']={i:np.array(spec['towers'][i])[[0,1,5]]for i in ids}
    dy=spec['towers']['S01'][2]-V['S01'][2]
    return dict(spec,spur=deep,style='ridge',proportion=form,bank=7.1 if k=='X' else 4.9 if k in ('U','Q','Y','X') else 0,bench=1 if deep else 0,wallDelta=np.array(spec['towers']['S01'][:2])-V['S01'][:2]-[0,dy])
def turret(v,n,s):
    i=n.split('_')[1]
    x,y,r,F,E,Z=s['towers'][i];x0,y0,_,f0,e0,z0=V[i]
    a=v.astype(float)+[x-x0,y-y0,E-e0]
    if n.endswith('_Foot'):a[np.isclose(v[:,2],17),2]=17
    if n.endswith('_Roof'):
        # Preserve the two flared eave courses. Only the last cone changes pitch.
        a[np.isclose(v[:,2],z0),2]=Z
    if s.get('far_fixed') or s['version'] in ['Y','X','Z','ZT']:
        diff=a[:,:2]-[x,y];dd=np.linalg.norm(diff,axis=1)
        # Ring offsets, masonry thickness and top disk stay in metres.
        mask=dd>.2
        a[mask,:2]+=diff[mask]*(r-V[i][2])/dd[mask,None]
    return a
def wall(v,s):
    a=v.copy()
    a[v[:,1]>45,:2]+=s['wallDelta']
    return a
def terrace(x,y):
    # Vary the pitch and the direction of the flank through its shoulders.
    spine=-85+.34*(y-100)+1.65*np.sin((y-71)/12.)
    q=x-spine
    rubble=(.58*np.sin(x*.48+y*.32)+.32*np.sin(.95*x-.31*y)+.22*np.cos(1.35*y+.6*x))
    z=26.1+.096*(y-100)+1.18*q+1.5*np.cos(.125*y+.082*x)+rubble
    return z
def sockets(z,x,y,s):
    for i in ids:
        X,Y,r,F,E,Z=s['towers'][i]
        d=np.hypot(x-X,y-Y);w=smooth(r+5.3,r+.9,d)
        z=z-np.maximum(0,z-(F-1.65+.14*(x-X)))*w
    return z
