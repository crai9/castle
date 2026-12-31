"""Host-only structural regression checks on evaluated world triangles, in metres."""

import numpy as np

from src.greybox import promoted_layout as pl
from src.rear.approach.road import ROAD_CENTRELINE
from src.rear.geometry import curtain, steps, traverse
from src.rear.high import point
from src.incremental.store import STUDY, read

from .spatial import ARCHIVE, BEARING, CENTRE, EAST_DROP, PITCH_Z, WATER_Z

UP = np.array([0.0, 0.0, 1.0])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _pairs(lo, hi, low, high):
    """Bound memory by splitting each batch of query boxes along its longest axis."""

    def visit(rows, faces):
        a, b = lo[rows].min(0), hi[rows].max(0)
        for axis in (1, 0, 2):
            faces = faces[
                (high[faces, axis] >= a[axis]) & (low[faces, axis] <= b[axis])
            ]
        if not len(faces):
            return
        if len(rows) == 1 or len(faces) * len(rows) < 30000:
            overlap = (low[faces] <= hi[rows, None]) & (high[faces] >= lo[rows, None])
            i, j = np.nonzero(overlap.all(2))
            yield rows[i], faces[j]
        else:
            order = np.argsort(lo[rows, np.argmax(b - a)])
            for half in np.array_split(rows[order], 2):
                yield from visit(half, faces)

    yield from visit(np.arange(len(lo)), np.arange(len(low)))


def _dot(x, y):
    return np.sum(x * y, axis=-1)


class Surface:
    def __init__(self, triangles):
        self.tri = triangles
        self.low = triangles.min(1)
        self.high = triangles.max(1)

    def cast(self, start, end):
        """Two-sided finite segments, first intersection as a fraction or infinity."""
        result = np.full(len(start), np.inf)
        lo, hi = np.minimum(start, end), np.maximum(start, end)
        for i, j in _pairs(lo - 1e-7, hi + 1e-7, self.low, self.high):
            a, b, c = self.tri[j].astype(float).transpose(1, 0, 2)
            ray, origin = end[i] - start[i], start[i] - a
            p, q = np.cross(ray, c - a), np.cross(origin, b - a)
            det = _dot(b - a, p)
            det[abs(det) < 1e-12] = np.nan
            u, v, t = _dot(origin, p) / det, _dot(ray, q) / det, _dot(c - a, q) / det
            hit = (
                (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001) & (t >= 0) & (t <= 1)
            )
            np.minimum.at(result, i[hit], t[hit])
        return result

    def floor(self, label, pts, tolerance, head):
        # The first face below head height must be at the expected walking surface.
        error = head - (head + 0.25) * self.cast(pts + head * UP, pts - 0.25 * UP)
        bad = np.flatnonzero(abs(error) > tolerance)
        if len(bad):
            k = bad[0]
            raise ValueError(
                f"{label} at {pts[k].round(4)} has floor offset {error[k]:.4f} m or a blocked head"
            )
        return len(pts)

    def sweep(self, label, path, half_width):
        """Exact triangle/box tests over the two level gallery corridors."""
        a, b = path[:-1], path[1:]
        length = np.linalg.norm(b - a, axis=1)
        x = (b - a) / length[:, None]
        y = np.cross(UP, x)
        pad = abs(y) * half_width
        sill, head = 0.005, 2.60
        lo, hi = np.minimum(a, b) - pad + sill * UP, np.maximum(a, b) + pad + head * UP
        for i, j in _pairs(lo, hi, self.low, self.high):
            centers = (lo[i] + hi[i]) / 2
            axes = np.stack([x[i], y[i], np.broadcast_to(UP, centers.shape)], axis=2)
            t = (self.tri[j] - centers[:, None]) @ axes
            radius = np.column_stack(
                [
                    length[i] / 2,
                    np.full(len(i), half_width),
                    np.full(len(i), (head - sill) / 2),
                ]
            )
            overlap = ((t.max(1) >= -radius) & (t.min(1) <= radius)).all(1)
            edges = np.roll(t, 1, axis=1) - t
            normals = [np.cross(edges[:, 0], edges[:, 1])]
            normals.extend(
                np.cross(edge, axis)
                for edge in edges.transpose(1, 0, 2)
                for axis in np.eye(3)
            )
            for normal in normals:
                projected, extent = _dot(t, normal[:, None]), _dot(radius, abs(normal))
                overlap &= (projected.min(1) <= extent) & (projected.max(1) >= -extent)
            if overlap.any():
                raise ValueError(f"{label} obstructed at {a[i[overlap][0]].round(4)}")
        return len(a)


def _world(path):
    p = np.asarray(path)
    return np.c_[p[:, :2] @ pl.REAR_FRAME + pl.REAR_ORIGIN_XY, p[:, 2]]


def _rear():
    road = np.vstack(
        [
            np.linspace(a, b, 6, endpoint=False)
            for a, b in zip(ROAD_CENTRELINE, ROAD_CENTRELINE[1:])
        ]
        + [ROAD_CENTRELINE[-1:]]
    )
    for i, j in [(0, 1), (-1, -2)]:
        d = road[j] - road[i]
        road[i] += 0.12 * d / np.linalg.norm(d[:2])
    return {
        "stairs": (_world(steps.UPPER_FLIGHT), 1.35),
        "east_stairs": (_world(curtain.FLIGHT) - EAST_DROP * UP, 1.35),
        "skybridge": (
            np.array(
                [
                    pl.upper_point(t, 0, pl.UPPER_DECK_Z)
                    for t in np.linspace(*pl.UPPER_WALK, 161)
                ]
            ),
            1.5,
        ),
        "lower_bridge": (_world(traverse.BRIDGE), 1.5),
        "lower": (_world(traverse.LOWER_FLIGHT), 1.5),
        "hillside": (_world(traverse.HILLSIDE), 1.5),
        "courtyard": (
            np.array([[*point(x, 12.2), 64.0] for x in np.linspace(-24, 11, 71)]),
            1.35,
        ),
        "third_arch": (
            np.array([[*point(15.795, y), 64.0] for y in np.linspace(-9.3, 4, 55)]),
            1.35,
        ),
        "road": (_world(road), 1.45),
        "middle_alley": (
            _world([[x, 234, 64] for x in np.linspace(-56, -45, 25)]),
            1.20,
        ),
        "enclosure_walk": (
            _world([[x, 171.05, 50.02] for x in np.linspace(-23, -11.8, 25)]),
            0.55,
        ),
    }


def _lanes(path, width, count):
    normal = np.cross(UP, np.gradient(path, axis=0))
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    return np.vstack([path + normal * d for d in np.linspace(-width, width, count)])


def _passages(solid):
    report = {}
    for key, (path, width) in _rear().items():
        tolerance = {"road": 0.03, "third_arch": 0.061}.get(key, 0.01)
        crossing = width == 1.5
        pts = _lanes(path, width, 15 if crossing else 3)
        report[key] = solid.floor(key, pts, tolerance, 2.6 if crossing else 2.2)
        segment = [path + UP * h for h in (0.35, 1.2, 1.8)]
        hits = solid.cast(
            np.vstack([p[:-1] for p in segment]), np.vstack([p[1:] for p in segment])
        )
        require(not np.isfinite(hits).any(), f"{key} path blocked between samples")
    return report


def _gallery(solid):
    ivy, north = np.array([18.209, 119.114]), np.array([-22.027, 162.008])
    bearings = np.deg2rad([167.92139612719467, 87.83 + 8 * 360 / 14])
    u, n = np.column_stack((np.cos(bearings), np.sin(bearings)))
    a = ivy + u * 4.4 * np.cos(np.pi / 12)
    b = north + n * 0.443 * 17.764 * np.cos(np.pi / 14)
    t = np.linspace(0, 1, 2201)[:, None]
    curve = np.c_[
        (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * (1 - t) * t * t, t**3
    ] @ np.vstack((a, a + 16 * u, b + 17 * n, b))
    line = np.vstack(
        (
            np.linspace(ivy, a, 220, endpoint=False),
            curve,
            np.linspace(b, north, 400)[1:],
        )
    )
    path = np.c_[line, np.full(len(line), 79.989)]
    distance = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    stations = [10.05, 19.84, 29.04, 36.93, 46.07]
    xy = np.column_stack([np.interp(stations, distance, c) for c in curve.T])
    feet = np.c_[xy, np.full(len(xy), 54.80)]
    require(
        np.all(abs(solid.cast(feet - UP, feet + UP) - 0.5) < 0.001),
        "Gallery footing missing",
    )
    body = np.c_[curve, np.full(len(curve), 79.989)][20:-20]
    return dict(
        floor=solid.floor("gallery", _lanes(path, 0.78, 5), 0.004, 2.60),
        piers=len(feet),
        portals=solid.sweep("gallery portals", path, 0.78),
        body=solid.sweep("gallery body", body, 1.50),
    )


def _west(solid, bed, lake):
    angle = np.deg2rad(BEARING)
    basis = np.array([[np.sin(angle), -np.cos(angle)], [np.cos(angle), np.sin(angle)]])

    def at(x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        return np.c_[CENTRE + np.c_[x.ravel(), y.ravel()] @ basis, z.ravel()]

    def stand(t, r, side, z):
        # The west bank flares out by 50% and tapers back to the two open ends.
        fade = np.clip((1.375 - abs(t)) / 0.553, 0, 1)
        if side < 0:
            r = r * (1 + 0.5 * fade**2 * (3 - 2 * fade))
        return at((55.5 + r) * np.sin(t), side * (25.5 + r) * np.cos(t), z)

    x, y = np.mgrid[-55:55.1:0.6, -25:25.1:0.6]
    field = (x / 55.5) ** 2 + (y / 25.5) ** 2 < 0.99
    # The six goalposts are intentional obstacles, checked separately.
    for u, v in [(-46.01, 0.27), (44.65, -0.37)]:
        for j in (-1, 0, 1):
            field &= (x - u - j * 0.564) ** 2 + (y - v - j * 5.735) ** 2 > 0.12**2
    arena = [at(x[field], y[field], PITCH_Z)]
    for offset in (-1.4, -0.34, 0, 0.34, 1.4):
        x = np.arange(-66.43, -55, 0.08)
        arena.append(
            at(x, offset, PITCH_Z - 0.18 * np.clip(np.ceil((-x - 59.68) / 0.34), 0, 10))
        )
        for side in (-1, 1):
            t = np.linspace(-1.56, 1.56, 420)
            arena.append(stand(t, 1.93 + offset, side, PITCH_Z))
        for bay in (1, 5, 10, 14):
            theta = -0.64 + (bay + 0.5) * 0.08 + offset / 60
            i = np.arange(38)
            arena.append(
                stand(theta, 5.5 + (i - 1.5) * 0.38 / 1.5, -1, PITCH_Z + 0.18 * (i + 1))
            )
            # Two tiers above the east promenade, with a 1.52 m cross aisle.
            i = np.arange(20)
            arena.append(
                stand(
                    theta,
                    5.69 + i * 0.38 + 1.52 * (i >= 12),
                    1,
                    PITCH_Z + 4.32 + 0.18 * (i + 1),
                )
            )
        for sign in (-1, 1):
            i = np.arange(12)
            for flight in (-1, 1):
                theta = sign * (0.44 + flight * (0.018 + offset * 0.008))
                h = 0.18 * (i + 1) if flight > 0 else 4.32 - 0.18 * i
                arena.append(stand(theta, 5.67 + i * 0.34, 1, PITCH_Z + h))
            arena.append(
                stand(
                    sign * 0.44 + np.linspace(-0.03, 0.03, 21),
                    10.36 + offset * 0.3,
                    1,
                    PITCH_Z + 2.16,
                )
            )
        t = np.linspace(-0.62, 0.62, 240)
        for r, h in ((4.88, 4.32), (10.91, 6.48)):
            arena.append(stand(t, r + offset * 0.22, 1, PITCH_Z + h))
        t = np.linspace(-0.61, 0.61, 240)
        arena.append(stand(t, 11.2 + offset / 1.5, -1, PITCH_Z - 3.7))
    bay, r, offset = np.mgrid[0:16, 11.79:15.16:25j, -0.02:0.02:11j]
    theta = -0.64 + (bay + 0.5) * 0.08 + offset
    q = stand(theta, r, -1, WATER_Z)
    depth = 20 * bed.cast(q, q - 20 * UP)
    require(
        np.all(np.isfinite(depth) & (depth > 0.5)),
        "Dry or unsupported western water arch",
    )
    require(
        np.all(abs(lake.cast(q + UP, q - UP) - 0.5) < 0.001),
        "Water sheet missing under western arches",
    )
    centers = q.reshape(16, 25, 11, 3)[:, 12, 5]
    soffit = 20 * solid.cast(centers + UP, centers + 21 * UP) + 1
    require(np.all((soffit > 15) & (soffit < 18)), "Missing or obstructed arch soffit")
    return dict(
        arena=solid.floor("arena", np.vstack(arena), 0.012, 1.8),
        wet=solid.floor("water arches", q, 0.001, 9.0),
        bays=len(soffit),
        min_depth_m=float(depth.min()),
        min_soffit_m=float(soffit.min()),
    )


def _r4(solid):
    """Test the full lake access network on the reopened geometry."""
    folder = ARCHIVE / STUDY / "Z"

    def probe(name, path, width, offsets=None):
        p = np.asarray(path)
        lines = p
        if offsets is not None:
            lines = (
                p[:, None, :]
                + np.c_[offsets, np.zeros(len(p))][:, None, :]
                * np.linspace(-width, width, 5)[None, :, None]
            )
            pts = lines.reshape(-1, 3)
            heights = (0.247, 1.145, 1.933)
            tolerance, head = 0.003, 2.18
        else:
            pts = _lanes(p, width, 3)
            heights = (0.35, 1.2, 1.8)
            tolerance, head = 0.01, 2.20
        starts, ends = [
            np.vstack([line.reshape(-1, 3) + UP * h for h in heights])
            for line in (lines[:-1], lines[1:])
        ]
        require(
            not np.isfinite(solid.cast(starts, ends)).any(),
            f"{name} obstructed between samples",
        )
        return solid.floor(name, pts, tolerance, head)

    lanes = {"east_postern": probe("east_postern", *_rear()["east_stairs"])}
    for k, p in read(folder / "jetty.json").items():
        lanes["quay_" + k] = probe(k, p, 1.11)
    for k, row in read(folder / "arrival.json").items():
        lanes[k] = probe(k, row["points"], row["width"])
    for k, p in read(folder / "gallery.json").items():
        lanes[k] = probe(k, p, 0.752 if k == "ivy_north" else 0.98)
    stairs = {
        k: probe(k, row["points"], row["width"], row["offsets"])
        for k, row in read(folder / "stairs19.json").items()
        if k not in ("north_gallery", "turning_bay")
    }
    require(
        len(lanes) == 33 and sum(lanes.values()) == 12048, "Incomplete arrival routes"
    )
    require(
        len(stairs) == 4 and sum(stairs.values()) == 2710, "Incomplete stair checks"
    )
    return dict(passages=lanes, stairs=stairs)


def _garden(solid):
    checks = []
    for h in (79.2, 83.13):
        for a, b, c, d in ((0.24, 10.0, 0.72, 3.06), (10.0, 36.95, 0.72, 5.6)):
            stations = np.array(
                [
                    [*point(x, y), h]
                    for x in np.linspace(a, b, 165)
                    for y in np.linspace(c, d, 45)
                ]
            )
            center = np.array([[*point(x, (c + d) / 2), h] for x in (a, b)])
            solid.sweep("garden arcade", center, (d - c) / 2)
            checks.append(solid.floor("garden arcade", stations, 0.002, 2.6))
    return checks


def _contacts(triangles, bed, layout):
    names = [
        "R3_Range_Foot",
        "R3_S04_Foot",
        "R4_Clerestory_Pier",
        "STR_RearHighLantern" if layout else "P3_HighLantern",
        "STR_RearHighGallery" if layout else "P3_HighRange",
        "STR_RearHighKeep" if layout else "P3_HighBlock",
        "R3_Field_Core",
        "R3_Field_Apron",
        "R3_Field_Retaining",
        "R3_Field_HillBase",
        "R3_Field_Access",
        "R3_Field_Cheek",
        "R3_Field_Foot",
        "West_S01_Foot",
        "West_S02_Foot",
        "West_S07_Foot",
        "West_N02_Foot",
        "West_N02_Bays",
        "West_N02_Return",
        "West_S03_End",
        "West_S03_EndPier",
        "West_S03_Return",
        "West_S09_Core",
        "West_S09_Face",
        "West_S10_Base",
        "West_S11_Base",
        "West_S11_Return",
    ]
    feet = []
    for key in names:
        vertices = np.unique(triangles(key).reshape(-1, 3), axis=0)
        feet.extend(vertices[vertices[:, 2] <= vertices[:, 2].min() + 0.001])
    points = np.array(feet)
    embed = 100 * (1 - bed.cast(points + 100 * UP, points))
    require(np.all(embed > 0), f"Unseated foundation near {points[embed.argmin()]}")
    joints = [
        ("STR_MachicolatedKeep_SouthCourse", "STR_MachicolatedKeep"),
        ("STR_SkybridgeArch_LandingBed", "STR_SkybridgeArch"),
        ("R4_Clerestory_Spring", "R4_Clerestory_Pier"),
        ("R4_Clerestory_Spring", "R4_Clerestory_Deck"),
        ("R4_IvyDoor_Opening", "R4_IvyGallery_Walk"),
        ("R4_Curve_Walk", "R4_IvyGallery_Walk"),
        ("R4_NorthDoor_Opening", "R4_Curve_Walk"),
    ]
    if layout:
        joints.append(("STR_SkybridgeArch_PortalReturns", "STR_SkybridgeArch"))
    for source, target in joints:
        t = triangles(source).astype(float)
        crossings = Surface(triangles(target)).cast(
            t.reshape(-1, 3), np.roll(t, 1, axis=1).reshape(-1, 3)
        )
        require(
            np.isfinite(crossings).any(), f"No contact between {source} and {target}"
        )
    return dict(
        foundations=len(names),
        samples=len(points),
        min_embed_m=float(embed.min()),
        joints=len(joints),
    )


def verify(mesh, reserves, expected_reserves):
    """Return measured coverage. Any missing or obstructed control raises ValueError."""
    require(
        len(expected_reserves) == 7 and reserves.keys() == expected_reserves.keys(),
        "Missing reserve",
    )
    for name, bounds in expected_reserves.items():
        require(
            np.shape(reserves[name]) == (2, 3)
            and np.allclose(reserves[name], bounds, rtol=0, atol=0.0001),
            f"{name} reserve moved",
        )
    v, f, ids, names = (mesh[k] for k in ("v", "f", "ids", "names"))
    require(
        np.isfinite(v).all()
        and len(f) == len(ids)
        and f.min() >= 0
        and f.max() < len(v)
        and ids.min() >= 0
        and ids.max() < len(names),
        "Invalid evaluated triangle mesh",
    )
    index = {name: i for i, name in enumerate(names)}
    require(len(index) == len(names), "Duplicate mesh name")
    require(
        not any(
            n.startswith(("R3_Watch_", "R3_WestLantern", "R4_HighLantern"))
            for n in index
        ),
        "Unresolved tower entered the promotion",
    )

    def triangles(key):
        require(key in index, f"Missing mesh {key}")
        t = v[f[ids == index[key]]]
        require(len(t) > 0, f"Empty mesh {key}")
        return t

    def select(predicate):
        keep = np.array([predicate(name) for name in names])
        tri = v[f[keep[ids]]]
        # Broad phase. Discard only triangles wholly outside the tested campus.
        for axis, lo, hi in ((1, -180, 350), (0, -230, 230)):
            tri = tri[(tri[:, :, axis].max(1) >= lo) & (tri[:, :, axis].min(1) <= hi)]
        return tri

    solid = Surface(select(lambda n: not n.startswith(("INT_", "FIG_"))))
    bed = Surface(
        select(
            lambda n: n.startswith(
                ("TER_", "P3_Rock", "P4_ApproachRockBench", "P5_Rock")
            )
        )
    )
    lake = Surface(select(lambda n: n == "L2_Water"))
    return dict(
        rear=_passages(solid),
        arrival=_r4(solid),
        garden=_garden(solid),
        gallery=_gallery(solid),
        west=_west(solid, bed, lake),
        contacts=_contacts(triangles, bed, "STR_RearHighGallery" in index),
    )
