"""Make self-contained scene backups. No operation changes an original or its viewers."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from src import receipts, storage
from src.verify import blend_pack as bp
from .inventory import WORK, TRIAL, allocated, scan

NAME = re.compile("[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
PARTS = ("manifest.json", "manifest.sha256", "frames.bin")


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def checked(name):
    bp.require(NAME.fullmatch(name), "Use a short batch name with letters, digits, underscores or hyphens")
    bp.relative(name)
    return name


def folder(root, section=""):
    path = root / WORK / section
    bp.require(path.resolve() == path, f"Unsafe archive path {path}")
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    return path


def publish(path, data):
    """Replace only a derived report. Plans and archives are always created exclusively."""
    bp.require(not path.is_symlink(), "Refusing a symlinked report")
    with tempfile.TemporaryDirectory(dir=path.parent) as d:
        tmp = Path(d) / "report"
        bp.write_new(tmp, bp.encode(data))
        os.replace(tmp, path)


def read(path):
    return json.loads(bp.existing(path.parent, path.name).read_bytes())


def advisory(path, expected):
    """A missing or torn report must never prevent recovery from an intact archive."""
    try:
        record = read(path)
        if isinstance(record, dict) and record.get("manifest_sha256") == expected:
            return record
    except (ValueError, OSError):
        pass
    return {}


def stamps(store):
    return {p: list(receipts.signature(bp.existing(store, p))) for p in PARTS}


def archive_status(root, store, scenes):
    """Show a past hash check only if the three files still match that check's metadata."""
    proof = root / WORK / "proofs" / (store.name + ".json")
    pending = dict(name=store.name, verified=False, verified_utc=None, tested_restores=0)
    try:
        manifest, summary = bp.read_archive(store)
        originals = [scenes[f["path"]] for f in manifest["files"] if f["path"] in scenes]
        pending.update(files=summary["files"], original_bytes=summary["original_bytes"],
                       archive_bytes=summary["total_archive_bytes"], manifest_sha256=summary["manifest_sha256"],
                       originals_present=len(originals))
        record = read(proof)
        if record["manifest_sha256"] == summary["manifest_sha256"] and record["stamps"] == stamps(store):
            # A later clone, new write or missing source changes the potential
            # recovery. Do not carry a historical estimate into a live report.
            plan = advisory(root / WORK / "plans" / (store.name + ".json"), summary["manifest_sha256"])
            expected = {s["path"]: s["stamp"] for s in plan.get("sources", ())}
            private = None
            if len(originals) == summary["files"] and all(
                    r["private_bytes"] is not None and
                    list(receipts.signature(root / r["path"])) == expected.get(r["path"]) for r in originals):
                private = sum(r["private_bytes"] for r in originals)
            cost = sum(allocated((store / part).stat()) for part in PARTS)
            pending.update(verified=True, verified_utc=record["verified_utc"],
                           tested_restores=len(record["restored"]),
                           archive_allocated_bytes=cost, source_private_bytes=private,
                           estimated_net_bytes=None if private is None else private - cost)
        else:
            pending["warning"] = "Changed since last verification"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pending["warning"] = "Incomplete archive or no valid verification record"
    return pending


def inventory(root):
    report = scan(root)
    home = folder(root)
    stores = sorted((home / "archives").glob("*")) if not (home / "archives").is_symlink() else []
    scenes = {r["path"]: r for r in report["scenes"]}
    statuses = [archive_status(root, store, scenes) for store in stores if store.is_dir() and not store.is_symlink()]
    now = utc()
    result = dict(generated_utc=now, inventory=report["summary"], archives=statuses,
                  index_errors=len(report["errors"]), skipped=len(report["skipped"]))
    publish(home / "inventory.json", dict(generated_utc=now, **report))
    publish(home / "status.json", result)
    return result


def select(root, paths):
    bp.require(paths and len(paths) == len({p.casefold() for p in paths}), "Empty or duplicate selection")
    report = scan(root)
    bp.require(not report["errors"], "Consumer scan incomplete. Review the inventory before copying.")
    records = {r["path"]: r for r in report["scenes"]}
    selected = []
    for name in sorted(paths):
        row = records.get(name)
        bp.require(row and row["role"] == "reviewable", f"Protected, in use, unsupported or absent: {name}")
        path = bp.existing(root, name)
        info = path.stat()
        bp.require((info.st_dev, info.st_ino) == (row["device"], row["inode"])
                   and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) <= 0o777, f"Unsafe input {name}")
        digest = row["prior_sha256"] or receipts.describe(root, [path])[name]["sha256"]
        bp.require(re.fullmatch("[0-9a-f]{64}", digest), f"Invalid input digest for {name}")
        selected.append(dict(path=name, sha256=digest, size=info.st_size, stamp=list(receipts.signature(path)),
                             allocated_bytes=row["allocated_bytes"], private_bytes=row["private_bytes"]))
    return selected


def measure(root, name, paths):
    """Scan whole files against the independent pins. Never trust prior role labels alone."""
    sources = select(root, paths)
    pairs = {s["path"]: (s["sha256"], None, None) for s in sources}
    manifest = bp.collect(root, pairs)
    encoded = bp.encode(manifest)
    bp.require(len(encoded) <= 64 << 20, "Choose fewer files to fit the seek manifest")
    stats = bp.describe(manifest, encoded)
    private = [row["private_bytes"] for row in sources]
    total = sum(private) if None not in private else None
    plan = dict(name=name, sources=sources, source_private_bytes=total, **stats)
    return plan, pairs


def plan(root, name, paths):
    checked(name)
    dest = folder(root, "plans") / (name + ".json")
    bp.require(not dest.exists() and not dest.is_symlink(), "Choose a fresh plan name")
    report, _ = measure(root, name, paths)
    bp.write_new(dest, bp.encode(report))
    return report


def pack(root, name, expected):
    dest = folder(root, "archives") / checked(name)
    bp.require(not dest.exists() and not dest.is_symlink(), "Choose a new archive name")
    previous = read(folder(root, "plans") / (name + ".json"))
    bp.require(previous["manifest_sha256"] == expected, "Wrong plan fingerprint")
    current, pairs = measure(root, name, [s["path"] for s in previous["sources"]])
    bp.require(current == previous, "Sources, sharing or manifest changed. Review a fresh plan.")
    storage.preflight(root, "scene archive", storage.Estimate(archives=current["total_archive_bytes"] + (1 << 20)))
    summary = bp.pack(root, pairs, False, dest)
    bp.require(summary["manifest_sha256"] == expected, "Archive differs from plan")
    for source in current["sources"]:
        path = bp.existing(root, source["path"])
        bp.require(list(receipts.signature(path)) == source["stamp"], "Changed input during packing")
    return verify(root, name, expected)


def verify(root, name, expected, *, destination=None, only=None, trial=False):
    """Verify the archive without relying on any original. Optional full disk restore test."""
    bp.require(re.fullmatch("[a-f0-9]{64}", expected), "Pass the expected manifest SHA-256")
    store = folder(root, "archives") / checked(name)
    before = stamps(store)
    manifest, summary = bp.read_archive(store, expected)
    bp.require(not manifest["sources"] and all(TRIAL.fullmatch(row["path"]) for row in manifest["files"]),
               "Expected a self-contained study archive")
    selected = [f for f in manifest["files"] if not only or f["path"] in only]
    if trial or destination is not None:
        bp.require(not (trial and destination is not None), "Select a scratch test or a restore")
        bp.require(selected and (not only or len(selected) == len(set(only))), "Absent scene in selection")
        storage.preflight(root, "scene restore", storage.Estimate(copies=sum(f["size"] for f in selected)))
    if trial:
        with tempfile.TemporaryDirectory(dir=folder(root, "scratch")) as tmp:
            bp.verify(root, store, expected, Path(tmp) / "recovered", only)
    else:
        out = None if destination is None else folder(root, "restores") / checked(destination)
        bp.verify(root, store, expected, out, only)
    bp.require(stamps(store) == before, "Archive changed during verification")
    proof = folder(root, "proofs") / (name + ".json")
    tested = set()
    old = advisory(proof, expected)
    prior = advisory(root / WORK / "plans" / (name + ".json"), expected)
    private = prior.get("source_private_bytes", old.get("source_private_bytes"))
    if type(private) is not int or private < 0:
        private = None
    if old.get("stamps") == before and isinstance(old.get("restored"), list):
        tested.update(f["path"] for f in manifest["files"] if f["path"] in old["restored"])
    if trial or destination is not None:
        tested.update(f["path"] for f in selected)
    cost = sum(allocated((store / part).stat()) for part in PARTS)
    result = dict(name=name, verified_utc=utc(), stamps=before, restored=sorted(tested),
                  source_private_bytes=private, archive_allocated_bytes=cost,
                  estimated_net_bytes=None if private is None else private - cost, **summary)
    publish(proof, result)
    return result
