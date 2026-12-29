"""Optional numerical S05 and inspection-light trials. No Blender import or file operations.

Use edit as a transform for Q via edit4.transform. Rebuild the same two batches in
the private detail. Q has no corresponding cup or glass geometry in its layout.
The plate pair must use an identical lamp list on each side of each comparison.
For the chamber clear R3_S04_Lights slot Rear_WarmGlass by assigning that slot
the existing dark-glass material on this object only. Never edit the shared material.
"""
import numpy as np
S05=np.array([-32.027,162.285,0.])
def location(angle,r,z):
    a=np.deg2rad(angle)
    return S05+[r*np.cos(a),r*np.sin(a),z]
def stem(a):
    p=location(a,3.21,102.858)
    q=location(a,3.947,103.214)
    w=(q-p)/np.linalg.norm(q-p)
    u=np.cross(w,[0.,0.,1.]);u/=np.linalg.norm(u)
    t=np.arange(8)*np.pi/4.
    v=np.c_[np.cos(t),np.sin(t)]@np.array([u,np.cross(w,u)])
    return np.vstack([p+.085*v,q+.197*v])
def edit(k,v,grey=False):
    if grey or k not in ('R3_S05_LightCups','R3_S05_LightGlass'):
        return v,None,k
    size=16 if k.endswith('LightCups')else 14
    assert v.shape==(10*size,3)
    block=v.reshape(10,size,3)
    centres=np.array([location(39.61+30*i,*((3.644,103.028)if size==16 else(3.947,103.378)))for i in range(10)])
    assert abs(block[:,:size//2].mean(1)-centres).max()<.0001
    data=block.copy()
    if size==16:
        for j in range(1,9):data[j]=stem(48.61+30*j)
    else:
        a=np.deg2rad(9.0)
        data[:,:,:2]=S05[:2]+(block[:,:,:2]-S05[:2])@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
        data[:,:,2]-=.17
    ok=np.repeat([False]+[True]*8+[False],size)
    return data.reshape(-1,3),ok,k

def lamps(moon_lamps,*,flank=True,drum=False,chamber=False):
    """Use the original r4_moon list. Each option is independently selectable.

    Drum and chamber powers are suggested checks, not calibrated results.
    For the chamber option first change the local material slot in both shots.
    """
    src=np.array(moon_lamps,dtype=float)
    assert src.shape in ((56,5),(57,5)) and abs(src[0,3]-22.95)<.001
    assert np.max(abs(src[24:34,2]-103.549))<.001
    if chamber and len(src)==57:
        assert abs(src[44,2]-98.284)<.001
        src[44]=[-21.862,170.048,98.84,4.3,.105]
    if drum:
        src[:16,3]*=.49
        src[:16,4]*=.80
    if flank:
        for j in range(25,33):
            src[j,:3]=location(78.61+30*(j-25),4.031,103.379)
        src=np.delete(src,[24,33],axis=0)
    return src.tolist()
