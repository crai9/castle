"""Host-only route probes. Read arrays via site4.geometry or pass a v/f/ids/names dict.

No bpy, generator calls, compiled extension builds, or output files. Coordinates in metres.
The route envelope uses a vertical swept prism above each grade segment, plus floor rays.
"""
from collections import Counter
from pathlib import Path
import json
import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[4]
Q = ROOT / "build/lake/recon3/Lantern19"
UP = np.array([0., 0., 1.])
EPS = 1e-7


def read(path):
    return json.loads(Path(path).read_text())


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(min=1e-12)


def dot(u, v):
    return (u * v).sum(-1)


def boxes(lo, hi):
    return sh.box(lo[:, 0]-EPS, lo[:, 1]-EPS, hi[:, 0]+EPS, hi[:, 1]+EPS)


def triangle_box(tri, radii):
    """Separating-axis test, in the local coordinate frame of each box."""
    edges = np.roll(tri, -1, axis=1) - tri
    keep = ((tri.max(1) >= -radii-EPS) & (tri.min(1) <= radii+EPS)).all(1)
    axes = [np.cross(edges[:, 0], edges[:, 1])]
    axes.extend(np.cross(edges[:, i], v) for i in range(3) for v in np.eye(3))
    for axis in axes:
        x = dot(tri, axis[:, None])
        extent = dot(abs(axis), radii)
        keep &= (x.max(1) >= -extent-EPS) & (x.min(1) <= extent+EPS)
    return keep


class Region:
    def __init__(self, g, lo, hi, accept=None):
        """Cull only triangles wholly outside the requested 3D envelope."""
        v, f = g["v"], g["f"]
        mask = np.ones(len(f), dtype=bool)
        if accept is not None:
            mask = np.array([accept(str(k)) for k in g["names"]])[g["ids"]]
        for j in (1, 0, 2):
            take = np.flatnonzero(mask)
            v0, v1, v2 = [v[f[take, k], j] for k in range(3)]
            mask[take] = ((v0>=lo[j]) | (v1>=lo[j]) | (v2>=lo[j])) & (
                          (v0<=hi[j]) | (v1<=hi[j]) | (v2<=hi[j]))
        self.tri = v[f[mask]].astype(float)
        self.lo = self.tri.min(1)
        self.hi = self.tri.max(1)
        self.tree = sh.STRtree(boxes(self.lo, self.hi))
        self.names = np.r_[g["names"][g["ids"][mask]], np.array(["<none>"])]

    def pairs(self, lo, hi):
        i, j = self.tree.query(boxes(lo, hi))
        keep = (self.hi[j, 2] >= lo[i, 2]-EPS) & (self.lo[j, 2] <= hi[i, 2]+EPS)
        return i[keep], j[keep]

    def rays(self, a, b, all_hits=False, walkable=False):
        """Two-sided finite ray segments. Return fractions and triangle ids, -1 on miss."""
        a, b = np.broadcast_arrays(np.atleast_2d(a).astype(float), np.atleast_2d(b).astype(float))
        i, j = self.pairs(np.minimum(a, b), np.maximum(a, b))
        t0, t1, t2 = self.tri[j].transpose(1, 0, 2)
        d, s, e1, e2 = b[i]-a[i], a[i]-t0, t1-t0, t2-t0
        p, q = np.cross(d, e2), np.cross(s, e1)
        den = dot(e1, p)
        inv = np.divide(1., den, out=np.zeros_like(den), where=abs(den) > 1e-12)
        u, v, t = inv * dot(s, p), inv * dot(d, q), inv * dot(e2, q)
        good = (inv != 0) & (u >= -EPS) & (v >= -EPS) & (u+v <= 1+EPS) & (t >= -EPS) & (t <= 1+EPS)
        if walkable:
            good &= unit(np.cross(e1, e2))[:, 2] > .30
        i, j, t = i[good], j[good], t[good]
        if all_hits:
            return i, j, t
        where = np.argsort(t, kind="stable")
        idx, ids = np.unique(i[where], return_index=True)
        hit = np.full(len(a), np.inf)
        tri = np.full(len(a), -1, dtype=int)
        hit[idx], tri[idx] = t[where[ids]], j[where[ids]]
        return hit, tri

    def vertical(self, p, z0, z1, **kwargs):
        t, j = self.rays(p+UP*z0, p+UP*z1, **kwargs)
        return z0+(z1-z0)*t, self.names[j]

    def box(self, lo, hi):
        lo, hi = np.atleast_2d(lo), np.atleast_2d(hi)
        i, j = self.pairs(lo, hi)
        tri = self.tri[j] - ((lo[i]+hi[i])*.5)[:, None]
        k = triangle_box(tri, (hi[i]-lo[i])*.5)
        return Counter(self.names[j[k]].tolist())

    def sweep(self, line, width, z0=.191, z1=2.20):
        """Oriented prism from z0 to z1 above each linearly interpolated foot level.

        Measured perpendicular to each chord. For small, tightly curved radii use
        50–100 mm chords or provide the full sequence of floor cross-sections.
        """
        a, b = line[:-1], line[1:]
        length = np.linalg.norm((b-a)[:, :2], axis=1)
        ok = length > 1.e-6
        a, b, length = a[ok], b[ok], length[ok]
        x = unit((b-a)*[1., 1., 0.])
        y = np.cross(UP, x)
        z = UP - x*((b-a)[:, 2]/length)[:, None]
        w = np.broadcast_to(width, len(ok))[ok]
        offset = abs(y) * w[:, None]
        i, j = self.pairs(np.minimum(a,b)-offset+UP*z0, np.maximum(a,b)+offset+UP*z1)
        centre = .5*(a+b+UP*(z1+z0))
        axes = np.stack([x,y,z], axis=-1)
        tri = (self.tri[j] - centre[i,None]) @ axes[i]
        k = triangle_box(tri, np.c_[length*.5, w, np.full(len(a),.5*(z1-z0))][i])
        return np.flatnonzero(ok)[i[k]], self.names[j[k]]

    def path(self, points, width, lanes=5, clearance=2.20, tol=.003, low=.191, step=.19):
        """Verify target elevations and overhead on every lane. Sweep the full width."""
        line = np.array(points, dtype=float)
        offset = unit(np.gradient(line[:, :2], axis=0))[:, ::-1] * [-1.,1.]
        P = np.repeat(line[:,None,:],lanes,axis=1)
        P[:,:,:2] += offset[:,None,:] * np.linspace(-width,width,lanes)[None,:,None]
        P = P.reshape(-1,3)
        floor, bearing = self.vertical(P, .191, -15.)
        head, roof = self.vertical(P, .191, 10.)
        blocked, obstruction = self.sweep(line, width, low, clearance-1e-5)
        wrong = np.flatnonzero((abs(floor)>tol) | (head<clearance))
        landing = np.flatnonzero(abs(np.diff(line[:,2])) > step+1e-5)
        return dict(samples=len(P), floor_error=float(abs(floor).max()), head=float(head.min()),
                    bearing=dict(Counter(bearing.tolist())), bad=int(len(wrong)), rise_error=landing.tolist(),
                    observations=[(P[i].round(5).tolist(),float(floor[i]),str(bearing[i]),float(head[i]),str(roof[i])) for i in wrong[:4]],
                    obstructed=dict(Counter(obstruction.tolist())),
                    first_hit=line[min(blocked)].tolist() if len(blocked) else None)


def interpolate(a,b,spacing=.08):
    return np.linspace(a,b,int(np.ceil(np.linalg.norm(np.subtract(a,b))/spacing))+1)


def service():
    # Do not reuse the uncorrected 0.321 m going in Lantern19/stairs19.json.
    return np.array([[9.8685,153.230-(i-.5)*.266,65.312-i*1.298/8] for i in range(8,0,-1)]
                    + [[9.8685,153.302,65.312]])


def rear():
    from src.greybox import promoted_layout as pl
    from src.rear.geometry import curtain
    from src.rear.high import point
    ends, sides, heights = pl.compute_castle_stair_flight()
    centers = (ends[1:]+ends[:-1])*.5 @ pl.REAR_FRAME + pl.REAR_ORIGIN_XY
    postern = np.array([[*pl.rear_xy(x,y),z-15.776] for x,y,z in curtain.FLIGHT])
    yard = np.array([[*point(x,12.20),64.] for x in np.linspace(-24.,11.,71)])
    arch = np.array([[*point(15.795,y),64.] for y in np.linspace(-9.3,4.,55)])
    return dict(winter=(np.c_[centers,heights],1.35), east_postern=(postern,1.35),
                courtyard=(yard,1.35), third_arch=(arch,1.35))


def inventory():
    routes = {k:(np.array(v["points"]),v["width"]) for k,v in read(Q/"arrival.json").items()}
    routes.update({k:(np.array(v["points"]),v["width"]) for k,v in read(Q/"stairs19.json").items()})
    routes.update(rear())
    routes["courtSteps"] = service(),.6
    return routes
