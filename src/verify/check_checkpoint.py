"""Check the published study without Blender, a local build cache or Git history."""

import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from PIL import Image

from src.study import provenance, review

ROOT = provenance.ROOT
GALLERY = ROOT / "renders/study"


def read(path):
    return json.loads((ROOT / path).read_text())


def expect(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: got {actual!r}, expected {expected!r}")


def links():
    for doc in [
        ROOT / "README.md",
        ROOT / "AGENTS.md",
        *(ROOT / "docs").rglob("*.md"),
        *(ROOT / "specs").rglob("*.md"),
        GALLERY / "index.html",
        ROOT / "renders/rear/index.html",
    ]:
        pattern = r'(?:href|src)="([^"]+)"' if doc.suffix == ".html" else r"!?\[[^\]]*\]\(([^)]+)\)"
        if doc == ROOT / "renders/rear/index.html":
            pattern = r'(?:href|src|data-[a-z]+)="([^"]+)"'
        for href in re.findall(pattern, doc.read_text()):
            url = urlsplit(href)
            if url.scheme or not url.path:
                continue
            path = (doc.parent / unquote(url.path)).resolve()
            if not path.is_relative_to(ROOT) or not path.is_file():
                raise ValueError(f"{doc.name} has a missing local link to {href}")


def gallery(manifest, metrics, plan):
    sizes = {f"{key}.jpg": [1920, 1080] for key in review.INSPECTIONS}
    for cam in plan["reference_cameras"]:
        source = Path(cam["reference_image"]).name
        key = Path(source).stem
        size = cam["resolution_px"]
        expect(manifest["images"][source]["size_px"], size, source)
        expect(metrics["plates"][key]["size_px"], size, key)
        sizes[f"{key}.jpg"] = sizes[f"{key}_edges.jpg"] = size

    expect({p.name for p in GALLERY.glob("*.jpg")}, set(sizes), "viewer images")
    expect(set(metrics["images_sha256"]), set(sizes), "reviewed images")
    for name, size in sizes.items():
        path = GALLERY / name
        expect(provenance.digest(path), metrics["images_sha256"][name], name)
        with Image.open(path, formats=["JPEG"]) as image:
            expect(list(image.size), size, name)
            image.load()

    # The first study is a fixed review baseline. Never replace it on make review.
    archive = GALLERY / "previous"
    record = read(archive / "manifest.json")
    expect(provenance.digest(archive / "manifest.json"),
           metrics["first_study"]["manifest_sha256"], "first study evidence")
    expect(record["source_commit"], metrics["first_study"]["source_commit"], "first study revision")
    before = record["images_sha256"]
    expected = {f"{key}.jpg" for key in (*review.FIRST_STUDY, *metrics["plates"])}
    expect(set(before), expected, "first study views")
    for name in sorted(expected):
        path = archive / name
        expect(provenance.digest(path), before[name], f"previous/{name}")
        with Image.open(path, formats=["JPEG"]) as image:
            expect(list(image.size), sizes[name], f"previous/{name}")
            image.verify()


def check():
    metrics = read("renders/study/metrics.json")
    plan = read("specs/masterplan.json")
    manifest = read("specs/study/references.json")
    expect(provenance.digest("build/castle_greybox.blend"), metrics["base_sha256"], "layout")
    expect(provenance.digest("specs/masterplan.json"), metrics["masterplan_sha256"], "masterplan")
    expect(metrics["blender"], plan["blender_version"], "Blender")
    expect(set(metrics["layers"]), set(manifest["layer_zones"]), "reviewed layers")
    expect(provenance.model(metrics["layers"]), metrics["model_sha256"], "rebuild with make study")
    expect(provenance.verification(), metrics["verification_sha256"], "rerun make verify")
    expect(metrics["overall_pass"], True, "reopened study")
    required = {
        "mesh",
        "route",
        "sockets",
        "cameras_and_phase1_renders",
        "checkpoint",
        "study_renders",
        "west_approach",
        "exterior_joins",
        "meadow_roots",
        "packed_images",
    }
    expect(set(metrics["checks"]), required, "study checks")
    for name, passed in metrics["checks"].items():
        expect(passed, True, name)
    expect(metrics["waypoints"], len(plan["playable_walkthrough_path"]), "route")
    sockets = plan["interior_sockets"]
    expect(metrics["clear_sockets"], len(sockets), "sockets")
    expect(metrics["reserved_volumes"], len({s["interior_volume_id"] for s in sockets}), "volumes")
    structures = [s["id"] for zone in plan["zones"] for s in zone["structures"]]
    expect(len(structures), len(set(structures)), "unique structure names")
    traces = read("specs/phase1/plate_traces.json")
    for zone in plan["zones"]:
        side = Path(zone["reference_owner"]).stem
        expect(manifest["authority"][side + ".png"].count(zone["id"][:3]), 1, zone["id"])
        owners = {f["structure"] for f in traces[side]["features"]}
        expect({s["id"] for s in zone["structures"]} - owners, set(), "missing plate evidence")
    links()
    gallery(manifest, metrics, plan)
    print("PASS layout, study sources, recorded checks, image hashes, dimensions and review links")


if __name__ == "__main__":
    check()
