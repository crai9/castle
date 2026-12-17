"""Check current rear evidence offline and compare clean builds with the review."""

import argparse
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
    if (
        read(landscape_review.OUT / "probes.json")
        != read(PUBLIC / "revision/measurements.json")["probes"]
    ):
        raise ValueError("Rear foundations, joins or walk probes changed")


def check():
    current = evidence()
    recorded = read(MANIFEST)
    for key in current:
        if recorded.get(key) != current[key]:
            raise ValueError(
                f"Rear {key} changed. Rebuild with make rear and inspect before make rear-review"
            )
    print("PASS rear inputs, geometry, reports and images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "compare", "stamp", "publish"])
    action = parser.parse_args().action
    if action == "stamp":
        STAMP.parent.mkdir(exist_ok=True, parents=True)
        STAMP.write_text(inputs())
    elif action == "publish":
        if STAMP.read_text() != inputs():
            raise ValueError("Rear inputs changed since assembly")
        finish_review.publish()
        landscape_review.publish()
        MANIFEST.write_text(json.dumps(evidence(), indent=2) + "\n")
    elif action == "compare":
        compare()
    else:
        check()
