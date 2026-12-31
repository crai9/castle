"""Independent source controls for the common R4 promotion.

The oracles are the two original reopened Blender exports, never the other
member of a new pair. Compare the complete object inventory first, then the
world triangles. A correct bounding box alone cannot detect a reshaped shore.
"""

import numpy as np

from src.incremental.reconstruction import GEOMETRY, REPORTS
from src.incremental.store import (
    ROOT,
    STEMS,
    STUDY,
    fingerprint,
    geometry_hash,
    read,
    require,
    split,
)
from src.study.provenance import digest

# Building worktrees carry the checked pair. Read the much larger private
# source studies from the primary checkout only, without duplicating them.
ARCHIVE = ROOT
if (ROOT / ".git").is_file():
    from src.blender_queue import primary_checkout

    ARCHIVE = primary_checkout()
CONTROL = ROOT / "specs/study/structure.json"
OPTIONS = ("Z", "Z2")
ARCADE = "STUDY_Range_GardenArcade"
DRUM = ARCADE + "_Drum_Belt"
TOWER = "R4_HighLantern"
SUPPORT = ("R4_LanternTransfer_", "R4_LanternSaddle_")
SLATES = ("STUDY_Slate_R4_HighLantern", "STUDY_Slate_Lead_R4_HighLantern")
CENTRE = (-71.43992008383394, 247.57995800968249)
BEARING = 1.7084688221125963
PITCH_Z = 21.542691918578598
WATER_Z = -0.18
EAST_TRANSLATION = (3.428, 7.708, 2.439)
EAST_DROP = 15.776


def alternative(name):
    # P3_HighLantern and STR_RearHighLantern are shared low masonry piers.
    return name.startswith((TOWER, *SUPPORT, *SLATES))


def inventory(stem, *, check_scenes=True):
    """Resolve the exact exceptions, including all dressing outside the structural exports."""
    sources = []
    for option in OPTIONS:
        path = ARCHIVE / STUDY / option / (stem + "-edits.json")
        require(digest(path) == REPORTS[option, stem], f"Changed source report {path}")
        report = read(path)
        if check_scenes:
            require(
                digest(path.with_name(stem + ".blend")) == report["sha256"],
                f"Changed {option}/{stem}",
            )
        sources.append(report)
    a, b = sources
    require(
        a["locks"] == b["locks"], f"Camera disagreement between the {stem} controls"
    )
    z, east = [r["unchanged"] | r["new"] for r in sources]
    detail = stem == "candidate"
    winter_only = z.keys() - east.keys()
    require(
        len(winter_only) == (7 if detail else 3)
        and all(k.startswith(SUPPORT) for k in winter_only),
        f"Unexpected winter-only components {winter_only}",
    )
    require(
        east.keys() - z.keys() == ({DRUM} if detail else set()),
        "Unexpected eastern-only components",
    )
    changed = {
        k for k in z.keys() & east.keys() if z[k] != east[k] and not alternative(k)
    }
    # left_r4.py is explicitly a Z2-only window spacing trial on the existing
    # detail drum. Keep its common underlying garden_r4 version, as in Z.
    require(
        changed == ({ARCADE} if detail else set()),
        f"Unexpected shared differences {changed}",
    )
    removed = sorted(k for k in z if alternative(k))
    expected = {k: value for k, value in z.items() if k not in removed}
    require(
        len(removed) == (30 if detail else 4)
        and len(expected) == (3384 if detail else 805),
        f"Wrong number of retained {stem} objects",
    )
    return expected, removed, a["locks"]


def compare_groups(observed, expected, label, *, translations=frozenset()):
    """Check world geometry even when both scene generators made the same mistake."""
    missing = expected.keys() - observed.keys()
    extra = observed.keys() - expected.keys()
    require(
        not missing and not extra,
        f"{label} inventory missing {sorted(missing)[:6]}, extra {sorted(extra)[:6]}",
    )
    for k, (v, f) in expected.items():
        a, b = observed[k]
        require(np.array_equal(b, f), f"{label} topology changed at {k}")
        require(a.shape == v.shape, f"{label} vertex count changed at {k}")
        if not np.array_equal(a, v):
            error = np.max(np.abs(a - v))
            if k in translations and error <= 0.0001:
                continue
            raise ValueError(
                f"{label} world coordinates changed at {k} by {error:.6f} m"
            )


def source_groups(option, stem):
    path = ARCHIVE / STUDY / option / (STEMS[stem] + ".npz")
    with np.load(path, allow_pickle=False) as data:
        model = dict(data)
    require(
        geometry_hash(model) == GEOMETRY[option, stem],
        f"Changed frozen {option} world geometry for {stem}",
    )
    return split(model)


def field_metrics(groups):
    """Recover the pitch origin, oriented spans and roof-side orientation from actual geometry."""
    v = groups["R3_Field_Turf"][0].astype(float)
    centre = (v[:, :2].min(0) + v[:, :2].max(0)) / 2
    _, axes = np.linalg.eigh(np.cov(v[:, :2].T))
    axis = axes[:, -1]
    bearing = float(np.degrees(np.arctan2(axis[0], -axis[1])) % 180)
    length, width = np.ptp((v[:, :2] - centre) @ axes[:, ::-1], axis=0)
    require(
        np.allclose(
            [*centre, v[:, 2].max(), length, width, bearing],
            [*CENTRE, PITCH_Z, 111.0, 51.0, BEARING],
            atol=0.0001,
            rtol=0,
        ),
        f"Wrong arena location, elevation, dimensions or bearing: {centre}, {length} x {width}, {bearing}",
    )
    # Check both three-post goal rows in plan and their seating below the sand.
    posts = groups["R3_Field_Goal"][0].astype(float).reshape(6, 24, 3)
    t = np.deg2rad(BEARING)
    basis = np.array([[np.sin(t), -np.cos(t)], [np.cos(t), np.sin(t)]])
    local = (posts.mean(1)[:, :2] - CENTRE) @ basis.T
    expected = [
        [x + j * 0.564, y + j * 5.735]
        for x, y in ((-46.01, 0.27), (44.65, -0.37))
        for j in (1, 0, -1)
    ]
    require(
        np.allclose(local, expected, rtol=0, atol=0.0001)
        and np.allclose(posts[:, :, 2].min(1), PITCH_Z - 0.67, rtol=0, atol=0.0001)
        and np.allclose(posts[:, :, 2].max(1), PITCH_Z + 5.708, rtol=0, atol=0.0001),
        "Misplaced goalpost",
    )
    return dict(
        centre_m=centre.tolist(),
        goals=len(posts),
        elevation_m=float(v[:, 2].max()),
        bearing_deg=bearing,
        length_m=float(length),
        width_m=float(width),
    )


def lake_metrics(groups):
    v, f = groups["L2_Water"]
    top = int(
        np.count_nonzero(
            np.all(np.isclose(v[f, 2], WATER_Z, atol=0.00001, rtol=0), axis=1)
        )
    )
    require(
        len(v) == 9988
        and len(f) == 19972
        and top == 4992
        and abs(float(v[:, 2].max()) - WATER_Z) < 0.00001
        and float(np.ptp(v[:, 1])) >= 12379.99,
        "Missing full water surface or altered lake extent",
    )
    require(len(groups["TER_DistantValley"][0]) == 370395, "Wrong valley resolution")
    return dict(
        vertices=len(v),
        surface_triangles=top,
        bounds_m=[v.min(0).tolist(), v.max(0).tolist()],
    )


def measure(model, stem):
    g = split(model)
    arena = field_metrics(g)
    lake = lake_metrics(g)
    require(
        not any(
            alternative(k) or k.startswith(("R3_Watch_", "R3_WestLantern")) for k in g
        ),
        "Unresolved tower entered the shared model",
    )
    require(
        not any(k.startswith("L3_") for k in g), "Older arena entered the shared model"
    )
    pier = "P3_HighLantern" if stem == "candidate" else "STR_RearHighLantern"
    require(
        np.allclose(
            [g[pier][0][:, 2].min(), g[pier][0][:, 2].max()],
            [54.8, 79.665],
            atol=0.001,
            rtol=0,
        ),
        "Missing or displaced gallery pier",
    )
    for option in OPTIONS:
        parent = source_groups(option, stem)
        # The neutral scene has the shared arcade before the optional left drum probe.
        use_arcade = stem == "candidate" and option == "Z2"
        expected = {
            k: v
            for k, v in parent.items()
            if not alternative(k) and k != DRUM and not (use_arcade and k == ARCADE)
        }
        actual = {k: v for k, v in g.items() if not (use_arcade and k == ARCADE)}
        compare_groups(actual, expected, f"{stem} vs {option}")
        del parent, expected, actual
    require(
        geometry_hash(model) == read(CONTROL)[stem]["geometry"],
        f"{stem} differs from the frozen common geometry",
    )
    return dict(
        geometry_sha256=geometry_hash(model),
        objects=len(g),
        faces=len(model["f"]),
        arena_groups=sum(k.startswith("R3_Field_") for k in g),
        terrain_groups=sum(k.startswith("TER_") for k in g),
        arena=arena,
        lake=lake,
    )


def check_objects(
    stem, signatures, looks, locks, reserves, lights, *, check_scenes=True
):
    expected, _, source_locks = inventory(stem, check_scenes=check_scenes)
    require(
        signatures == expected,
        f"{stem} changed objects {sorted(k for k in signatures.keys() | expected.keys() if signatures.get(k) != expected.get(k))[:8]}",
    )
    control = read(CONTROL)
    require(locks == source_locks, "Camera transform or optics changed")
    require(reserves == control["reserves"], "Interior reserve moved")
    require(
        looks.keys() == expected.keys()
        and fingerprint(looks) == control[stem]["appearance"],
        f"{stem} materials, UVs, landmarks or visibility differ",
    )
    require(
        fingerprint(lights) == control[stem]["lights"],
        f"{stem} light positions or energy changed",
    )
