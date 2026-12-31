"""Read project queue records, locks and frame progress without contacting a worker."""

from collections import Counter
import os
from pathlib import Path
import re
import shutil
import time

from src import storage
from src.refinement.routing import queue_snapshot
from .records import R4, ID, inside, items, read, requests

ACTIVE = {"waiting", "queued", "sending", "retrieving", "local"}
RUNNING = {"local", "sending"}
OUTPUTS = {
    "scoring": "build/visual-score/latest.json",
    "geometry": "build/incremental/status.json",
    "archive": "build/scene-archive/status.json",
}
JOBS = "build/render-farm"
HOST = {"Metal": "mac", "MAC": "mac", "AUTO": "auto"}
FRAME = re.compile(
    r"""Saved:\s*['"].*?/(before|after(?:_\d+)?)/cycles-([^'"/]+)\.png"""
)
BATCH = re.compile(r"^Starting (\w+) \((render|cache)\)")


def alive(pid):
    if type(pid) is not int or not 0 < pid < 2**31:
        return False
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except ProcessLookupError:
        return False


def recent(path):
    """Only a bounded tail. Keep credentials and transfer output out of the browser."""
    if path.is_symlink():
        return []
    try:
        with path.open("rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 131072))
            lines = f.read().decode(errors="replace").replace("\\", "/").splitlines()
        return [
            line[:500]
            for line in lines
            if re.search(
                r"^(Starting |Completed |CYCLES |Blender |Traceback|\w+Error:)|Saved:|Rendering [0-9]|Sample \d+",
                line,
            )
        ]
    except OSError:
        return []


def clean(line):
    line = re.sub(r"(?:[A-Za-z]:)?/(?:[^\s/'\"]+/)+", "…/", line)
    return re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[host]", line)[:300]


def relative(root, path):
    try:
        name = path.relative_to(root).as_posix()
        if (
            name.startswith(("build/", "reference/", "renders/"))
            and inside(root, name).is_file()
        ):
            return name
    except (OSError, ValueError):
        pass
    return None


def details(root, job):
    work = Path(job.get("work", ""))
    if (
        not work.is_relative_to(root / "build")
        or inside(root, work.relative_to(root).as_posix()) != work
    ):
        raise ValueError("Unknown work directory")
    bundle = (
        read(work / "bundle/job.json", {}) if not (work / "bundle").is_symlink() else {}
    )
    batches = bundle.get("batches", {})
    if not batches:
        recipe = read(work / "recipe.json", {})
        batches = {k: {"recipe": recipe} for k in ("before", "after")}
    labels = job.get("labels") or {}
    out = work / "review" if bundle else work
    checkout = root
    if work.is_relative_to(root / "build/sessions"):
        checkout = (
            root / "build/sessions" / work.relative_to(root / "build/sessions").parts[0]
        )
    lines = recent(work / "worker.log")
    if not lines:
        for side in ("before", "after"):
            part = work / f"cycles-{side}.log"
            if part.is_file() and (
                job["state"] == "done" or part.stat().st_mtime >= job["created"] - 1
            ):
                lines += ["Starting " + side + " (render)", *recent(part)]
    saved, done, cached = set(), set(job.get("finished_sides", [])), set()
    current = None
    for line in lines:
        if m := FRAME.search(line):
            # Worker renders every variant in pair/after, then renames the folder.
            saved.add((current or m[1], m[2]))
        if m := BATCH.search(line):
            current = m[1]
            if m[2] == "cache":
                cached.add(current)
        if line.startswith("Completed ") and len(line.split()) > 1:
            done.add(line.split()[1])
    previews = []
    views = {}
    next_frame = None
    finished = 0
    for side, batch in batches.items():
        if not ID.fullmatch(side):
            continue
        label = labels.get(side, side.replace("_", " ").title())
        for v in batch["recipe"].get("views", []):
            name = v["name"]
            if "/" in name or "\\" in name or name.startswith("."):
                continue
            rendered = job["state"] == "done" or side in done or (side, name) in saved
            finished += int(rendered)
            view = views.setdefault(
                name,
                dict(
                    name=name,
                    samples=v["samples"],
                    size=v["size"],
                    crop=v["crop"],
                    images=[],
                ),
            )
            if "source" not in view and not view["images"]:
                ref = relative(root, out / "reference" / (name + ".png"))
                if ref:
                    view["images"].append(dict(label="Reference", path=ref))
                source = v.get("reference") or {
                    "lake26": "reference/lake.png",
                    "higher30": "reference/lake-higher.png",
                }.get(name)
                if source and source.startswith("reference/"):
                    view["source"] = relative(root, checkout / source)
            # An active worker may still be writing or fetching a file. Only the validated
            # Metal side or a fully collected job can supply local result pixels.
            ready = job["state"] == "done" or side in job.get("finished_sides", [])
            image = relative(root, out / side / f"cycles-{name}.png") if ready else None
            if image:
                view["images"].append(dict(label=label, path=image))
                previews.append(image)
            if not rendered and side == current and next_frame is None:
                next_frame = dict(
                    name=name,
                    side=label,
                    samples=v["samples"],
                    source=view.get("source"),
                    cache=side in cached,
                    size=v["size"],
                    crop=v["crop"],
                )
    board = (
        relative(root, out / "cycles.review.json")
        or relative(root, out / "cycles.html")
        if job["state"] == "done"
        else None
    )
    if job["state"] not in RUNNING:
        next_frame = None
    preview = next_frame.get("source") if next_frame else None
    return dict(
        views=list(views.values()),
        preview=preview or (previews[0] if previews else None),
        log=list(map(clean, lines[-100:])),
        board=board,
        current=next_frame,
        completed=job["frames"]
        if job["state"] == "done"
        else min(finished, job["frames"]),
    )


def jobs(root):
    folder = inside(root, JOBS)
    rows = []
    for path in [*(folder / "jobs").glob("job-*.json"), *folder.glob("wait-*.json")]:
        row = read(path)
        if (
            not isinstance(row, dict)
            or row.get("id") != path.stem
            or not ID.fullmatch(path.stem)
        ):
            continue
        if not all(
            isinstance(row.get(k), kind)
            for k, kind in (
                ("work", str),
                ("state", str),
                ("frames", int),
                ("title", str),
                ("created", (int, float)),
            )
        ):
            continue
        if row["state"] == "waiting" and not alive(row.get("pid")):
            continue
        rows.append(row)
    return sorted(rows, key=lambda row: -row["created"])


def describe(root, row, *, inspect=False):
    public = {
        k: row[k]
        for k in (
            "id",
            "title",
            "created",
            "updated",
            "state",
            "seconds",
            "frames",
            "cached",
            "recovered",
            "background",
        )
        if k in row
    }
    public["gpu"] = HOST.get(row.get("host"), "rtx")
    public["message"] = clean(str(row.get("message", "")))
    if row["state"] in RUNNING and row.get("pid") and not alive(row["pid"]):
        public["stale"] = True
    if inspect and row["state"] != "waiting":
        try:
            public.update(details(root, row))
        except (ValueError, KeyError, IndexError, AttributeError, TypeError, OSError):
            public["warning"] = "Frame evidence unavailable for this job"
    return public


def streams(root):
    work = items(root, "work")
    for p in inside(root, "build/sessions").glob("*.json"):
        entry = read(p, {})
        if (
            isinstance(entry, dict)
            and entry.get("status")
            and entry["status"] != "released"
        ):
            work.append(
                dict(
                    id="session-" + p.stem,
                    title=p.stem,
                    owner=entry.get("branch", "Worktree"),
                    state="active",
                    note=entry.get("module", ""),
                    kind="claim",
                    updated=p.stat().st_mtime,
                )
            )
    papers = []
    for p in inside(root, "build/investigations").glob("*/HANDOFF.md"):
        if p.is_symlink() or p.parent.is_symlink():
            continue
        with p.open("r", errors="replace") as f:
            title = f.readline(150).strip().lstrip("# ").strip() or p.parent.name
        papers.append(
            dict(
                title=title,
                owner=p.parent.name,
                updated=p.stat().st_mtime,
                target=p.relative_to(root).as_posix(),
            )
        )
    return sorted(work, key=lambda r: -r["updated"]), sorted(
        papers, key=lambda r: -r["updated"]
    )


def state(root, thermal="unknown"):
    now = time.time()
    work, handoffs = streams(root)
    raw = jobs(root)
    rows = [describe(root, r) for r in raw]
    snapshot = queue_snapshot(root)
    devices = []
    for code, name, engine in [
        ("rtx", "RTX 4080", "OptiX"),
        ("mac", "Apple M3 Pro", "Metal"),
    ]:
        pairs = [(job, row) for job, row in zip(raw, rows) if row["gpu"] == code]
        busy = f"{code} queue busy" in snapshot
        active = next(
            (p for p in pairs if p[1]["state"] in RUNNING and not p[1].get("stale")),
            None,
        )
        last = next((p for p in pairs if p[1]["state"] == "done"), None)
        show = active or last
        card = dict(
            id=code, name=name, engine=engine, busy=busy, active=bool(active), job=None
        )
        if show:
            detail = describe(root, show[0], inspect=True)
            card["job"] = {k: v for k, v in detail.items() if k not in ("views", "log")}
            if active:
                show[1].update(card["job"])
        if busy and code == "mac" and not active:
            marker = read(root / "build/studio/blender.json", {})
            if alive(marker.get("pid")):
                card["process"] = marker.get("script")
        devices.append(card)
    farm = root / JOBS
    try:
        beat = (farm / "heartbeat").stat().st_mtime
    except OSError:
        beat = 0
    runner = (
        "Paused"
        if (farm / "paused").exists()
        else "Running"
        if now - beat < 140
        else "No recent heartbeat"
    )
    outputs = {
        k: (root / v).stat().st_mtime
        for k, v in OUTPUTS.items()
        if (root / v).is_file()
    }
    reserved = sum(
        j.get("peak_bytes", max(1, j["frames"]) * 100_000_000)
        for j in raw
        if j["state"] in storage.PENDING
    )
    disk = shutil.disk_usage(root)
    score_runs = {
        p.parent.name: p.stat().st_mtime
        for p in (root / "build/visual-score/runs").glob("*/latest.json")
        if ID.fullmatch(p.parent.name)
        and not p.is_symlink()
        and not p.parent.is_symlink()
    }
    version = (
        (root / R4 / "compare.html").stat().st_mtime
        if (root / R4 / "compare.html").is_file()
        else 0
    )
    return dict(
        now=now,
        score_runs=score_runs,
        version=version,
        devices=devices,
        runner=runner,
        heartbeat=beat,
        thermal=thermal,
        mode=snapshot.split()[0],
        jobs=rows,
        counts=dict(Counter(r["state"] for r in rows)),
        work=work,
        handoffs=handoffs,
        notes=items(root, "notes"),
        requests=requests(root),
        outputs=outputs,
        study=(root / R4 / "compare.html").is_file(),
        disk=dict(
            free=disk.free,
            total=disk.total,
            reserved=reserved,
            warning=storage.threshold("CASTLE_WARN_GB", 60),
            reserve=storage.threshold("CASTLE_RESERVE_GB", 30),
        ),
    )
