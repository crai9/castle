"""Check current rear evidence offline and compare clean builds with the review."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from PIL import Image

from src.study.provenance import ROOT, digest, group
from src.rear import finish_review, landscape_review

PUBLIC = ROOT / "renders/rear"
MANIFEST = PUBLIC / "checkpoint.json"
STUDY = ROOT / "build/study"
STAMP = STUDY / "rear/inputs.sha256"
SEAL = STUDY / "rear/verified.json"
SCENES = [
    finish_review.SOURCE / "rear_finish.blend",
    landscape_review.OUT / "landscape.blend",
]


def read(path):
    return json.loads(path.read_text())


def inputs():
    paths = [
        p.relative_to(ROOT).as_posix()
        for folder, pattern in (
            ("src/rear", "*.py"),
            ("specs/rear", "*.json"),
            ("src/study", "*.py"),
            ("src/greybox", "*.py"),
        )
        for p in (ROOT / folder).rglob(pattern)
        if not p.name.startswith("test_")
    ]
    return group(
        [
            *paths,
            "build/castle_greybox.blend",
            "specs/masterplan.json",
            "reference/rear-winter.png",
            "src/verify/visible_faces.c",
        ]
    )


def evidence():
    files = {}
    for path in sorted((PUBLIC / "revision").glob("*")):
        if path.suffix in (".jpg", ".png", ".json"):
            files[str(path.relative_to(PUBLIC))] = digest(path)
    for module, report in [
        (finish_review, "coverage.json"),
        (landscape_review, "report.json"),
    ]:
        directory = module.PUBLIC
        path = directory / report
        checks = read(path)["checks"]
        if set(checks) != set(
            read(ROOT / "renders/study/metrics.json")["checks"]
        ) or not all(checks.values()):
            raise ValueError(f"Missing or failed gates in {path}")
        files[str(path.relative_to(PUBLIC))] = digest(path)
        expected = {f"{key}.jpg" for key in module.VIEWS}
        if expected != {p.name for p in directory.glob("*.jpg")}:
            raise ValueError(f"Unexpected or missing views in {directory}")
        for name in sorted(expected):
            path = directory / name
            rear = (3178, 1628) if module is landscape_review else (6356, 3256)
            size = {
                "A": rear,
                "B": rear,
                "above": (4280, 2148),
                "below": (1683, 935),
            }.get(path.stem, (1920, 1080))
            with Image.open(path, formats=["JPEG"]) as im:
                if im.size != size:
                    raise ValueError(f"{path} should be {size}")
                im.load()
            files[str(path.relative_to(PUBLIC))] = digest(path)
    if (
        read(PUBLIC / "landscape/report.json")["geometry"]
        != read(PUBLIC / "textured/coverage.json")["geometry"]
    ):
        raise ValueError("Material and planting geometry disagree")
    viewer = (PUBLIC / "index.html").read_text()
    linked = set(
        re.findall(
            r'(?:data-[a-z]+|href)="((?:landscape|textured|revision)/[^"]+)"', viewer
        )
    )
    if linked != set(files):
        raise ValueError(f"Rear viewer and evidence disagree: {linked ^ set(files)}")
    return {"inputs": inputs(), "files": files}


def sealed_inputs():
    if STAMP.read_text() != inputs():
        raise ValueError("Rear inputs changed since assembly")
    return {"inputs": inputs(), "scenes": [digest(scene) for scene in SCENES]}


def masks():
    # Decode before hashing so PNG compression differences do not affect the check.
    result = {}
    for key in ("A", "B", "above", "below"):
        with Image.open(STUDY / f"pass5/revision/{key}_mask.png") as mask:
            result[key] = hashlib.sha256(mask.tobytes()).hexdigest()
    return result


def compare():
    for path, report in [
        (finish_review.SOURCE / "coverage.json", "textured/coverage.json"),
        (landscape_review.OUT / "verification.json", "landscape/report.json"),
    ]:
        expected = read(PUBLIC / report)
        expected.pop("checks")
        if "objects" in expected:
            if expected.pop("objects") != read(path.parent / "parts.json"):
                raise ValueError("Material assignments changed")
        if expected != read(path):
            raise ValueError(f"Rebuilt {path.name} differs from {report}")
    if masks() != read(MANIFEST)["masks"]:
        raise ValueError("Native rear, aerial or lawn structure changed")
    if digest(landscape_review.OUT / "probes.json") != read(MANIFEST)["probes"]:
        raise ValueError("Rear foundations, joins or walk probes changed")

    print(
        "PASS rebuilt geometry, cameras, material assignments, planting totals and probes"
    )


def check():
    current = evidence()
    recorded = read(MANIFEST)
    if set(recorded.get("masks", {})) != {"A", "B", "above", "below"}:
        raise ValueError("Missing structural mask fingerprints")
    if len(recorded.get("probes", "")) != 64:
        raise ValueError("Missing probe fingerprint")
    for key in current:
        if recorded.get(key) != current[key]:
            raise ValueError(
                f"Rear {key} changed. Rebuild with make rear and inspect before make rear-review"
            )
    print("PASS rear inputs, geometry, reports and images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["check", "compare", "begin", "seal", "publish"]
    )
    action = parser.parse_args().action
    if action == "begin":
        STAMP.parent.mkdir(exist_ok=True, parents=True)
        SEAL.unlink(missing_ok=True)
        STAMP.write_text(inputs())
    elif action == "seal":
        SEAL.write_text(json.dumps(sealed_inputs()))
    elif action == "publish":
        if read(SEAL) != sealed_inputs():
            raise ValueError("Rebuild and verify the rear scenes before publishing")
        finish_review.publish()
        landscape_review.publish()
        record = evidence()
        record["masks"] = masks()
        record["probes"] = digest(landscape_review.OUT / "probes.json")
        MANIFEST.write_text(json.dumps(record, indent=2) + "\n")
    elif action == "compare":
        compare()
    else:
        check()
