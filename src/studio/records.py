"""Small local records. Acknowledgement never authorises a model change."""

import json
import os
from pathlib import Path
import re
import time
from uuid import uuid4

ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}")
STATES = ("active", "waiting", "blocked", "ready", "done")
R4 = "build/lake/recon4/"
MAIN_REVIEW = dict(
    id="lantern-sites",
    title="High Lantern placement",
    owner="Study 04",
    note="Compare the winter and eastern sites against the rear court, autumn inlet and lake.",
    target=R4 + "review.html",
    state="ready",
)


def read(path, default=None, *, limit=4_000_000):
    try:
        if not path.is_symlink() and path.stat().st_size <= limit:
            return json.loads(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        pass
    return default


def write(path, item, *, exclusive=False):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    try:
        with temp.open("x") as f:
            json.dump(item, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")
        os.chmod(temp, 0o600)
        if exclusive:
            os.link(temp, path)
        else:
            os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def text(value, limit, *, required=True):
    if (
        not isinstance(value, str)
        or len(value) > limit
        or (required and not value.strip())
    ):
        raise ValueError("Invalid or missing text")
    return value.strip()


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Use a short alphanumeric ID with hyphens or underscores")
    return value


def inside(root, name):
    """Only ordinary descendants, without symlinks, traversal or hidden components."""
    if (
        not isinstance(name, str)
        or not name
        or len(name) > 1800
        or any(c in name for c in "\0\\\r\n")
    ):
        raise ValueError("Invalid project path")
    bits = name.split("/")
    if any(not x or x.startswith(".") or ":" in x for x in bits):
        raise ValueError("Invalid path component")
    p = root.joinpath(*bits)
    if p.resolve() != p:
        raise ValueError("Linked path outside this project")
    return p


def files(root, group):
    directory = inside(root, "build/studio/" + group)
    return sorted(directory.glob("*.json"))


def items(root, group):
    result = []
    for path in files(root, group):
        item = read(path)
        if (
            isinstance(item, dict)
            and item.get("id") == path.stem
            and ID.fullmatch(path.stem)
            and isinstance(item.get("updated"), (float, int))
        ):
            result.append(item)
    return sorted(result, key=lambda x: -x["updated"])


def report(root, group, key, *, title="", owner="", note="", target="", state=""):
    if group not in ("work", "requests"):
        raise ValueError("Unknown stream")
    path = inside(root, f"build/studio/{group}/{identifier(key)}.json")
    item = read(path) or {
        "id": key,
        "state": "ready" if group == "requests" else "active",
        "owner": "Integrator",
        "created": time.time(),
    }
    if state and state not in STATES:
        raise ValueError("Unknown state")
    if target:
        from .library import resource

        name = target.split("#", 1)[0]
        try:
            resource(
                root,
                name,
                document=Path(name).suffix.lower()
                not in (".html", ".png", ".jpeg", ".jpg", ".webp", ".avif", ".gif"),
            )
        except FileNotFoundError as exc:
            raise ValueError("Select an existing project file") from exc
        if group == "requests" and not (
            target.split("#")[0].endswith((".html", ".review.json"))
        ):
            raise ValueError("A request needs an HTML review or a Studio comparison")
    for field, value, limit in (
        ("owner", owner, 80),
        ("title", title, 120),
        ("note", note, 1200),
        ("target", target, 1800),
        ("state", state, 15),
    ):
        if value:
            item[field] = text(value, limit)
    if not item.get("title") or (group == "requests" and not item.get("target")):
        raise ValueError("Supply a title and, for feedback, a target")
    item["updated"] = time.time()
    write(path, item)
    return item


def requests(root):
    custom = items(root, "requests")
    p = root / MAIN_REVIEW["target"]
    if p.is_file() and not any(r["id"] == MAIN_REVIEW["id"] for r in custom):
        custom.append(dict(MAIN_REVIEW, updated=p.stat().st_mtime))
    seen = {r["id"]: r for r in items(root, "seen")}
    return [
        dict(r, seen=seen.get(r["id"], {}).get("updated", 0) >= r["updated"])
        for r in custom
        if r.get("state") != "done"
    ]


def feedback(root, message):
    """The only browser writes are new notes and reversible status changes."""
    action = message.get("action")
    if action == "seen":
        key = identifier(message.get("id"))
        if not isinstance(message.get("seen"), bool) or not any(
            r["id"] == key for r in requests(root)
        ):
            raise ValueError("Missing request")
        record = dict(id=key, updated=time.time() if message.get("seen") is True else 0)
        write(inside(root, f"build/studio/seen/{key}.json"), record)
        return record
    if action == "note":
        route = text(message.get("route"), 2400)
        if not re.fullmatch(r"#[a-z][a-z-]*(?:\?[^\r\n]*)?", route):
            raise ValueError("Missing review context")
        record = dict(
            id=uuid4().hex,
            created=time.time(),
            title=text(message.get("title"), 200),
            note=text(message.get("note"), 4000),
            route=route,
            resolved=False,
        )
    elif action == "resolve":
        key = identifier(message.get("id"))
        record = read(inside(root, f"build/studio/notes/{key}.json"))
        if (
            not record
            or record.get("id") != key
            or not isinstance(message.get("resolved"), bool)
        ):
            raise ValueError("Missing note or invalid status")
        record["resolved"] = message["resolved"]
    else:
        raise ValueError("Unknown action")
    record["updated"] = time.time()
    write(
        inside(root, "build/studio/notes/" + identifier(record["id"]) + ".json"), record
    )
    return record
