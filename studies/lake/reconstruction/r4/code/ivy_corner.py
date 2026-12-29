"""Optional, reversible correction of the oriel vine where it turns onto the gallery."""
import numpy as np


def corner(result, sweep, crown, pad=.031, pace=.105):
    """Return adjusted mapper output for climber10.roundface only."""
    p, normal, tangent = (np.array(a, copy=True) for a in result)
    e = sweep.pos(0., -1.)-sweep.pos(0.)
    u = np.array([-e[1], e[0]])
    z = p[:, 2]
    # The adjoining radial sill reaches radius 5.145 on either side of the
    # joint. Dress the short part of the vine that crosses its exposed lip.
    bulge = np.interp(z,[94.005,94.19,94.695,94.875],[0.,.352,.352,0.])
    facing = normal[:, :2]@u
    bulge *= np.clip((facing-.49)/.12,0.,1.)*np.clip((.954-facing)/.112,0.,1.)
    p[:, :2] += bulge[:, None]*normal[:, :2]
    d = p[:, :2]-sweep.pos(0.)
    s = d@u
    r = d@e
    relief = crown.ivy_depth(z, np.interp(z, [90., 94.055, 94.21, 94.685, 94.89, 95.25], [2.745, 2.775, 2.922, 2.922, 2.775, 2.678]))
    # A short radius at the re-entrant corner leads the stem onto the wall.
    # Keep the rest of the oriel and the lower stems where they were.
    k = (r > .50) & (s > -1.25) & (z > 89.8) & (z < 99.7)
    gap = relief+pad-r
    blend = np.clip((z-89.8)/2.15, 0., 1.)*np.clip((99.7-z)/1.11, 0., 1.)
    blend *= np.clip((r-.50)/.526, 0., 1.)*np.clip((s+1.25)/.38, 0., 1.)
    blend *= blend*(3.-2.*blend)
    arc = np.sqrt(gap*gap+.089**2)
    dr = np.where(k, blend*.5*(gap+arc), 0.)
    t = np.where(k, blend*.5*(1.+gap/arc), 0.)
    p[:, :2] += dr[:, None]*(e+pace*u)
    n = normal[:, :2]*(1.-t[:, None])+t[:, None]*e
    n /= np.linalg.norm(n, axis=1)[:, None]
    normal[k, :2] = n[k]
    tangent[k, :2] = n[k, ::-1]*[-1., 1.]
    return p, normal, tangent
