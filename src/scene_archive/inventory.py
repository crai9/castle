"""Account for scene storage and look up protections before any archive is built."""

from collections import Counter, defaultdict
import csv
import ctypes
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys

from src import receipts
from src.verify import blend_pack

WORK = Path("build/scene-archive")
HISTORY = "build/lake/recon4/retention/scene-inventory.csv"
ROLE = ("protected", "referenced", "reviewable", "unclassified")
TRIAL = re.compile(r"build/lake/(?:recon\d+|l\d+[a-z]?)/[A-Za-z0-9_-]+/(?:candidate|layout)\.blend")
CONTROLS = {"build/lake/l1/D", "build/lake/l2e/W", "build/lake/l3b/E2", "build/lake/l3c/T"}


def sharing(path):
    """Return APFS private bytes, clone group and reference count when supported."""
    if sys.platform != "darwin":
        return None
    # sys/attr.h: RETURNED_ATTRS, PRIVATESIZE | CLONEID | CLONE_REFCNT.
    mask = 0x8 | 0x100 | 0x1000
    req = struct.pack("=HHIIIII", 5, 0, 0x80000000, 0, 0, 0, mask)
    out = ctypes.create_string_buffer(44)
    if ctypes.CDLL(None).getattrlist(os.fsencode(path), req, out, len(out), 0x20):
        return None
    length, _, _, _, _, returned, private, group, count = struct.unpack("=6IQQI", out.raw)
    if length != len(out) or mask != returned or not group or not count:
        return None
    return private, group, count


def allocated(info):
    return info.st_blocks * 512 if hasattr(info, "st_blocks") else info.st_size


def totals(rows):
    """Count private extents per file and estimate each clone family's common part once."""
    unique = {(r["device"], r["inode"]): r for r in rows}
    families = defaultdict(list)
    counts = Counter(r["role"] for r in rows)
    for row in unique.values():
        families[row["device"], row["group"]].append(row)
    estimate = 0
    for family in families.values():
        if any(r["private_bytes"] is None for r in family):
            estimate = None
            break
        estimate += sum(r["private_bytes"] for r in family)
        estimate += max(r["allocated_bytes"] - r["private_bytes"] for r in family)
    return {
        "files": len(rows),
        "logical_bytes": sum(r["size"] for r in rows),
        "allocated_bytes": sum(r["allocated_bytes"] for r in unique.values()),
        "estimated_physical_bytes": estimate,
        **{role: counts[role] for role in ROLE},
    }


def protections(root):
    """Use the current register and the earlier retention inventory as separate holds."""
    fixed = set()
    page = root / "docs/current_state.md"
    if page.exists():
        fixed.update(re.findall(r"`(build/[^`\n]+?\.blend)`", page.read_text(encoding="utf-8")))
    inputs = root / "specs/study/session_inputs.json"
    if inputs.exists():
        fixed.update(json.loads(inputs.read_bytes()))
    retained = {}
    if (root / HISTORY).exists():
        with blend_pack.existing(root, HISTORY).open(encoding="utf-8", newline="") as stream:
            retained = {r["File"]: r for r in csv.DictReader(stream)}
    return fixed, retained


def classify(name, history, fixed, users, info, recipe):
    """A reviewable path is only a possible source for a second copy."""
    p = Path(name)
    if (name in fixed or p.parent.as_posix() in CONTROLS or p.suffix != ".blend" or info.st_nlink != 1
            or name.startswith(("build/investigations/", "build/refinements/", "build/render-farm/",
                                "build/archive/", "build/archives/", "build/maintenance/",
                                "build/lake/recon4/", "build/reference-cameras/"))
            or {"inputs", "review", "clearance", "J", "Lantern19", "Q", "Qchecked", "Z", "Z2"} & set(p.parts)):
        return "protected", "Keep this input, review, backup or fixed scene"
    if history and history["Group"] != "Hold for lineage check":
        return "protected", history["Group"]
    # The receipts index infers an output from a sibling recipe.json. It is not
    # a downstream reader. Keep the recipe and expose that relationship anyway.
    for user, role in users:
        if role == "archived copy":
            return "protected", f"Previously archived · {user}"
        if role == "frozen pair" and user == (p.parent / "recipe.json").as_posix():
            continue
        return "referenced", f"{role} · {user}"
    if history and (history["Path dependencies"] or info.st_size != int(history["Bytes"])):
        return "protected", "Historical dependency or changed size"
    if TRIAL.fullmatch(name) and (history or recipe):
        return "reviewable", "Copy only. Check the trial's lineage before any future retirement."
    return "unclassified", "No matching historical study record"


def scan(root):
    """Inspect metadata only. Recheck the actual hashes for each explicit plan."""
    build = root / "build"
    blend_pack.require(build.resolve() == build and build.is_dir(), "Expected a regular build directory")
    fixed, history = protections(root)
    index = receipts.Index(root).scan()
    rows, skipped, scenes = [], [], []

    def fail(error):
        raise error

    for folder, dirs, files in os.walk(build, onerror=fail):
        home = Path(folder)
        dirs[:] = [d for d in dirs if home / d != root / WORK and not (home / d).is_symlink()]
        for filename in files:
            if not re.search(r"\.blend\d*$", filename, flags=re.I):
                continue
            path = home / filename
            key = path.relative_to(root).as_posix()
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                if stat.S_ISLNK(info.st_mode):
                    try:
                        index.edge(path.resolve(), path, "scene alias")
                    except (RuntimeError, OSError):
                        index.errors.append(f"Cannot resolve {key}")
                skipped.append(key)
                continue
            scenes.append((path, key, info))
    for path, key, info in scenes:
        prior = history.get(key)
        users = sorted(index.users.get(key, ()))
        recipe = path.parent / "recipe.json"
        role, reason = classify(key, prior, fixed, users, info, not recipe.is_symlink() and recipe.is_file())
        private, group, count = sharing(path) or (None, None, None)
        alloc = allocated(info)
        rows.append(dict(path=key, size=info.st_size, allocated_bytes=alloc,
                         private_bytes=min(private, alloc) if private is not None else None,
                         device=info.st_dev, inode=info.st_ino, group=group, references=count,
                         role=role, reason=reason, users=users,
                         prior_sha256=prior["SHA-256"] if prior else None))
    rows.sort(key=lambda row: row["path"])
    return dict(summary=totals(rows), scenes=rows, skipped=sorted(skipped),
                records=index.count, errors=index.errors)
