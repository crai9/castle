"""Portable comparison manifests live beside their existing frame files."""

from pathlib import Path
import os
from urllib.parse import quote

from . import HOME
from .records import write, read, inside, text

IMAGES = (".png", ".jpeg", ".jpg", ".webp", ".gif", ".avif")


def comparison(work, phase, recipe, labels):
    views = []
    for view in recipe["views"]:
        name = view["name"]
        shots = []
        if view.get("reference"):
            kind = "Fitted" if "inspection" in view else "Original"
            shots.append(
                {"label": "Reference · " + kind, "path": f"reference/{name}.png"}
            )
        for side, label in labels.items():
            shots.append({"label": label, "path": f"{side}/{phase}-{name}.png"})
        if phase == "solid" and view.get("reference"):
            shots.extend(
                {"label": label + " · edges", "path": f"{side}/trace-{name}.png"}
                for side, label in labels.items()
            )
        views.append(
            {
                "name": name,
                "size": view["size"],
                "crop": view["crop"],
                "samples": view["samples"] if phase == "cycles" else 0,
                "images": shots,
            }
        )
    checks = (
        [f"{s}/checks.json" for s in ("before", "after")] if phase == "solid" else []
    )
    if phase == "solid" and recipe.get("rear_probes"):
        checks.append("protected-skyline.json")
    manifest = work / f"{phase}.review.json"
    write(
        manifest,
        {
            "schema": 1,
            "title": recipe["feature"],
            "phase": phase,
            "views": views,
            "checks": checks,
        },
    )
    return manifest


def studio_link(path, root):
    try:
        name = path.resolve().relative_to(root).as_posix()
    except ValueError:
        return str(path)
    return HOME + "#board?file=" + quote(name)


def file_from(root, path, rel, *, images=True):
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
        raise ValueError("Expected relative frame")
    name = os.path.normpath(path.parent / rel)
    local = Path(name).relative_to(root).as_posix()
    p = inside(root, local)
    if p.suffix.lower() not in (IMAGES if images else (".json", ".md", ".txt", ".csv")):
        raise ValueError("Unexpected file type")
    if not local.startswith(("build/", "reference/", "renders/")) or not p.is_file():
        raise ValueError(f"Unavailable evidence: {local}")
    return local


def board(root, path):
    data = read(path)
    if not (
        isinstance(data, dict)
        and data.get("schema") == 1
        and path.name.endswith(".review.json")
    ):
        raise ValueError("Invalid comparison manifest")
    result = dict(
        title=text(data["title"], 240),
        phase=text(data.get("phase", "study"), 32),
        views=[],
        checks=[file_from(root, path, s, images=False) for s in data.get("checks", [])],
    )
    for view in data["views"]:
        images = [
            {"label": text(im["label"], 180), "path": file_from(root, path, im["path"])}
            for im in view["images"]
        ]
        if len(images) < 2:
            raise ValueError("A comparison needs two or more images")
        result["views"].append(
            dict(
                name=text(view["name"], 160),
                images=images,
                crop=view.get("crop"),
                size=view.get("size"),
                samples=view.get("samples"),
            )
        )
    if not result["views"]:
        raise ValueError("No comparison views")
    return result


def compose(root, key, title, label, pairs):
    """Index matching existing frames without resampling, copying or claiming a review."""
    from PIL import Image
    from .library import resource
    from .records import identifier

    path = inside(root, "build/comparisons/" + identifier(key) + ".review.json")
    if len(pairs) < 2:
        raise ValueError("Select at least two frames")
    images = []
    size = None
    for caption, name in pairs:
        frame = resource(root, name)
        if frame.suffix.lower() not in IMAGES:
            raise ValueError("Select local image files")
        with Image.open(frame) as source:
            if size and size != source.size:
                raise ValueError("Match the saved frame dimensions before comparison")
            size = source.size
            source.verify()
        images.append(
            dict(label=text(caption, 180), path=os.path.relpath(frame, path.parent))
        )
    view = dict(name=text(label, 160), images=images, size=size, crop=[0, 0, *size])
    data = dict(
        schema=1, title=text(title, 240), phase="study", views=[view], checks=[]
    )
    for image in images:
        file_from(root, path, image["path"])
    write(path, data, exclusive=True)
    return path
