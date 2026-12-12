"""Check the entire west approach. The standard socket rays start inside the bay."""

from mathutils import Vector

from verify.audit_phase1 import audit_gate2_walkthrough


def check(rc):
    """Use the existing scene BVH, from WP15 to the first metre of Hall floor."""
    x0, x1, center, floor = -61.5, -54.5, 20.0, 64.0
    paths = []
    for y in (center - 1, center, center + 1):
        route = [
            {"label": "WestPlaza", "xyz": (x0, y, floor)},
            {"label": "HallFloor", "xyz": (x1, y, floor)},
        ]
        audit = audit_gate2_walkthrough({"playable_walkthrough_path": route}, rc)
        paths.append(
            {
                "y_m": y,
                "passed": audit["passed"],
                "samples": audit["samples_checked"],
                "obstructions": (audit["lateral_violations"] + audit["headroom_violations"])[:2],
            }
        )

    # Count only the uninterrupted clear interval centred on the portal.
    east = Vector((1, 0, 0))

    def half_width(sign, height):
        for cm in range(181):
            point = Vector((x0, center + sign * cm / 100, floor + height))
            if rc.ray_cast(point, east, x1 - x0)[0]:
                return max(0, cm - 1)
        return 180

    widths = {str(h): (half_width(-1, h) + half_width(1, h)) / 100 for h in (0.2, 1.0, 1.8, 2.2, 2.6)}
    # Five-centimetre grid across the three capsule tracks and their sides.
    up = Vector((0, 0, 1))
    ground = []
    clearance = 9.0
    for ix in range(141):
        for iy in range(-27, 28):
            point = Vector((x0 + ix * 0.05, center + iy * 0.05, floor + 1))
            hit, pos, normal, _, _, _ = rc.ray_cast(point, -up, 3)
            if hit and normal.z > 0.7:
                ground.append(pos.z)
                clearance = min(clearance, point.z - pos.z + rc.ray_cast(point, up, 8)[3])

    floor_ok = len(ground) == 141 * 55 and max(abs(z - floor) for z in ground) <= 0.025
    return {
        "passed": all(p["passed"] for p in paths)
        and floor_ok
        and clearance >= 2.6
        and widths["1.8"] >= 3.0
        and widths["2.6"] >= 1.4,
        "x_range_m": [x0, x1],
        "paths": paths,
        "clear_width_m_by_height_m": widths,
        "floor_samples_supported": len(ground),
        "floor_samples_expected": 141 * 55,
        "floor_range_m": [min(ground), max(ground)] if ground else None,
        "min_headroom_over_central_2_7_m": round(clearance, 3) if ground else None,
    }
