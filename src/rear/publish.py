"""Verify the layout evidence, then publish a local-file viewer with native edge layers."""

import csv
import json
import shutil
from PIL import Image, ImageFilter
import numpy as np
from .mass import DEST, ROOT, VIEWS
from . import high, placements, shelves, junctions
from .evidence import views
from .sections import crossings, segment_sets, SLAB, CLIFF

PUBLIC = ROOT / "renders/rear/layout"
KEYS = ("base", "A", "B", "C")


def loads(f):
    return json.loads(f.read_text())


def overlay(source, target):
    # A transparent indexed layer lets all alternatives share the original PNG.
    mask = Image.open(source)
    wide = mask.width > 2000
    edge = mask.filter(ImageFilter.MaxFilter(3)) if wide else mask
    halo = mask.filter(ImageFilter.MaxFilter(5 if wide else 3))
    layer = Image.new("P", mask.size)
    layer.putpalette([0, 0, 0, 6, 32, 45, 0, 245, 255])
    layer.paste(1, mask=halo)
    layer.paste(2, mask=edge)
    layer.save(target, transparency=bytes([0, 140, 224]), bits=2)


def survey(key):
    out = DEST / key
    qa = loads((DEST.parent / "rear" if key == "base" else out) / "checks.json")
    g = qa["gates"]
    assert qa["overall_pass"] and all(v["passed"] for v in g.values())
    counts = [
        g["route"]["waypoints_checked"],
        g["route"]["samples_checked"],
        len(g["route"]["stairs"]["details"]),
        g["sockets"]["sockets_passed"],
        g["sockets"]["interior_volumes_count"],
        g["west_approach"]["floor_samples_supported"],
    ]
    assert counts == [27, 825, 3, 9, 7, 7755]
    probes = loads(out / "probes.json")
    assert not any(probes["door_blockers"].values())
    if key != "base":
        for name in ["road", "stairs", "lower", "third_arch"]:
            assert (
                not probes[name]["misses"] and not probes[name]["centre_obstacles"]
            ), (key, name)
        assert (
            min(
                probes["arcade_min_embed"],
                min(0.001 - v["max_air"] for v in probes["foundations"].values()),
            )
            >= 0
        )
    else:
        # Baseline lacks the proposed paths. Do not report nonexistent walks.
        probes = {
            k: v
            for k, v in probes.items()
            if k in ("door_blockers", "slab_ground_z", "arcade_min_embed")
        }
    data = dict(np.load(out / "scene.npz"))
    cut = segment_sets(data, 39.7)
    edge = cut[SLAB][:, :, 0].max()
    assert abs(edge - (66 if key in ("base", "A") else 52)) < 0.001

    def level(y):
        return max(
            z
            for n, v in cut.items()
            if n.startswith(("P2_Rock", "TER_"))
            for z in crossings(v, y)
        )

    support = dict(
        edge_y=edge,
        rock_z_at_edge=level(edge - 0.001),
        old_cliff_z_at_66=max(crossings(cut[CLIFF], 66)),
        rock_z_at_66=level(66),
        soffit=58,
    )
    if key != "base":
        assert level(edge - 0.001) >= 57.999
    joints = {}
    if key != "base":
        for a, b in [
            ("LeftShoulder", "LeftLantern"),
            ("WestCone", "STR_EastGothicWing"),
            ("FrontWall", "Projection"),
            ("FrontWall", "Drum"),
            ("ShortReturn", "Projection"),
            ("Middle", "BackRoof"),
            ("Middle", "STR_TallGrandTower"),
        ] + (
            [("EastReturn", "STR_EastGothicWing"), ("EastReturn", "WestCone")]
            if key != "A"
            else []
        ):
            names = ["P2_" + a, b if b.startswith("STR") else "P2_" + b]
            joints[a + " / " + b] = placements.joint(data, 65.5, names)
    report = dict(
        meshes=g["mesh"]["mesh_object_count"],
        checks={k: v["passed"] for k, v in g.items()},
        counts=counts,
        west=g["west_approach"],
        probes=probes,
        slab=support,
        overlap_m2_at_z65_5=joints,
        plan_gap_m=junctions.separations(key) if key != "base" else {},
        dimensions=loads(out / "dimensions.json") if key != "base" else {},
        views={},
    )
    for title, cam, w, h, plate in views():
        row = loads(out / (title + ".json"))
        assert row["size"] == [w, h]
        np.testing.assert_array_equal(row["axes"], cam.axes)
        np.testing.assert_array_equal(row["origin"], cam.origin)
        if title == "above":
            old = Image.open(DEST / "base/above_mask.png")
            now = Image.open(out / "above_mask.png")
            for x, y in [(279, 462), (516, 462), (308, 694), (541, 694)]:
                b = (x - 12, y - 12, x + 13, y + 13)
                assert old.crop(b).tobytes() == now.crop(b).tobytes()
            assert not any(
                "GreatHall" in n or "FormalGardens" in n or "STUDY_Hall_" in n
                for n in row["replaced_by_additions"]
            )
        if title == "below":
            assert row["bridge_daylight"] == 1850
        if title in VIEWS and key != "base":
            # Project the ridge ends and the transposed 2.95 m pitch on the actual face.
            dims = report["dimensions"]
            ridge = np.array(dims["HighRidge"]["ridge"])
            n = 28 if key == "A" else 16.35
            ray = cam.ray([4250, 777])
            dist = ((high.point(0, n) - cam.origin[:2]) @ high.N) / (ray[:2] @ high.N)
            p = cam.origin + dist * ray
            row.update(
                ridge_end_uv=cam.project(ridge),
                pitch_at_4250=abs(cam.project(p + np.r_[high.U * 2.95, 0])[0] - 4250),
                extrapolated_station=(p[:2] - high.ORIGIN) @ high.U,
            )
            if title == "A":
                assert all(x is not None for x in row["gallery_x4250"])
        report["views"][title] = row
    return report


def publish():
    records = {k: survey(k) for k in KEYS}
    PUBLIC.mkdir(parents=True, exist_ok=True)
    with (PUBLIC / "projections.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "layout",
                "camera",
                "object",
                "unoccluded_ltrb",
                "visible_ltrb",
                "visible_pixels",
                "note",
            ]
        )
        for k, record in records.items():
            out = PUBLIC / k
            out.mkdir(exist_ok=True)
            for title, _, w, h, plate in views():
                row = record["views"][title]
                for name, b in row.pop("objects", {}).items():
                    writer.writerow(
                        [
                            k,
                            title,
                            name,
                            b.get("projected"),
                            b.get("visible"),
                            b["pixels"],
                            b.get("frame", ""),
                        ]
                    )
                src = DEST / k / (title + ".jpg")
                assert Image.open(src).size == (w, h)
                shutil.copyfile(src, out / src.name)
                if plate:
                    overlay(
                        DEST / k / (title + "_mask.png"), out / (title + "_edges.png")
                    )
            for name in ["plan.png", "sections.png"]:
                shutil.copyfile(DEST / k / name, out / name)
    evidence = dict(
        count_order=[
            "waypoints",
            "walk samples",
            "stairs",
            "sockets",
            "volumes",
            "west floor probes",
        ],
        crown_centres_checked=[[279, 462], [516, 462], [308, 694], [541, 694]],
        road_sd_z=shelves.ROAD,
        upper_sd_z=shelves.FLIGHT,
        lower_sd_z=shelves.LOWER,
        variants=records,
    )
    (PUBLIC / "measurements.json").write_text(
        json.dumps(
            evidence, indent=2, default=lambda a: np.asarray(a).round(5).tolist()
        )
        + "\n"
    )
    shutil.copyfile(DEST / "trials.json", PUBLIC / "trials.json")
    junctions.sheet(PUBLIC)
    print("Verified four layout sets", PUBLIC)


if __name__ == "__main__":
    publish()
