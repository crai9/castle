"""Metre sections of the two rear crossings on evaluated triangles."""

import numpy as np
from mathutils import Vector

from ..geometry import skyline as high, traverse as low
from ..mass import xy


def walkways():
    def world(path):
        return np.array([[*xy(s, d), z] for s, d, z in path])

    yield (
        "skybridge",
        np.array([high.point(u, 0, high.DECK) for u in np.linspace(*high.WALK, 161)]),
        ("STR_SkybridgeArch",),
    )
    lower = ("P5_LowerSteps", "P5_LowerShelf")
    yield "lower_bridge", world(low.BRIDGE), lower
    yield "lower", world(low.LOWER_FLIGHT), lower
    yield "hillside", world(low.HILLSIDE), lower[:1]


def survey(tree, names):
    """Test a 3 m ribbon through both thresholds, the turn and hillside steps."""
    up = Vector((0, 0, 1))
    report = {}
    for key, path, owners in walkways():
        levels, widths, head, rows = [], [], [], []
        tangent = np.gradient(path[:, :2], axis=0)
        normals = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]
        sections = []
        offsets = sorted([*np.linspace(-1.5, 1.5, 13), -1.16, 1.16])
        centre_index = len(offsets) // 2
        for pt, n in zip(path, normals):
            centre = Vector(pt)
            across = Vector((*n, 0))
            section = [centre + across * u for u in offsets]
            sections.append(section)
            floors, clearance = [], []
            for p in section:
                floor, _, idx, _ = tree.ray_cast(p + up * 0.23, -up, 0.45)
                assert floor and abs(floor.z - p.z) < 0.01 and names[idx] in owners, (
                    key,
                    p,
                    floor,
                    names[idx] if floor else None,
                )
                floors.append(floor.z)
                dist = tree.ray_cast(floor + up * 0.01, up, 12)[3]
                clearance.append(12 if dist is None else 0.01 + dist)
            # Cast sideways at the base, parapet, cap, and standing heights.
            widths_here = []
            for z in (0.10, 0.30, 0.76, 0.83, 0.90, 1.20, 1.65, 1.80):
                halves = [
                    tree.ray_cast(centre + up * z, sign * across, 6)[3]
                    for sign in (-1, 1)
                ]
                widths_here.append(sum(6 if h is None else h for h in halves))
            levels.append(floors)
            widths.append(min(widths_here))
            head.append(min(clearance))
            rows.append([*pt, *floors[::centre_index], widths[-1], head[-1]])
        assert min(head) >= 2.60 and min(widths) >= 3, (key, min(head), min(widths))
        # Capsule centre at +/-1.16 m, plus its outer 340 mm sweep.
        for left, right in zip(sections, sections[1:]):
            for p, q in zip(left, right):
                for a, b in ((p, q), (q, p)):
                    for h in (0.20, 0.34, 0.9, 1.46, 1.8):
                        direction = b - a
                        hit = tree.ray_cast(
                            a + h * up, direction.normalized(), direction.length
                        )
                        assert hit[0] is None, (key, a, b, h, names[hit[2]])
        run = np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1)
        z = np.asarray(levels)
        crossfall = np.ptp(z, axis=1).max()
        rise = np.diff(z[:, centre_index])
        if key in ("skybridge", "lower_bridge"):
            assert np.ptp(z) < 0.01 and run.max() <= 0.25
        if key == "lower":
            assert (abs(rise) / run).max() <= 1 / 12
        if key == "hillside":
            assert abs(rise).max() <= 0.19 and run.min() >= 0.30
        report[key] = dict(
            length_m=run.sum(),
            width_m=min(widths),
            head_m=min(head),
            rise_m=z[-1, centre_index] - z[0, centre_index],
            max_grade=float((abs(rise) / run).max()),
            max_side_delta_m=crossfall,
            max_step_m=abs(rise).max(),
            stations=rows,
        )
    return report


def vaults(tree, names):
    """Section both soffits and shoot through each barrel from outside both faces."""
    results = {}

    def meadow(u, v, z):
        return (*xy(u, low.DEPTH + v), z)

    for label, point, a, b, spring, crown, owner in (
        (
            "high",
            high.point,
            high.LEFT,
            high.RIGHT,
            high.SPRING,
            high.CROWN,
            "STR_SkybridgeArch",
        ),
        (
            "low",
            meadow,
            low.CENTRE - low.HALF_SPAN,
            low.CENTRE + low.HALF_SPAN,
            low.SPRING,
            low.SPRING + low.RISE,
            "P5_LowerRetaining",
        ),
    ):
        rows = []
        for u in np.linspace(a + 0.32, b - 0.32, 31):
            heights = []
            z = spring - 1.1
            for v in (-1.98, 0, 1.98):
                p, _, idx, _ = tree.ray_cast(point(u, v, z), (0, 0, 1), 12)
                assert p and names[idx] == owner, (
                    label,
                    u,
                    v,
                    p,
                    names[idx] if p else None,
                )
                heights.append(p.z)
            assert np.ptp(heights) < 0.01
            for sign in (-1, 1):
                for h in (z, (z + min(heights)) / 2):
                    start = Vector(point(u, sign * 2.65, h))
                    vector = Vector(point(u, -sign * 2.65, h)) - start
                    hit = tree.ray_cast(start, vector.normalized(), vector.length)
                    assert hit[0] is None, (label, u, h, names[hit[2]])
            rows.append([u, *heights])
        assert abs(rows[15][2] - crown) < 0.01
        assert np.max(np.abs(np.array(rows)[:, 1:] - np.array(rows)[::-1, 1:])) < 0.01
        results[label] = rows
    return results


def bearings():
    """Vertex indices of each founding face in the stable P5 merge order."""
    from ..upper.common import ShellBuilder

    builder = ShellBuilder()
    low.build(builder)
    result = {}
    offsets = {}
    for name, (pts, _) in builder.parts.items():
        key = "P5_" + name.split("_")[0]
        offset = offsets.get(key, 0)
        offsets[key] = offset + len(pts)
        if name.startswith(
            (
                "LowerShelf_Bed",
                "LowerSteps_Bed",
                "LowerSteps_HillBed",
                "LowerRetaining_Wing",
            )
        ) and not name.endswith("Cap"):
            ids = (0, 1, 2, 3)
        elif name.startswith("LowerRetaining_Pier"):
            ids = (0, 3, 7, 4)
        else:
            continue
        result.setdefault(key, []).append(np.array(ids) + offset)
    return result


def perimeter(verts, faces):
    samples = []
    for ids in faces:
        ring = verts[ids]
        for a, b in zip(ring, np.roll(ring, 1, axis=0)):
            count = int(np.ceil(np.linalg.norm(b - a) / 0.25))
            samples.extend(np.linspace(a, b, count, endpoint=False))
        samples.append(ring.mean(axis=0))
    return np.array(samples)
