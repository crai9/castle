"""Shared Great Hall massing operations for the promoted layout and detailed study.

The original measured solids supply the south fabric. Both builds use the
same reflection, portal and roof stations. The lightweight layout omits the
carved profiles and recessed rose treatments that are added in the study.
"""

from math import cos, sin, pi, sqrt, radians

import bmesh


PIERS = (-56.0, -51.8, -47.0, -42.2, -37.4, -31.6, -27.3, -23.0)
BAY_BAND = 67.52
PORTAL_Y, PORTAL_RADIUS, SPRING, RISE = 20.0, 1.61, 66.31, 0.86


def _join_bay_lining(bm):
    """Join the old two-part blind arcade lining to its backing.

    Their coincident internal faces return opposite normals at the same
    distance in the west jamb ray test. The BVH can choose either face when
    other geometry is added. Restrict the join to this exact shared rectangle.
    """
    corners = {(-58.90, y, z) for y in (17.15, 22.40) for z in (64.42, 69.70)}
    pair = []
    for f in bm.faces:
        if len(f.verts) != 4 or abs(f.normal.x) < 0.99999:
            continue
        vertices = {tuple(round(c, 5) for c in v.co): v for v in f.verts}
        if vertices.keys() == corners:
            pair.append((f, vertices))
    if len(pair) != 2:
        return
    (front, a), (back, b) = pair
    if front.normal.dot(back.normal) > -0.99999:
        return
    if any(a[k] == b[k] or tuple(a[k].co) != tuple(b[k].co) for k in corners):
        return
    faces, verts = len(bm.faces), len(bm.verts)
    bmesh.ops.delete(bm, geom=[front, back], context="FACES_ONLY")
    bmesh.ops.weld_verts(bm, targetmap={a[k]: b[k] for k in corners})
    if (
        len(bm.faces) != faces - 2
        or len(bm.verts) != verts - 4
        or any(not edge.is_contiguous or not edge.is_manifold for edge in bm.edges)
    ):
        raise ValueError("The west bay lining did not form a closed shell")


def _island(vertex):
    """Get one complete solid and its bounds in the frozen world frame."""
    group, stack = {vertex}, [vertex]
    while stack:
        current = stack.pop()
        for edge in current.link_edges:
            other = edge.other_vert(current)
            if other not in group:
                group.add(other)
                stack.append(other)
    bounds = tuple(
        round(fn(axis), 4) for axis in zip(*(q.co for q in group)) for fn in (min, max)
    )
    return group, bounds


def _open_bay(bm):
    """Retain the five painted blind heads and free the ground-level passage.

    Match only closed islands by their full bounds. The lowest changed course
    on the existing opening heads is below the last row of the aerial plate.
    Keep the original wall, 3.6 m socket and 64 m floor entirely untouched.
    """
    plinth = (-59.38, -58.68, 16.85, 22.55, 64.0, 64.42)
    lining = (-58.96, -58.68, 17.15, 22.4, 64.42, 69.7)
    expected = {plinth, lining}
    for i in range(5):
        y = round(17.15 + 1.05 * i, 4)
        expected.add((-59.30, -58.96, y, round(y + 1.05, 4), 64.42, 69.7))
        if i:
            expected.add(
                (-59.4, -59.26, round(y - 0.08, 4), round(y + 0.08, 4), 64.0, 69.72)
            )

    seen = set()
    for v in bm.verts:
        x, y, z = v.co
        if v in seen or not (
            -59.41 <= x <= -58.67 and 16.84 <= y <= 22.56 and z < 64.43
        ):
            continue
        group, bounds = _island(v)
        seen.update(group)
        if bounds not in expected:
            continue
        expected.remove(bounds)
        for q in group:
            if bounds == plinth:
                # Reuse the continuous plinth as the support below the arches.
                q.co.z = BAY_BAND - (0.16 if q.co.z < 64.2 else 0)
            elif q.co.z < 64.43:
                q.co.z = BAY_BAND
    if expected:
        raise ValueError(
            f"The measured west arcade changed. Recheck its opening before fitting {expected}"
        )


def _refit_westwork(bm):
    """Remove only the nine temporary front sections, leaving their returns.

    The two rows of transoms read as fine bars on the painted west bay.
    Thin them symmetrically and stop the mullions at their pierced eyes.
    """
    seen, panels, transoms, mullions = set(), [], 0, 0
    for v in bm.verts:
        x, y, z = v.co
        if v in seen or not (-59.2 < x < -55.8 and 14.3 < y < 26.5):
            continue
        if not (
            73.5 < z < 73.7 or 76.1 < z < 76.3 or 78.94 < z < 78.99 or 83.5 < z < 83.55
        ):
            continue
        group, bounds = _island(v)
        seen.update(group)
        x0, x1, y0, y1, z0, z1 = bounds
        if (x0, x1, z0, z1) == (-56.4, -55.85, 83.52, 86.35) and len(group) == 46:
            panels.extend(group)
        if (z0, z1) in ((73.53, 73.67), (76.13, 76.27)) and (
            (x0, x1) == (-59.16, -58.98) or (y0, y1) == (16.99, 17.15)
        ):
            for q in group:
                q.co.z += 0.024 if q.co.z < (z0 + z1) / 2 else -0.024
            transoms += 1
        if z0 == 70.98 and (
            (x0, x1, z1) == (-59.16, -58.98, 78.98)
            or (y0, y1, z1) == (16.99, 17.15, 78.96)
        ):
            for q in group:
                if q.co.z > 78:
                    q.co.z -= 0.397
            mullions += 1
    if len(panels) != 9 * 46 or transoms != 8 or mullions != 4:
        raise ValueError("Recheck the westwork sections against the saved Hall")
    bmesh.ops.delete(bm, geom=panels, context="VERTS")


# The aerial study fitted each exposed edge independently. In a frontal view
# the belfries should instead sit over the end bays of the eleven-light arcade.
BELFRY_Y = 15.40
BAY_PITCH = (PORTAL_Y - 17.15) / 2.5


def _mirror_shell(bm):
    """Pair whole closed solids, keeping the portal and roof free of centre seams.

    Use the saved south fabric as the master. The north wall stays blind
    behind the reflected cloister surround, preserving the three sockets.
    """
    seen, remove, south = set(), [], set()
    for v in bm.verts:
        if v in seen:
            continue
        group, bounds = _island(v)
        seen.update(group)
        x0, x1, y0, y1, z0, z1 = bounds
        if (z0 >= 83.8 and -46 < x0 and x1 < -41) or z1 == NAVE_RIDGE:
            continue  # lantern and roof deck are centred separately
        if (x0, x1, y0, y1) == (-55.4, -25, 27.4, 29):
            for q in group:
                q.co.z = min(q.co.z, 76.47)
            continue
        if (y0, y1) == (11, 12.6) and z1 == 76.47:
            continue  # existing south door and its lintel
        # Re-space the five blind heads and intervening strips, with the
        # middle head centred exactly above the open entrance.
        if z0 == BAY_BAND and x0 <= -58.96 and 17.15 <= y0 and y1 <= 22.4:
            for q in group:
                q.co.y = 17.15 + (q.co.y - 17.15) * BAY_PITCH / 1.05
            continue
        if y0 >= PORTAL_Y:
            remove.extend(group)
            continue
        if y1 > PORTAL_Y:
            if y0 >= 19.33:  # centre lancet, transoms and mullion
                for q in group:
                    q.co.y += PORTAL_Y - 19.99
            else:
                # Continuous courses and hip roof. Each hip station has
                # its own reflected end, the two slopes share one deck.
                for q in group:
                    if q.co.y > PORTAL_Y:
                        start = 18.40 if z1 == 82.55 and q.co.z > 82 else y0
                        if y0 == 16.34:
                            start = BELFRY_Y
                        q.co.y = 2 * PORTAL_Y - start
                    elif y0 == 16.34:
                        q.co.y = BELFRY_Y
            continue
        if y1 == 19.33 and z0 == 70.98:
            for q in group:
                if q.co.y > 19:
                    q.co.y = 19.34
        if x0 >= -55.80 and x1 <= -53.20 and y0 >= 15.04 and z0 >= 79.4:
            for q in group:
                q.co.y += BELFRY_Y - 16.34
        south.update(group)
    bmesh.ops.delete(bm, geom=remove, context="VERTS")
    # Duplicate complete islands only. Welding coincident vertices between
    # adjacent voussoirs would destroy their individual closed boundaries.
    faces = [f for f in bm.faces if f.verts[0] in south]
    copies = bmesh.ops.duplicate(bm, geom=faces)["geom"]
    for q in copies:
        if isinstance(q, bmesh.types.BMVert):
            q.co.y = 2 * PORTAL_Y - q.co.y
    bmesh.ops.reverse_faces(
        bm, faces=[f for f in copies if isinstance(f, bmesh.types.BMFace)]
    )


NAVE_AXIS = PORTAL_Y
NAVE_RIDGE = 86.95
NAVE_RUN = NAVE_AXIS - 13.15
# On the centred ridge, the painted cap at x ≈ 2230 in above.png
# projects at X = -39.4 m. The original off-axis foot was 4 m west.
FLECHE_X = -39.4
FLECHE_PHASE = pi / 8


def _centre_nave(bm):
    """Refit the saved asymmetric deck and rotate the whole lantern as one unit."""
    ridge = []
    lantern = []
    for v in bm.verts:
        x, y, z = v.co
        if abs(y - 17.35) < 0.0001 and abs(z - NAVE_RIDGE) < 0.0001:
            ridge.append(v)
        if -46 < x < -41 and z > 83.79:
            lantern.append(v)
    if sorted(round(v.co.x, 3) for v in ridge) != [-54.1, -23.0] or not lantern:
        raise ValueError("Recheck the saved nave roof and lantern before centring")
    for v in ridge:
        v.co.y = NAVE_AXIS
    delta = FLECHE_PHASE - radians(34)
    for v in lantern:
        x, y = v.co.x - (-43.4), v.co.y - 17.38
        v.co.x = FLECHE_X + x * cos(delta) - y * sin(delta)
        v.co.y = NAVE_AXIS + x * sin(delta) + y * cos(delta)


# Plain load-bearing solids also used by the detailed facades.
HIP_JOIN_BOX = (-57.02, -56.48, 17.19, 22.81, 80.29, 81.19)
FLYER_PIER_BOX = (-42.2 - 0.514, -42.2 + 0.514, 9.84 - 0.522, 9.84 + 0.798, 64.0, 81.33)
GALLERY_RADIUS, GALLERY_SPRING, GALLERY_CROWN = 0.411, 85.09, 85.61
GALLERY_X = -56.40
GALLERY_BASE, GALLERY_TOP = 83.52, 86.35
GALLERY_BOUNDS = (14.35, 25.65)


def gallery_stations():
    first = PORTAL_Y - 5.0
    for i in range(11):
        u = first + i
        yield (
            u,
            GALLERY_BOUNDS[0] if i == 0 else u - 0.5,
            GALLERY_BOUNDS[1] if i == 10 else u + 0.5,
        )


def gallery_spandrel(u):
    rings = []
    for j in range(-9, 10):
        t = sin(j * pi / 18)
        h = sqrt(max(0, 1 - abs(t) * (0.4 + abs(t)) / 1.4))
        z = GALLERY_SPRING + h * (GALLERY_CROWN - GALLERY_SPRING)
        rings.append(
            [
                (GALLERY_X - d, u + t * GALLERY_RADIUS, height)
                for height, d in (
                    (z, -0.165),
                    (z, 0),
                    (GALLERY_TOP, 0),
                    (GALLERY_TOP, -0.165),
                )
            ]
        )
    return rings


def portal_jamb(side):
    return (
        (17.15, PORTAL_Y - PORTAL_RADIUS)
        if side == -1
        else (PORTAL_Y + PORTAL_RADIUS, 22.85)
    )


def portal_spandrel():
    rings = []
    for i in range(-16, 17):
        t = sin(i * pi / 32)
        top = SPRING + RISE * sqrt(max(0, 1 - abs(t) * (0.60 + abs(t)) / 1.60))
        rings.append(
            [
                (-59.30 - d, PORTAL_Y + PORTAL_RADIUS * t, z)
                for z, d in (
                    (top, -0.62),
                    (top, 0.0),
                    (BAY_BAND - 0.16, 0.0),
                    (BAY_BAND - 0.16, -0.62),
                )
            ]
        )
    return rings


def shoulder_rings():
    return [
        [(-57.0 - d, u, z) for z, d in ((78.54, -1.61), (78.54, 0), (h, 0), (h, -1.61))]
        for u, h in ((11.68, 78.81), (14.45, 80.52))
    ]


def flyer_bearing_rings(x):
    """The structural tie from the upper flyer into the paired nave wall."""
    return [
        [
            (x + dx, y, z + dz)
            for dx, dz in (
                (-0.317, -0.70),
                (0.317, -0.70),
                (0.317, -0.02),
                (0.246, 0.067),
                (-0.246, 0.067),
                (-0.317, -0.02),
            )
        ]
        for y, z in ((11.39, 81.61), (11.63, 81.68), (12.71, 81.30))
    ]


def flyer_foot_rings(x):
    section = (
        (78.20, -1.4),
        (78.43, -1.21),
        (79.02, -0.5),
        (79.28, 0.031),
        (79.53, 0.031),
        (79.53, -1.4),
    )
    return [[(u, 11.35 - d, z) for z, d in section] for u in (x - 0.25, x + 0.25)]


def reflected(rings):
    return [[(x, 2 * PORTAL_Y - y, z) for x, y, z in ring] for ring in rings]


def promote(builder):
    """Apply the reviewed symmetry, undecorated arch cores and structural bearings."""
    bm = builder.bm
    _join_bay_lining(bm)
    _open_bay(bm)
    _refit_westwork(bm)
    _mirror_shell(bm)
    _centre_nave(bm)
    stone = "MAT_Greybox_Stone_Warm"
    for side in (-1, 1):
        a, b = portal_jamb(side)
        builder.add_box(-59.30, -58.68, a, b, 64.0, BAY_BAND - 0.16, mat=stone)
    builder.loft_chain(portal_spandrel(), stone)
    builder.add_box(
        GALLERY_X + 0.165,
        GALLERY_X + 0.55,
        *GALLERY_BOUNDS,
        GALLERY_BASE,
        GALLERY_TOP,
        mat=stone,
    )
    for u, left, right in gallery_stations():
        for a, b in ((left, u - GALLERY_RADIUS), (u + GALLERY_RADIUS, right)):
            builder.add_box(
                GALLERY_X, GALLERY_X + 0.165, a, b, GALLERY_BASE, GALLERY_TOP, mat=stone
            )
        builder.loft_chain(gallery_spandrel(u), stone)
    shoulder = shoulder_rings()
    builder.loft_chain(shoulder, stone)
    builder.loft_chain(reflected(shoulder), stone)
    builder.add_box(*HIP_JOIN_BOX, mat=stone)
    x0, x1, y0, y1, z0, z1 = FLYER_PIER_BOX
    builder.add_box(x0, x1, y0, y1, z0, z1, mat=stone)
    builder.add_box(x0, x1, 2 * PORTAL_Y - y1, 2 * PORTAL_Y - y0, z0, z1, mat=stone)
    for x in PIERS[1:]:
        for rings in (flyer_bearing_rings(x), flyer_foot_rings(x)):
            builder.loft_chain(rings, stone)
            builder.loft_chain(reflected(rings), stone)
