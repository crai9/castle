"""Prepare the local viewer images and metrics from the verified, full-resolution study."""

import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

if __package__:
    from . import provenance, references
else:
    import provenance
    import references

ROOT = references.ROOT
BUILD = ROOT / "build/study/campus"
OUT = ROOT / "renders/study"
FIRST_STUDY = ("wp2", "court", "garden", "entry", "wp12", "lancets", "flyers", "bridge")
INSPECTIONS = (*FIRST_STUDY, "wp3", "wp5", "wp6", "wp7")
ARCHIVE = OUT / "previous"

# Pixel rectangles on the two locked plates. Each row uses one identical
# 5:3 crop across all three columns, with no local alignment or tone changes.
DETAILS = {
    "above": [(41, 62, 1271, 800), (1830, 442, 3090, 1198), (8, 970, 1438, 1828)],
    "below": [(1080, 0, 1680, 360), (572, 237, 1372, 717)],
}


def detail_sheet(out):
    """Compare both studies to the corresponding area of each painting."""
    pad, top = 10, 60
    width, height = 600, 360
    rows = sum(len(boxes) for boxes in DETAILS.values())
    sheet = Image.new("RGB", (3 * width + 4 * pad, top + rows * (height + pad)), "#131619")
    labels = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=26)
    for index, caption in enumerate(("Painting", "First study", "Second study")):
        x = pad + index * (width + pad)
        labels.text((x + 8, 14), caption, fill="#ead2a4", font=font)
        y = top
        for key, crops in DETAILS.items():
            source = (ROOT / f"reference/{key}.png", ARCHIVE / f"{key}.jpg", out / f"{key}.jpg")
            with Image.open(source[index]) as frame:
                for box in crops:
                    crop = frame.crop(box).convert("RGB")
                    sheet.paste(crop.resize((width, height), Image.Resampling.LANCZOS), (x, y))
                    y += height + pad
    sheet.save(BUILD / "comparisons/details.jpg", quality=95, subsampling=0)


def study_pairs(out):
    """Stack the same framed views at equal scale, with labels outside the images."""
    record = json.loads((ARCHIVE / "manifest.json").read_text())
    folder = BUILD / "comparisons"
    folder.mkdir(exist_ok=True)
    font = ImageFont.load_default(size=25)
    for filename, expected in record["images_sha256"].items():
        previous = ARCHIVE / filename
        if provenance.digest(previous) != expected:
            raise ValueError(f"First study evidence changed: {filename}")
        with Image.open(previous) as first, Image.open(out / filename) as current:
            if first.size != current.size:
                raise ValueError(f"Cannot compare different frames for {filename}")
            w, h = first.size
            width = min(w, 1920)
            height = round(h * width / w)
            band = 56
            sheet = Image.new("RGB", (width, 2 * (height + band)), "#131619")
            labels = ImageDraw.Draw(sheet)
            for index, (frame, caption) in enumerate(((first, "First study"), (current, "Second study"))):
                y = index * (height + band)
                labels.text((20, y + 14), caption, fill="#ead2a4", font=font)
                sheet.paste(frame.resize((width, height), Image.Resampling.LANCZOS), (0, y + band))
            sheet.save(folder / filename, quality=95, subsampling=0)
    return {
        "source_commit": record["source_commit"],
        "manifest_sha256": provenance.digest(ARCHIVE / "manifest.json"),
    }


def read_rgb(path, size):
    with Image.open(path, formats=["PNG"]) as im:
        if list(im.size) != size:
            raise ValueError(f"{path} has dimensions {im.size}, expected {size}")
        return im.convert("RGB")


def comparison(name, size, study):
    """Coarse colour and tone differences, including sky and vegetation.

    Keep the original camera registration and use every pixel. There is no
    per-image exposure normalization or alignment search.
    """
    ref = read_rgb(ROOT / f"reference/{name}.png", size)
    base = read_rgb(ROOT / f"renders/phase1/ref_{name}_greybox.png", size)
    result = {"size_px": size}
    for factor in (1, 16):

        def reduced(im):
            return np.asarray(im.reduce(factor), dtype="f")

        target = reduced(ref)
        baseline = float(np.abs(reduced(base) - target).mean())
        current = float(np.abs(reduced(study) - target).mean())
        result[f"mean_absolute_rgb_error_{factor}px"] = {
            "greybox": round(baseline, 3),
            "study": round(current, 3),
            "reduction_percent": round(100 * (baseline - current) / baseline, 1)
            if baseline
            else None,
        }
    return result


def prepare(out):
    spec = json.loads(references.MANIFEST.read_text())
    if references.prepare(ROOT / "reference", ROOT / "build/study/references"):
        raise ValueError("Resolve reference changes first.")
    report = json.loads((BUILD / "checks.json").read_text())
    gates = report["gates"]
    if not report["overall_pass"] or not gates.get("study_renders", {}).get("passed"):
        raise ValueError("Run the full study verification first.")
    if set(report["layers"]) != set(spec["layer_zones"]):
        raise ValueError("Rebuild the complete campus before refreshing the viewer.")
    for file, key in (
        ("build/castle_greybox.blend", "base_sha256"),
        ("specs/masterplan.json", "masterplan_sha256"),
    ):
        if provenance.digest(file) != report[key]:
            raise ValueError(f"{file} changed after verification.")
    if provenance.model(report["layers"]) != report["model_sha256"]:
        raise ValueError("Model sources changed. Run make study.")
    if provenance.verification() != report["verification_sha256"]:
        raise ValueError("Verification inputs changed. Run make verify.")
    stamp = (BUILD / "castle_study.blend").stat().st_mtime_ns
    if (BUILD / "checks.json").stat().st_mtime_ns < stamp:
        raise ValueError("Checks belong to a previous build.")
    metric = {}
    views = {key: [1920, 1080] for key in INSPECTIONS}
    for source in spec["authority"]:
        for suffix in ("", "_edges"):
            views[Path(source).stem + suffix] = spec["images"][source]["size_px"]
    for key, size in views.items():
        raw = BUILD / f"{key}.png"
        if raw.stat().st_mtime_ns < stamp:
            raise ValueError(f"Re-render {key} on the latest scene.")
        im = read_rgb(raw, size)
        if key + ".png" in spec["authority"]:
            metric[key] = comparison(key, size, im)
        im.save(out / f"{key}.jpg", quality=95, subsampling=0, optimize=True)

    mesh, route, sockets = gates["mesh"], gates["route"], gates["sockets"]
    qa = {key: value for key, value in report.items() if key != "gates"}
    qa.update(
        {
            "visual_approval": "pending",
            "first_study": study_pairs(out),
            "images_sha256": {p.name: provenance.digest(p) for p in sorted(out.glob("*.jpg"))},
            "checks": {key: gate["passed"] for key, gate in gates.items()},
            "mesh": {
                k: mesh[k]
                for k in (
                    "mesh_object_count",
                    "total_triangles",
                    "normal_failures_count",
                    "non_manifold_solid_edges_total",
                    "scale_failures_count",
                )
            },
            "waypoints": route["waypoints_checked"],
            "capsule_samples": route["samples_checked"],
            "stairs": list(route["stairs"]["details"]),
            "clear_sockets": sockets["sockets_passed"],
            "reserved_volumes": sockets["interior_volumes_count"],
            "west_approach": gates["west_approach"],
            "exterior_joins": gates["exterior_joins"],
            "meadow_roots": gates["meadow_roots"]["anchors"],
            "packed_images": gates["packed_images"]["images"],
            "method": "Mean absolute channel difference in 8-bit sRGB against each native PNG, also after averaging 16 x 16 pixel blocks. Includes sky, lighting and vegetation. This does not measure geometric accuracy.",
            "plates": metric,
        }
    )
    (out / "metrics.json").write_text(json.dumps(qa, indent=2) + "\n")
    detail_sheet(out)
    print(json.dumps(metric, indent=2))


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    # Validate all files before replacing any curated image.
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        prepare(Path(temp))
        for path in Path(temp).iterdir():
            path.replace(OUT / path.name)


if __name__ == "__main__":
    main()
