"""Independent occlusion, tower identification and locked-view checks."""

import json

import numpy as np

from src.greybox.plate_visibility import raster_faces
from src.verify.plate_camera import PlateCamera
from .calibrate import BELL, TALL, ROUND, EAST, W, H, OUT, SPEC, FIT, View
from .project import gallery, FRONT, BACK, U, N, TARGET


def locked(scene, name):
    cam = PlateCamera(name)
    r, d, f = cam.axes
    w, h = cam.centre.astype(int) * 2
    rows = np.stack([r * cam.focal_px * 2 / w, -d * cam.focal_px * 2 / h, f, f])
    clip = np.column_stack((rows, -rows @ cam.origin))
    faces, z = raster_faces(scene, clip, w, h)

    def test(point):
        uv = cam.project(point)
        x, y = np.floor(uv).astype(int)
        if not (0 <= x < w and 0 <= y < h):
            return "outside"
        if faces[y, x] < 0:
            return "sky"
        hit = scene["names"][scene["ids"][faces[y, x]]]
        return hit if (point - cam.origin) @ f > 1 / z[y, x] else "in front of " + hit

    return test


def alternatives(scene, pose):
    # Hard-axis refits use the same two native rays, but change which
    # two world axes are assumed to be on those rays.
    for label, angle, first, second in [
        ("clock + round", pose["bearing"], BELL, ROUND),
        ("east spire + tall", pose["bearing"], EAST, TALL),
        ("oblique 75", 75, BELL, TALL),
        ("oblique 90", 90, BELL, TALL),
        ("long 70", 25, BELL, TALL),
    ]:
        pitch, lens = (
            (4.25, 70) if label.startswith("long") else (pose["pitch"], pose["lens"])
        )
        ray = View([0, 0, 0], angle, pitch, lens).ray
        left = ray([1578, 703])
        right = ray(FIT["shaft_axis"])
        t, s = np.linalg.solve(
            np.stack([left[:2], -right[:2]], axis=1), first[:2] - second[:2]
        )
        assert min(t, s) > 0
        cam = View(first - t * left, angle, pitch, lens)
        faces, _ = raster_faces(scene, cam.clip(), W // 2, H // 2)
        names = np.r_[scene["names"], np.array(["sky"])]
        ids = np.r_[scene["ids"], -1][faces]

        def width(row, token):
            x = np.where(np.char.find(names[ids[row // 2]], token) >= 0)[0]
            return (int(x.min() * 2), int((x.max() + 1) * 2)) if len(x) else None

        print(
            label,
            "origin",
            cam.origin.round(2),
            "row100 tall/round",
            width(100, "TallGrand"),
            width(100, "RoundGrand"),
            "bridge pixels ×4",
            4
            * int(
                np.isin(ids, np.where(np.char.find(names, "Bridge") >= 0)[0]).sum()
                + (ids == list(names).index("STR_SkybridgeArch")).sum()
            ),
            "clock base course width",
            width(750, "Clock"),
            "east tip",
            cam.project([*EAST[:2], 116.14]).round(1),
            "tall foot",
            cam.project([*TALL[:2], 64]).round(1),
        )


def run():
    scene = dict(np.load(OUT / "study.npz"))
    poses = json.loads((SPEC / "cameras.json").read_text())
    alternatives(scene, poses["A"])
    above = PlateCamera("above")
    crowns = [FRONT + u * U + [0, 0, z] for z in [77.96, 70.65] for u in [0.90, 8.21]]
    print("garden crowns on locked plate", above.project(crowns).round(2))
    ids = scene["ids"] == list(scene["names"]).index("STUDY_Range_GardenArcade")
    v = scene["v"][np.unique(scene["f"][ids])]
    back = v[np.abs((v - BACK) @ N) < 0.001]
    print(
        "back wall vertices, stations, levels",
        len(back),
        np.unique(np.round((back - BACK) @ U, 2)),
        np.unique(back[:, 2].round(2)),
    )
    check = {name: locked(scene, name) for name in ("above", "below")}
    below = PlateCamera("below")
    print(
        "below front course predictors",
        below.project([[39.7, 20.5, z] for z in (120, 106, 92)]),
    )
    for key, pose in poses.items():
        cam = View(**pose)
        print(key)
        for p in (
            [4250, 670],
            TARGET["projecting_lantern"],
            TARGET["right_cone"],
            TARGET["right_needle"],
        ):
            h = gallery(cam)[str(p)]
            point = BACK + h["station"] * U + [0, 0, h["z"]]
            print(
                p,
                point.round(2),
                h["below"].round(2),
                *[test(point) for test in check.values()],
            )
        # A line intersection in plan only. A centreline pick has a depth
        # ambiguity, so bracket it with 5-pixel offsets on the lawn plate.
        r = cam.ray(FIT["shaft_axis"])[:2]
        for u in (1092, 1097, 1102):
            a = below.ray([u, 100])[:2]
            t, s = np.linalg.solve(
                np.stack([a, -r], axis=1), cam.origin[:2] - below.origin[:2]
            )
            print("shaft plan crossing", u, (below.origin[:2] + t * a).round(2))
        # Compare a 2.95 m bay on the transposed plane at the observed patch.
        pos = gallery(cam)["[4250, 777]"]
        point = BACK + pos["station"] * U + [0, 0, pos["z"]]
        print(
            "bay pitch", (cam.project(point) - cam.project(point + 2.95 * U)).round(2)
        )
        # A few metres of return depth should not remove the inferred height conflict.
        for offset in (-10, 0, 10):
            r = cam.ray([4250, 670])
            print(
                "ridge Z if plane shifts",
                offset,
                round(
                    (cam.origin + r * ((BACK + offset * N - cam.origin) @ N / (r @ N)))[
                        2
                    ],
                    2,
                ),
            )


if __name__ == "__main__":
    run()
