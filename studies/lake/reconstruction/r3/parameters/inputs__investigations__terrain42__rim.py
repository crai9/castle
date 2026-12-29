"""Optional lake sidewall repair. Emit only local files. Apply once, to world coordinates."""
import json
from pathlib import Path
import numpy as np

def seat_rim(vertices,faces,object_name,params=None):
    """Seat the eastern edge of the existing water solid in dry ground at both levels.
    Works on L2_Water with the original two banks and matching bottom rim.
    Revalidate after any terrain changes, especially where the channel crosses the field.
    """
    out=np.array(vertices,copy=True)
    if object_name!='L2_Water':
        return out,np.array(faces,copy=True)
    if params is None:
        params=json.loads((Path(__file__).resolve().parents[1]/'rim_parameters.json').read_text())
    x,y,z=out.T
    if not (np.isfinite(out).all() and np.allclose(z.max(),-.18,atol=.0001)):raise ValueError('Unexpected water level')
    for label,points in params['east_side_yx'].items():
        t,h=np.array(points).T
        # East, not west, vertices of this closed water strip. Both cap and base follow the path.
        mask=(y>t[0])&(y<t[-1])&(x>-190)
        u,c=np.unique(y[mask],return_counts=True)
        if not len(u) or np.any(c!=2) or not np.array_equal(t[1:-1],u):
            raise ValueError('Rim sampling changed. Resolve the path against the new terrain.')
        q=np.interp(y[mask],t,h)
        if np.max(abs(x[mask]-q))>53:raise ValueError('Excess lateral change')
        x[mask]=q
    return out,np.array(faces,copy=True)
