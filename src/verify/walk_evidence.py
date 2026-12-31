"""Check recorded walk and circulation measurements without claiming a new geometry audit."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from src.study import provenance
from src.verify.health import ROOT, require

STAIRS = {"STR_CourtyardStairs", "STR_GrandStaircase", "STR_SunkenLawnLeftSteps"}
FLIGHTS = {"vestibule": 635, "stairs": 600, "low": 1430, "courtSteps": 45}


def read(path):
    return json.loads(path.read_bytes())


def walk(plan, gates):
    points = plan["playable_walkthrough_path"]
    path = gates["route"]
    spacing = path["step_spacing_m"]
    require(spacing == 0.5, "Unexpected sampling interval")
    samples = 1 + sum(math.ceil(math.dist(a["xyz"], b["xyz"]) / spacing)
                      for a, b in zip(points, points[1:]))
    require(path["passed"] is True and samples == path["samples_checked"] == 825, "Incomplete route")
    require(len(points) == path["waypoints_checked"] == 27, "Incorrect waypoint count")
    rows = path["waypoint_ground_alignment"]
    require([r["waypoint"] for r in rows] == [p["label"] for p in points], "Wrong waypoint order")
    for row, point in zip(rows, points):
        require(row["expected_z"] == point["xyz"][2] and abs(row["actual_z"] - row["expected_z"]) <= .6,
                f"Incorrect ground level at {point['label']}")
    require(path["waypoint_z_warnings"] == [], "Waypoint height warnings")
    for key in ("ground_gaps", "cliff_jumps", "slope_violations", "headroom_violations", "lateral_violations"):
        require(path[key + "_count"] == 0 and path[key] == [], f"Walk failures in {key}")

    limits = plan["playable_metrics_ue"]
    stairs = path["stairs"]
    require(stairs["passed"] is True and set(stairs["details"]) == STAIRS, "Incomplete stair checks")
    for name, s in stairs["details"].items():
        require(all(s[key] is True for key in ("passed", "riser_ok", "tread_ok", "total_rise_ok")) and
                0 < s["max_riser_m"] <= limits["max_stair_riser_m"] and
                s["min_tread_m"] >= limits["min_stair_tread_m"], f"Stair failure at {name}")

    sockets = gates["sockets"]
    expected = {s["id"] for s in plan["interior_sockets"]}
    actual = [s["id"] for s in sockets["sockets"] if s["passed"] is True]
    require(sockets["passed"] is True and sockets["sockets_passed"] == sockets["sockets_checked"] == 9 and
            len(actual) == len(sockets["sockets"]) == 9 and set(actual) == expected, "Incomplete socket checks")
    require(sockets["interior_volumes_collection_present"] is True and sockets["interior_volumes_count"] == 7,
            "Missing interior reserves")


def saved_walk(root):
    if (root / "specs/study/structure_release.json").exists():
        from src.structure.release import active

        active()
        return
    report = read(root / "build/study/rear/checks.json")
    pins = read(root / "specs/study/session_inputs.json")
    for name, key in (("specs/masterplan.json", "masterplan_sha256"), ("build/castle_greybox.blend", "base_sha256")):
        with (root / name).open("rb") as stream:
            require(report[key] == pins[name] == hashlib.file_digest(stream, "sha256").hexdigest(),
                    f"Wrong saved walk input {name}")
    require(provenance.model(report["layers"]) == report["model_sha256"], "Model sources changed since capture")
    if provenance.verification() != report["verification_sha256"]:
        print("WARNING verification inputs changed since capture. This checks the recorded walk only.")
    gates = report["gates"]
    walk(read(root / "specs/masterplan.json"), gates)
    require(gates["west_approach"]["passed"] is True and gates["exterior_joins"]["passed"] is True,
            "Hall approach or exterior join failed")
    print("PASS recorded lawn walk, 825 samples, 3 stairs, 9 sockets and 7 interior reserves")


def circulation(gates, survey):
    volume = gates["stair_volume"]
    require(volume["triangles"] == 0 and volume["hits"] == [], "Stair reserve obstructed")
    flights = gates["stair_flights"]
    require(flights.keys() == FLIGHTS.keys(), "Incomplete stair routes")
    for name, n in FLIGHTS.items():
        f = flights[name]
        require(f["issues"] == f["blocked"] == [] and f["min_head"] >= 2.18 and
                0 <= f["vertical_error"] <= .003 and sum(f["bearing"].values()) == f["samples"] == n and
                f["crossing_tests"] == 6 * (n - 5), f"Failure or incomplete stair sampling on {name}")
    paths = gates["passages"]
    require(len(paths) == 33 and sum(a["samples"] for a in paths.values()) == 12048, "Incomplete passages")
    for name, p in paths.items():
        require(p["samples"] > 0 and p["misses"] == p["headroom"] == p["centre_obstacles"] == [] and
                0 <= p["max_abs_dz"] < .01, f"Failure in passage {name}")
    path = survey["path"]
    require(path["samples"] == 14100 and path["headroom_m"] >= 2.6 and
            0 <= path["max_step_m"] < .004, "Gallery support or headroom")
    for key, width, count in (("portal", 1.56, 2819), ("body", 3., 2160)):
        sweep = path[key]
        require(sweep["blocked"] == {} and sweep["swept_prisms"] == count and
                sweep["clearance_m"] >= 2.6 and sweep["full_width_m"] >= width, f"Gallery {key} sweep")


def court_steps(raw, edits, points):
    # Eight tread centres use corrected Q spacing. The last point is on the landing.
    key = "R3_EastGable_Stooping"
    require(raw["signature"][key] == edits["unchanged"][key], "Corrected Q court stair has changed")
    expected = [153.23 - (7.5 - k) * .266 for k in range(8)] + [153.302]
    require(len(points) == len(expected) and all(abs(p[1] - y) < .0002 for p, y in zip(points, expected)),
            "Court stair samples do not match the corrected Q treads and landing")


def reconstruction(root, folder):
    """Frozen R4 regression. Check the corrected Q record and both Z and Z2 models."""
    plan = read(root / "specs/masterplan.json")
    sources = {v["copy"]: v["sha"] for v in read(folder / "inputs/sources.json").values()}
    original = read(folder / "Qchecked/candidate-edits.json")
    require(original["sha256"] == sources["Q/candidate.blend"] and original["edits"] == [], "Wrong Q")
    q = read(folder / "Qchecked/after/checks.json")
    walk(plan, q)
    require(q["joins"]["passed"] is True, "Q joins failed")
    for variant in ("Z", "Z2"):
        d = folder / variant
        for stem, survey in (("candidate", "after/assay.json"), ("layout", "layout-joins.json")):
            edits = read(d / f"{stem}-edits.json")
            raw = read(folder / f"measure/raw-{stem}.json")
            require(edits["source"] == raw["scene"] == sources[f"Q/{stem}.blend"],
                    f"{variant} {stem} has the wrong Q source")
            court_steps(raw, edits, read(d / "stairs19.json")["courtSteps"]["points"])
            gates = read(d / f"{stem}-checks.json")
            if stem == "candidate":
                require(gates["joins"]["passed"] is True, f"{variant} joins failed")
            walk(plan, gates)
            circulation(gates, read(d / survey))
            print(f"PASS {variant} {stem} recorded walk, 4 stair routes, 33 passages and gallery")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reconstruction", type=Path, help="Directory containing the R4 measurements")
    args = parser.parse_args()
    try:
        if args.reconstruction:
            reconstruction(ROOT, args.reconstruction)
        else:
            saved_walk(ROOT)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        raise SystemExit(f"Recorded walk check failed. {exc}") from None
