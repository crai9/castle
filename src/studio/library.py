"""Index existing reviews without rewriting a byte of frozen evidence."""

from html import unescape
import json
import os
from pathlib import Path
import re

from .boards import IMAGES, file_from
from .records import R4, inside, read

TITLE = re.compile(r"<(title|h1)\b[^>]*>(.*?)</\1>", re.S | re.I)
HEROES = (
    "wide",
    "ivyring",
    "winter",
    "lake26",
    "autumn",
    "above",
    "ivynear",
    "higher30",
    "close",
    "below",
    "up",
)
BLOCKED = {
    "preview-profile",
    "node_modules",
    "__pycache__",
    "venv",
    "site-packages",
    "provenance",
    "studio",
    "render-farm",
    "maintenance",
}
DOCS = {".md", ".txt", ".json", ".csv", ".py", ".pdf", ".blend", ".blend1"}
WEB = {*IMAGES, ".css", ".js", ".svg", ".woff", ".woff2", ".html"}
TITLES = {
    R4 + "review.html": "High Lantern · Z and Z2",
    R4 + "compare.html": "Reference comparisons",
    R4 + "index.html": "Building atlas",
    R4 + "directory.html": "Building directory",
    R4 + "decisions/index.html": "Research decisions",
    "build/lake/recon3/index.html": "Reconstruction 03",
}


def resource(root, name, *, document=False):
    """Bound the HTTP surface to study evidence. Never serve the project tree."""
    p = inside(root, name)
    parts = name.casefold().split("/")
    if document and name == "build/maintenance/20261229/RESULTS.md" and p.is_file():
        return p
    if any(t in BLOCKED for t in parts) or parts[0] not in {
        "renders",
        "reference",
        "build",
        "docs",
        "studies",
    }:
        raise ValueError("Not review evidence")
    if p.name.lower() in ("worker.json", "runner.plist"):
        raise ValueError("Private workspace data")
    if p.suffix.lower() not in (DOCS if document else WEB):
        raise ValueError("Unsupported evidence")
    if p.suffix.lower() == ".json" and (
        p.name.lower() in ("job.json", "recipe.json") or "bundle" in parts
    ):
        raise ValueError("Internal job data")
    if not p.is_file():
        raise FileNotFoundError(name)
    return p


def library_entry(p, root):
    name = p.relative_to(root).as_posix()
    mtime = p.stat().st_mtime
    if name.endswith(".review.json"):
        data = read(p, {})
        if not isinstance(data, dict) or data.get("schema") != 1:
            return None
        return dict(
            title=str(data.get("title", p.parent.name)),
            path=name,
            updated=mtime,
            category="Comparisons",
            type=str(data.get("phase", "review")),
        )
    with p.open("rb") as f:
        chunk = f.read(16384).decode(errors="replace")
    match = TITLE.search(chunk)
    title = unescape(re.sub("<[^>]*>", " ", match[2])).strip() if match else ""
    title = TITLES.get(name, title)
    parts = name.split("/")
    snap = (
        parts[1] in ("archive", "archives", "maintenance")
        or "logs" in parts
        or "inputs" in parts
        or "versions" in parts
        or p.stem.startswith(
            ("mobile", "test", "template", "content", "body", "index-prelabels")
        )
    )
    group = "Buildings"
    if snap:
        group = "Snapshots"
    elif name.startswith(R4):
        group = "Current study"
    elif "/lake/" in name:
        group = "Reconstruction" if "/recon" in name else "Lake studies"
    elif "/lake-reviews/" in name or "/refinements/" in name:
        group = "Renders" if p.stem == "cycles" else "Comparisons"
    elif "/investigations/" in name:
        group = "Research"
    elif name.startswith("renders/"):
        group = "Published"
    if title.lower().startswith("castle refinement") or p.name in (
        "cycles.html",
        "solid.html",
    ):
        heading = re.search(r"<h1[^>]*>(.*?)</h1>", chunk, re.S | re.I)
        if heading:
            title = unescape(re.sub("<[^>]*>", " ", heading[1]))
    return dict(
        path=name,
        updated=mtime,
        category=group,
        type="page",
        title=" ".join(title.split())[:180] or f"{p.parent.name} · {p.stem}",
    )


def library(root):
    pages = []
    for base in ("build", "renders"):
        for directory, dirs, names in os.walk(root / base, followlinks=False):
            dirs[:] = [
                d for d in dirs if not d.startswith(".") and d.casefold() not in BLOCKED
            ]
            for name in names:
                if not name.endswith((".html", ".review.json")) or name.startswith("."):
                    continue
                p = Path(directory) / name
                if p.is_symlink():
                    continue
                try:
                    row = library_entry(p, root)
                except (ValueError, OSError):
                    continue
                if row:
                    pages.append(row)
    return sorted(pages, key=lambda row: -row["updated"])


def comparison_frames(root):
    # Parse the current data record only. Never execute viewer scripts on the host.
    page = root / R4 / "compare.html"
    if not page.is_file():
        return {}
    deck, _ = json.JSONDecoder().raw_decode(
        page.read_text().split("const DB=", 1)[1].lstrip()
    )
    return deck["frames"]


def cameras(root):
    """Search all available fits, including cycles-only crops and unpaired controls."""
    choices = []
    for key, frame in comparison_frames(root).items():
        models = frame["models"]
        model = next((m for m in ("Z2", "Z", "Q", "J", *models) if models.get(m)), None)
        if not model:
            continue
        style = next(
            (
                name
                for name in ("cycles", "solid", "grey", "canopy")
                if models[model].get(name)
            ),
            None,
        )
        if style:
            choices.append(
                dict(
                    id=key,
                    title=re.sub(r"^\d+\s+", "", frame["title"]),
                    model=model,
                    style=style,
                    camera=frame["type"],
                    paired=bool(frame.get("ref")),
                )
            )
    return choices


def feature_views(root):
    page = root / R4 / "compare.html"
    frames = comparison_frames(root)
    cards = []
    for name in HEROES:
        frame = frames.get(name)
        if not frame or not frame.get("ref"):
            continue
        try:
            card = dict(
                id=name,
                title=re.sub(r"^\d+\s+", "", frame["title"]),
                camera=frame["type"],
                lens=frame["pose"][6],
                thumb=file_from(root, page, frame["thumb"]),
                ref=file_from(root, page, frame["ref"][0]),
                size=frame["ref"][1:3],
                models={},
            )
            # Keep 100 MB plates for the full viewer and leave the overview responsive.
            card["preview"] = (
                card["ref"]
                if (root / card["ref"]).stat().st_size <= 16_000_000
                else card["thumb"]
            )
            for key in ("Z2", "Z", "Q", "J"):
                model = frame["models"].get(key, {})
                card["models"][key] = {
                    style: file_from(root, page, model[style][0])
                    for style in ("cycles", "solid", "grey", "canopy")
                    if model.get(style)
                }
            cards.append(card)
        except (KeyError, ValueError, OSError):
            continue
    return cards


def document(root, name):
    path = resource(root, name, document=True)
    data = dict(
        name=path.name, path=name, bytes=path.stat().st_size, absolute=str(path)
    )
    if path.suffix in (".blend", ".blend1", ".pdf"):
        if path.suffix == ".pdf":
            preview = path.with_suffix(".png")
            if preview.is_file() and not preview.is_symlink():
                data["preview"] = preview.relative_to(root).as_posix()
        return data
    with path.open("rb") as stream:
        data["text"] = stream.read(500000).decode(errors="replace")
    data["truncated"] = data["bytes"] > 500000
    return data


def buildings(root):
    path = root / R4 / "registry.js"
    if not path.is_file():
        return []
    # Parse only the serialized atlas. Prefer the drawing with the largest visible area.
    data = json.JSONDecoder().raw_decode(
        path.read_text().split("window.Landmarks=", 1)[1]
    )[0]
    models = data["models"]
    result = []
    for key, row in data["index"].items():
        # Prefer the working Z2 model, then earlier models where retired landmarks still exist.
        preferred = dict.fromkeys(("Z2", "Z", "Q", "J", *models))
        model, view, area = "Z2", "court", 0
        for label in preferred:
            batches = models.get(label, {}).get("solid", {}).get("frames", {})
            for frame, props in batches.items():
                anchor = props.get("anchors", {}).get(key)
                if anchor and anchor[2] > area:
                    model, view, area = label, frame, anchor[2]
            if area:
                break
        result.append(
            dict(
                code=key,
                title=row["title"],
                group=row["group"],
                view=view,
                model=model,
                visible=area > 0,
            )
        )
    return result
