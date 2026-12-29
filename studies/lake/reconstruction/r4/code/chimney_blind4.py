"""Optional detail-only removal of the fully buried lights in X's west return.

Pass the unmerged result of bear4.build(grey). No input mutation or scene I/O.
Keep the structural wall and every partly exposed assembly intact.
"""
import numpy as np
from mason3 import Store

def filter_store(source):
    if source.grey:return source
    out=Store(False)
    out.tag=source.tag
    counts={'Lights':1,'Hoods':2,'Tracery':3,'Sills':1,'Keys':1}
    for key,items in source.data.items():
        suffix=key.removeprefix('R4_Clerestory_')
        for item in items:
            v,f,mat,vol,area,decor=item
            # Inside X's r3.29 solid octagon, whose inradius exceeds 3.039 m
            # at every level from 69.304 to 87.542. A complete piece must fit.
            if (key.startswith('R4_Clerestory_') and suffix in counts and decor
                and v[:,2].min()>69.31 and v[:,2].max()<87.54
                and np.linalg.norm(v[:,:2]-[14.921661,93.355856],axis=1).max()<2.40):
                counts[suffix]-=1
            else:out.data[key].append(item)
    assert not any(counts.values()),counts
    return out
