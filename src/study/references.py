"""Prepare read-only reference briefs with host Python and Pillow.

Run `make refs` after adding PNGs. Review new or
changed sources before editing specs/study/references.json. Keys are relative
to reference/. Route values are source pixel boxes [left, top, right, bottom),
or null for the full image. An unregistered detail needs only its parent
plate and routes in addition to the fingerprint. Its grid stays in local
pixels. Registered details supply native_bbox on that plate and optionally
[x0, y0, sx, sy] for a subpixel fit, as in specs/phase1/garden_pass.json.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "specs/study/references.json"


def scan(folder):
    """Record bytes and dimensions even for sources not yet assigned to a layer."""
    files = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".png":
            continue
        row = files[path.relative_to(folder).as_posix()] = {}
        try:
            with path.open("rb") as stream:
                row["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
            with Image.open(path, formats=["PNG"]) as image:
                row["size_px"] = list(image.size)
                image.verify()
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
            row["error"] = str(error)
    return files


def valid_box(box, size):
    left, top, right, bottom = box
    return 0 <= left < right <= size[0] and 0 <= top < bottom <= size[1]


def registration(key, entry, parent):
    if key == entry["plate"]:
        return (0, 0, 1, 1)
    if "native_bbox" not in entry:
        if "plate_xy_scale" in entry:
            raise ValueError(f"{key} needs a native_bbox for its registration")
        return None
    box = entry["native_bbox"]
    if not valid_box(box, parent["size_px"]):
        raise ValueError(f"{key} has a crop outside its plate")
    lft, top, right, bottom = box
    w, h = entry["size_px"]
    fit = entry.get("plate_xy_scale", (lft, top, (right - lft) / w, (bottom - top) / h))
    if native_bounds((0, 0, w, h), fit) != box:
        raise ValueError(f"{key} registration and native_bbox disagree")
    return fit


def native_bounds(box, fit):
    x, y, sx, sy = fit
    # Suppress roundoff at integer edges when a box is mapped back to its
    # own bounds via a fractional pixel ratio.
    return [
        math.floor(round(x + sx * box[0], 8)),
        math.floor(round(y + sy * box[1], 8)),
        math.ceil(round(x + sx * box[2], 8)),
        math.ceil(round(y + sy * box[3], 8)),
    ]


def grid(source, box, fit, output):
    """Draw plate coordinates on the original pixels without resampling."""
    x, y, sx, sy = fit or (0, 0, 1, 1)
    image = source.crop(box).convert("RGB")
    w, h = image.size
    draw = ImageDraw.Draw(image, "RGBA")
    font = ImageFont.load_default(size=14)
    # Allow at least 45 source pixels for each numeric label.
    step = 50 * math.ceil(max(sx, sy) * 45 / 50)
    if w > 1800:
        step = max(step, 100)
    for axis, (origin, scale, count) in enumerate(((x, sx, w), (y, sy, h))):
        start = origin + scale * box[axis]
        for i in range(math.ceil(start / step), math.ceil((start + scale * count) / step)):
            p = round((i * step - start) / scale)
            draw.line(
                (0, p, w, p) if axis else (p, 0, p, h),
                (255, 213, 36, 110) if axis else (0, 245, 255, 112),
            )
            if 16 < p < count - (16 if axis else 38):
                draw.text(
                    (3, p + 2) if axis else (p + 2, 3),
                    str(i * step),
                    font=font,
                    fill="white",
                    stroke_width=2,
                    stroke_fill="black",
                )
    image.save(output, quality=92, subsampling=0)


def local_scope(spec, files, out, complete):
    """Require a local group when installed, previously verified here, or explicitly requested."""
    groups = spec.get("local_groups", {})
    marker = out / "verified-local.json"
    prior = set(json.loads(marker.read_text())) if marker.exists() else set()
    if prior - groups.keys():
        raise ValueError(f"Removed local reference group in {MANIFEST}: {sorted(prior - groups.keys())}")
    members, active, absent = set(), set(), []
    for name, items in groups.items():
        if not isinstance(items, list) or not items or len(items) != len(set(items)):
            raise ValueError(f"Empty or duplicate local references in {name}")
        names = set(items)
        if (not names <= spec["images"].keys() or members & names
                or names & spec["authority"].keys()
                or any(spec["images"][k]["plate"] in names for k in spec["images"])):
            raise ValueError(f"Invalid local reference group {name}")
        members.update(names)
        if complete or name in prior or names & files.keys():
            active.add(name)
        else:
            absent.extend(items)
    return marker, sorted(active), sorted(absent)


def prepare(folder, out, *, complete=False):
    spec = json.loads(MANIFEST.read_text())
    expected = spec["images"]
    files = scan(folder)
    marker, active, absent = local_scope(spec, files, out, complete)
    if absent:
        print("Local originals unavailable in this checkout:", ", ".join(absent))
    queues = {name: [] for name in spec["layer_zones"]}
    if any(not name.isidentifier() or name == "report" for name in queues):
        raise ValueError("Use module names for the layer queues")
    issues = {
        "unassigned": sorted(files.keys() - expected.keys()),
        "missing": sorted(expected.keys() - files.keys() - set(absent)),
        "changed": sorted(
            k
            for k in files.keys() & expected.keys()
            if any(files[k].get(f) != expected[k][f] for f in ("size_px", "sha256"))
        ),
        "unreadable": sorted(k for k in files if "error" in files[k]),
        "blocked": [],
    }
    rejected = set(absent) | {key for keys in issues.values() for key in keys}
    (out / "grids").mkdir(parents=True, exist_ok=True)
    for key, entry in sorted(expected.items()):
        if key in rejected:
            continue
        plate = entry["plate"]
        if plate not in spec["authority"] or plate not in expected or expected[plate]["plate"] != plate:
            raise ValueError(f"Invalid parent plate for {key}")
        if plate in rejected:
            issues["blocked"].append(key)
            continue
        if not entry["routes"] or not entry["routes"].keys() <= queues.keys():
            raise ValueError(f"Missing or unknown layer assignment for {key}")
        fit = registration(key, entry, expected[plate])
        shared = {}
        with Image.open(folder / key) as source:
            for name, area in entry["routes"].items():
                box = (0, 0, *source.size) if area is None else tuple(area)
                if not valid_box(box, source.size):
                    raise ValueError(f"Invalid {name} region on {key}")
                if box not in shared:
                    digest = hashlib.sha256(
                        str((key, box, fit, files[key]["sha256"])).encode()
                    ).hexdigest()
                    shared[box] = f"grids/{digest[:16]}.jpg"
                    grid(source, box, fit, out / shared[box])
                zones = [z for z in spec["authority"][plate] if z in spec["layer_zones"][name]]
                queues[name].append(
                    {
                        "source": key,
                        **files[key],
                        "plate": plate,
                        "role": "detail" if key != plate else "primary" if zones else "cross-check",
                        "authoritative_zones": zones,
                        "source_box": box,
                        "grid": shared[box],
                        "grid_coordinates": plate if fit else key,
                        **({"inspection_camera_id": entry["inspection_camera"]["id"]}
                           if "inspection_camera" in entry else {}),
                        "plate_xy_scale": fit,
                        "native_bbox": native_bounds(box, fit) if fit else None,
                    }
                )
    # New and changed PNGs need a first look before assignment. Supply
    # local pixel grids even when their parent and registration are unknown.
    inbox = {}
    for key in issues["unassigned"] + issues["changed"] + issues["blocked"]:
        if key in issues["unreadable"]:
            continue
        row = files[key]
        preview = f"grids/inbox_{row['sha256'][:16]}.jpg"
        with Image.open(folder / key) as image:
            grid(image, (0, 0, *image.size), None, out / preview)
        inbox[key] = {"local_grid": preview, "previous_routes": expected.get(key, {}).get("routes", {})}
    report = {"files": files, **issues, "inbox": inbox, "local_groups": active, "unavailable_local": absent}
    for name, data in {**queues, "report": report}.items():
        (out / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")
    for status, keys in issues.items():
        for key in keys:
            print(status, key)
    if active and not any(issues.values()):
        import tempfile

        with tempfile.NamedTemporaryFile("w", dir=out, delete=False) as staged:
            staged.write(json.dumps(active) + "\n")
        Path(staged.name).replace(marker)
    print(f"{len(files)} PNGs, {sum(map(len, queues.values()))} reviewed routes in {out}")
    return int(any(issues.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-dir", type=Path, default=ROOT / "reference")
    parser.add_argument("--output", type=Path, default=ROOT / "build/study/references")
    parser.add_argument("--complete", action="store_true", help="Require every local original, including inspection plates")
    args = parser.parse_args()
    raise SystemExit(prepare(args.reference_dir, args.output, complete=args.complete))
