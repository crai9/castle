"""Check reopened geometry, supports, route and plate projections."""

import json

import numpy as np
from PIL import Image

from ..sections import CLIFF, SLAB, crossings, segment_sets
from .common import DEST
from .render_views import views, render_variant


def _loads(p):
    return json.loads(p.read_text())


def survey(variant="refined"):
    out = DEST / variant
    qa = _loads(out / "checks.json")
    g = qa["gates"]
    assert qa["overall_pass"] and all(v["passed"] for v in g.values()), (variant, qa)
    counts = [
        g["route"]["waypoints_checked"],
        g["route"]["samples_checked"],
        len(g["route"]["stairs"]["details"]),
        g["sockets"]["sockets_passed"],
        g["sockets"]["interior_volumes_count"],
        g["west_approach"]["floor_samples_supported"],
    ]
    assert counts == [27, 825, 3, 9, 7, 7755], counts

    probes = _loads(out / "probes.json")
    assert not any(probes["door_blockers"].values()), probes["door_blockers"]

    # Resolved Pass 2 enclosure joints assertions
    ej = probes["enclosure_joints"]
    assert ej["drum_to_front_wall_overlap_tris"] > 0, ej
    assert ej["front_wall_to_projection_overlap_tris"] > 0, ej
    assert ej["projection_to_short_return_overlap_tris"] > 0, ej
    assert ej["chimney_gable_to_low_roof_overlap_tris"] > 0, ej
    assert ej["front_wall_to_chimney_gable_gap_m"] >= 1.2, ej

    # Pass 4 & 3 regression guards
    assert probes["road_metrics"]["min_width_m"] >= 4.0, probes["road_metrics"]
    assert probes["road_metrics"]["max_grade_pct"] <= 15.5, probes["road_metrics"]
    assert probes["east_wing_return_overlap_tris"] > 0
    assert probes["lantern_to_landing_tread_m"] >= 2.0
    assert probes["arcade_min_embed"] >= 7.0

    for route_name in (
        "enclosure_walk",
        "lower",
        "lower_bridge",
        "skybridge",
        "road",
        "middle_alley",
        "stairs",
        "hillside",
        "courtyard",
        "third_arch",
    ):
        assert not probes[route_name]["misses"], (
            variant,
            route_name,
            probes[route_name]["misses"][:3],
        )
        assert not probes[route_name]["centre_obstacles"], (variant, route_name)
    for fname, fstat in probes["foundations"].items():
        assert fstat["max_air"] <= 0.001, (variant, fname, fstat)

    data = dict(np.load(out / "scene.npz"))
    cut = segment_sets(data, 39.70)
    edge_y = float(cut[SLAB][:, :, 0].max())
    assert abs(edge_y - 52.0) < 0.001, (variant, edge_y)

    def rock_z(y_val):
        return max(
            z
            for n, segs in cut.items()
            if n.startswith(("P3_Rock", "P4_ApproachRockBench", "P5_Rock", "TER_"))
            for z in crossings(segs, y_val)
        )

    support = dict(
        edge_y=edge_y,
        rock_z_at_edge=rock_z(edge_y - 0.001),
        old_cliff_z_at_66=max(crossings(cut[CLIFF], 66.0)),
        rock_z_at_66=rock_z(66.0),
        soffit=58.0,
    )
    assert support["rock_z_at_edge"] >= 57.999, support

    report = dict(
        meshes=g["mesh"]["mesh_object_count"],
        checks={k: v["passed"] for k, v in g.items()},
        counts=counts,
        west=g["west_approach"],
        probes=probes,
        slab=support,
        views={},
    )
    for title, cam, w, h, plate in views(variant):
        row = _loads(out / f"{title}.json")
        assert row["size"] == [w, h], (variant, title, row["size"], [w, h])
        np.testing.assert_allclose(row["axes"], cam.axes, atol=1e-4)
        np.testing.assert_allclose(row["origin"], cam.origin, atol=1e-4)
        if title == "above":
            assert row.get("four_aerial_crowns_identical", False)
            old = Image.open(out / "campus_above_mask.png")
            now = Image.open(out / "above_mask.png")
            for x, y in [(279, 462), (516, 462), (308, 694), (541, 694)]:
                box = (x - 12, y - 12, x + 13, y + 13)
                assert old.crop(box).tobytes() == now.crop(box).tobytes()
            assert not any(
                "GreatHall" in n or "FormalGardens" in n or "STUDY_Hall_" in n
                for n in row.get("replaced_by_additions", {})
            )
        if title == "below":
            assert row["bridge_daylight"] == 1850
            assert row["new_sky_loss_above_v190"] == 0
        if title == "A":
            for name in ("P3_HighConeCap", "P3_HighFarPeakCap"):
                assert max(abs(n) for n in row["landmarks"][name]["delta"]) < 1
        report["views"][title] = row
    return report


def verify():
    render_variant("revision")
    report = survey("revision")
    probes = report["probes"]
    assert len(probes["foundations"]) == 44
    east = probes["east_stairs"]
    assert not east["misses"] and not east["centre_obstacles"], east
    contacts = probes["range_wall_intersections"]
    assert len(contacts) == 5 and min(contacts.values()) > 0, contacts
    (DEST / "revision/survey.json").write_text(
        json.dumps(report, indent=2, default=lambda n: n.item()) + "\n"
    )


if __name__ == "__main__":
    verify()
