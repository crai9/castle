"""Verify the saved pair against both R4 controls, independently of each other."""

import numpy as np

from src.incremental.store import (
    ROOT,
    STEMS,
    STUDY,
    Study,
    fingerprint,
    read,
    require,
    split,
)
from src.study.provenance import digest
from src.verify.walk_evidence import walk

from . import guard, packet, spatial

ACTIVE = ROOT / "specs/study/structure_release.json"
FILES = {"layout": "castle_greybox", "candidate": "candidate"}


def inputs():
    source = read(spatial.CONTROL)
    for path, sha in source["routes"].items():
        require(digest(spatial.ARCHIVE / path) == sha, "Changed route control " + path)
    return source


def hygiene(stem, mesh, expected):
    """Pin the complete defect records, including counts, never just object names."""
    for key in (
        "banned_objects",
        "banned_collections",
        "missing_structures",
        "negative_determinant_objects",
        "empty_meshes",
        "missing_required_collections",
        "empty_required_collections",
        "renderable_interior_volumes_warning",
        "root_loose_meshes",
    ):
        require(not mesh[key], f"{stem} {key}: {mesh[key]}")
    for key, records in expected.items():
        observed = sorted(mesh[key], key=lambda row: row["object"])
        require(
            mesh[key + "_count"] == len(records) and records == observed,
            f"Changed {stem} {key}",
        )
    require(
        mesh["passed"] is (not any(expected.values())), "Unexpected mesh audit result"
    )
    if not mesh["passed"]:
        print(
            "OPEN inherited detail findings", {k: len(v) for k, v in expected.items()}
        )


def verify_gates(stem, gates):
    walk(read(ROOT / "specs/masterplan.json"), gates)
    hygiene(stem, gates["mesh"], read(spatial.CONTROL)[stem]["inherited"])
    if stem == "candidate":
        joins = gates["exterior_joins"]
        require(
            joins["passed"]
            and set(joins["probes"]) == {"lower_ramp", "cone", "spire"}
            and gates["west_approach"]["passed"],
            "Blocked approach or eastern windows",
        )


def channel(path):
    from studies.lake.reconstruction.r4.code.channel4 import verify

    result = verify(
        path,
        spatial.ARCHIVE / STUDY / "code/channel.csv",
        spatial.ARCHIVE / "build/lake/recon3/measure/J-mountains.npz",
    )
    require(
        result["passed"]
        and result["vertices"] == 402
        and result["radius_m"] == 18
        and result["draft_m"] == 2,
        "Lake channel is missing, too shallow or obstructed",
    )
    return {k: result[k] for k in ("vertices", "radius_m", "draft_m", "minimum_plan_m")}


def survey(path, stem, reserves, db, revision):
    controls = inputs()
    with np.load(path, allow_pickle=False) as data:
        model = dict(data)
    if revision["name"] == packet.BASE:
        metrics = spatial.measure(model, stem)
    else:
        # In a later trial the original still has to match both oracles.
        # The additional, explicit edits must match the host recipe independently.
        original = db.arrays(packet.BASE, stem)
        metrics = spatial.measure(original, stem)
        expected = split(db.arrays(revision["name"], stem))
        observed = split(model)
        spatial.compare_groups(
            observed,
            expected,
            stem,
            translations={
                k
                for k, item in revision["models"][stem]["write"].items()
                if item["op"] == "move"
            },
        )
        metrics["trial_changes"] = sorted(revision["models"][stem]["write"])
        metrics["arena"] = spatial.field_metrics(observed)
        metrics["lake"] = spatial.lake_metrics(observed)
    measurements = guard.verify(model, reserves, controls["reserves"])
    return dict(spatial=metrics, clearance=measurements, channel=channel(path))


def shared(inventories):
    """Intersection is a supplementary check. The primary controls are fixed external originals."""
    layout, detail = [inventories[s]["signatures"] for s in STEMS]
    original = [spatial.inventory(s, check_scenes=False)[0] for s in STEMS]
    common = {k for k, v in original[0].items() if v == original[1].get(k)}
    require(
        common and all(k in layout and layout[k] == detail.get(k) for k in common),
        "The shared profiles diverged",
    )
    return len(common)


def check_pair(folder, *, repeat=True):
    db = Study(spatial.ARCHIVE)
    revision = packet.prepared(db)[-1]
    version = packet.version(packet.sources())
    if repeat:
        require(folder.name == version[:16], "Stale pair. Run make structure.")
    observed = {}
    for stem, base in FILES.items():
        path = folder / base
        report = read(path.with_suffix(".json"))
        require(
            report["version"] == version
            and report["stem"] == stem
            and report["revision"] == revision["sha256"],
            "Wrong paired build " + stem,
        )
        for suffix, key in ((".blend", "sha256"), (".npz", "export_sha256")):
            require(
                digest(path.with_suffix(suffix)) == report[key],
                f"Changed {stem} {suffix}",
            )
        if stem == "candidate":
            require(
                report["layout"] == digest(folder / "castle_greybox.blend"),
                "The two files are from different builds",
            )
        info = observed[stem] = report["inventory"]
        if revision["name"] == packet.BASE:
            spatial.check_objects(stem, **info)
        else:
            require(
                fingerprint(info["signatures"]) == report["replay"]["signature"],
                "Edited object inventory mismatch",
            )
        verify_gates(stem, report["gates"])
        if repeat:
            result = survey(
                path.with_suffix(".npz"), stem, info["reserves"], db, revision
            )
            require(
                result == report["controls"], f"{stem} saved spatial results differ"
            )
        c = report["controls"]["clearance"]
        require(
            len(c["rear"]) == 11
            and sum(c["rear"].values()) == 8193
            and c["gallery"]["floor"] == 14100
            and c["gallery"]["piers"] == 5
            and c["garden"] == [7425] * 4
            and c["west"]["wet"] == 4400
            and c["west"]["arena"] == 22344
            and c["contacts"]["foundations"] == 27,
            f"Incomplete controls for {stem}",
        )
        print(
            stem,
            len(info["signatures"]),
            "objects, 825 walk points, nine sockets, eleven rear routes,",
            "33 arrivals, four flights, gallery, garden, oval, 16 arches and channel checked",
        )
    print(
        shared(observed),
        "identical source objects verified across both representations",
    )


def active():
    release = read(ACTIVE)
    folder = ROOT / release["folder"]
    pins = read(ROOT / "specs/study/session_inputs.json")
    for path, sha in release["files"].items():
        require(pins[path] == sha == digest(path), "Changed promotion input " + path)
    installed = "build/castle_greybox.blend"
    require(
        digest(folder / "castle_greybox.blend") == digest(installed) == pins[installed],
        "Wrong installed greybox",
    )
    check_pair(folder)


if __name__ == "__main__":
    active()
