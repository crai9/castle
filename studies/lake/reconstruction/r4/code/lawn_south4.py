"""Only the Main Keep's south crenellations and the small inner deck.

Q shell is a frozen 684-vertex object in both detail and layout. Select courses by
their existing elevations and stone block positions. Protect the three other faces,
corner pinnacles, corbel bottoms, jambs, openings, walls below, trim and ornaments.
"""
import numpy as np
SHELL='STR_MachicolatedKeep'

def edit(k,v,grey=False,*,drop=.64,teeth=1.44,deck=None):
    if k!=SHELL:
        return v,None,k
    x,y,z=np.asarray(v,float).T
    assert len(v)==684
    # J deck and upper battlement rose together by 2.128 in Q.
    # The south face and the two side walls share no vertices at their tops.
    block=np.arange(len(v))//8
    south_top=(np.abs(z-97.078)<.00005)&(y<15.001)&(block<4)
    coping=(np.abs(z-97.378)<.00005)&(y<13.51)&((block==34)|((block>=38)&(block<=52)&(block%2==0)))
    points=(np.abs(z-98.978)<.00005)&(y<12.91)&((block==34)|((block>=38)&(block<=52)&(block%2==0)))
    floor=(np.abs(z-95.378)<.00005)|(np.abs(z-96.178)<.00005)
    assert [int(t.sum()) for t in [south_top,coping,points,floor]]==[12,36,32,8]
    if deck is None:deck=drop
    assert .74<=1.6+drop-teeth<=1.61 and 1.10<=1.2+deck-drop<1.66
    assert 0<=drop<=1.62 and 0<=deck<=1.62
    w=v.copy()
    w[south_top|coping,2]-=drop
    w[points,2]-=teeth
    w[floor,2]-=deck
    return w,None,k
