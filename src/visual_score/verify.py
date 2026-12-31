"""Audit a full local scorecard against the frozen study and independent measurements."""
import argparse
from collections import defaultdict
import math
import sys

from .evidence import BASE, FROZEN, OUTPUT, ROOT, inputs, read, rows, sha
from .runner import geometry, slug


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit_rows(report, cameras):
    """Check source, camera, coverage and comparable deltas before testing values."""
    models = set(report["candidates"])
    require(report["schema"] == 1 and report["baseline"] == "Q" and models >= set(FROZEN),
            "Expected all original candidates and Q as the numerical control")
    require(len(report["views"]) == len(cameras) == 30 and report["references"] == 14,
            "Expected all 28 comparison frames and both radial experiments")
    index = {}
    for view in report["views"]:
        key = view["id"]
        cam = cameras[key]
        source = f"reference/{cam.source}" if key != "reverse" else None
        require(view["size"] == list(cam.size) and view["source"] == source
                and view["camera"] == cam.role and view["metrics"], f"Camera mismatch in {key}")
        for row in view["metrics"]:
            name = key, row["id"]
            require(name not in index and row["expected"] > 0, f"Duplicate or empty row {name}")
            require(row["evidence"] in ("annotation", "control", "proxy"), f"Bad evidence {name}")
            if key == "reverse":
                require(row["evidence"] == "control", "Winter B lacks a photograph")
            index[name] = row
            for field in ("values", "delta", "counts", "worst"):
                require(set(row[field]) == models, f"Missing {field} in {name}")
            for k, value in row["values"].items():
                n = row["counts"][k]
                diff = row["delta"][k]
                require(0 <= n <= row["expected"] and (value is None) == (n == 0), f"Coverage {name} {k}")
                if value is not None:
                    require(math.isfinite(value) and value >= 0 and (row["unit"] != "%" or value <= 100),
                            f"Error out of range {name} {k}")
                if diff is not None:
                    q = row["values"]["Q"]
                    require(n and q is not None and n == row["counts"]["Q"]
                            and math.isclose(diff, value - q, abs_tol=.0001), f"Delta {name} {k}")
    require({k for k, _ in index} == set(cameras), "Missing cameras")
    return index


def crosscheck(index):
    """The scorer never reads the expected errors or saved candidate pixels used here."""
    checks = 0
    access = ROOT / "build/investigations/access-geometry-r4"
    sites = read(access / "final-context.json")["models"]

    def match(model, view, key, expected, tolerance=.0001):
        nonlocal checks
        actual = index[view, key]["values"][model]
        require(actual is not None and math.isclose(actual, expected, abs_tol=tolerance, rel_tol=0),
                f"{model} {view} {key} measured {actual}, expected {expected}")
        checks += 1

    for model in FROZEN:
        label = "q" if model == "Q" else model
        satellite = read(access / f"final-{label}.json")["views"]
        for key, data in satellite.items():
            if "source" in data:
                match(model, key, "sky", data["source"]["all_visible_on_source_sky"], 0)
    for model, study in sites.items():
        for view, key, interval in (("winter", "winter", "3880-4129"), ("autumn", "east", "795-865"),
                                    ("autumn", "hall", "150-355"), ("level", "east", "795-865"),
                                    ("level", "hall", "150-355")):
            match(model, view, key, study["profile"][view][interval]["all"]["mae"])
        for view in ("winter", "reverse"):
            # In the three R4 studies the clock did not move and only lost pixels.
            q = sites["Q"]["clock"][view]["visible"]
            match(model, view, "clock", 100 * (1 - study["clock"][view]["visible"] / q))

    profiles = defaultdict(list)
    for line in rows(BASE / "evidence/ridge-lines.csv"):
        if line["mode"] == "native":
            key = line["strip"] if line["strip"] in ("neck", "east_haze", "arch") else "ridge"
            profiles[line["view"], key].append(abs(float(line["source"]) - float(line["trial"])))
    lens = read(BASE / "measure/lens-roof.json")
    for model in ("Z", "Z2"):
        for (view, key), samples in profiles.items():
            match(model, view, key, sum(samples) / len(samples))
        for camera, radial in (("ivyring", "lensfar"), ("ivynear", "lensnear")):
            match(model, camera, "pots", lens[camera]["rectilinear"]["rmse_px"], .002)
            match(model, radial, "pots", lens[camera]["radial"]["rmse_px"], .002)
        lawn = read(BASE / model / "after/assay.json")["projections"]["below"]
        match(model, "below", "lawn", sum(lawn["J"]["lost_sky"].values()))
        match(model, "below", "bridge", 1850 - lawn["bridge_clear"])
        garden = read(BASE / f"measure/garden-{model}.json")["False"]["seat"]["part"]
        match(model, "above", "garden", 100 * (1 - garden["GA"] / sum(garden.values())))
    return checks


def verify(run=None, against=None):
    def report_for(name):
        folder = OUTPUT / "runs" / slug(name) if name else OUTPUT
        data = read(folder / "latest.json")
        require(data["run"] == name, "Mismatched scorecard name")
        return data

    report = report_for(run)
    cameras, controls = inputs()
    require(report["controls"].items() >= controls.items(), "Missing survey pins")
    for path, digest in report["controls"].items():
        local = (ROOT / path).resolve()
        require(local.is_relative_to(ROOT) and sha(local) == digest, f"Changed input {path}")
    for label in report["candidates"]:
        record = report["provenance"][label]
        file = (ROOT / record["path"]).resolve()
        require(file.is_relative_to(ROOT / "build"), f"Unexpected model {label}")
        _, current = geometry(slug(label), record["mode"], file)
        require(record.items() >= current.items(), f"Changed model {label}")
    index = audit_rows(report, cameras)
    checks = crosscheck(index)
    if against:
        second = report_for(against)
        require(report["views"] == second["views"] and report["candidates"] == second["candidates"],
                "Different results between replay and packet")
        for model, item in report["provenance"].items():
            expected = second["provenance"][model]
            require(item["geometry_sha256"] == expected["geometry_sha256"] and
                    item["atlas_sha256"] == expected["atlas_sha256"], f"Different geometry for {model}")
    print(f"Verified {len(index)} rows, {len(report['candidates'])} candidates and {checks} saved measurements"
          + (f" against {against}" if against else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", help="Audit a named full scorecard")
    parser.add_argument("--against", help="Also require identical results in another named full scorecard")
    try:
        options = parser.parse_args()
        verify(options.run, options.against)
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        print(f"Verification stopped: {error}", file=sys.stderr)
        raise SystemExit(1)
