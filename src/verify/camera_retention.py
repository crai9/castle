"""Explicit one-batch retirement of packed R3 and R4 camera duplicates."""
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

from src import receipts, storage
from src.verify import blend_pack, viewer_links

ARCHIVE = "build/archives/camera-reviews-20261229"
PIN = "a4415b8ee225bfab3ad0126c10094dd308b6856429ab013d316eba1d8cb998d3"
# Explicit historical inputs. Never edit these or mistake them for active viewers.
SNAPSHOTS = {"build/lake/recon3/index-prelabels.html", "build/lake/recon3/versions/ten/index.html"}
CATALOG = "build/lake/recon4/retention/index.html"
require = blend_pack.require


@dataclass(frozen=True)
class Copy:
    path: str
    size: int
    sha256: str
    linked: str
    linked_sha256: str
    model: str
    model_sha256: str


@contextmanager
def idle(root):
    with ExitStack() as stack:
        for lock in ("build/refinements/.lock", "build/refinements/.rtx.lock", "build/render-farm/.register"):
            # Existing lock files only. A dry run must not change the checkout.
            path = root / lock
            require(path.resolve() == path and path.is_file(), f"Missing or unsafe queue lock {path}")
            handle = stack.enter_context(path.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(not storage.reservations(root), "Stop builds and let all submitted jobs finish first")
        yield


def check_users(index, name):
    for ref, role in index.users.get(name, ()):
        if role == "viewer" and ref in SNAPSHOTS:
            continue
        if role == "viewer" and ref == CATALOG:
            # The catalog keeps historical names as searchable text only.
            text = (index.root / ref).read_text()
            require('data-camera-catalog="linked-v1"' in text, "Migrate the local catalog first")
            continue
        require(role in {"rig receipt", "provenance", "archived copy"}, f"{name} still used by {ref}")


def check_candidate(root, name, tracked, meta):
    prefix = "build/lake/"
    tail = Path(name)
    require(name.startswith(prefix) and tuple(tail.parts[3:5]) == ("review", "cameras")
            and len(tail.parts) == 6 and tail.parts[2] in {"recon3", "recon4"}
            and tail.suffix == ".blend" and tail.name not in blend_pack.FINAL, f"Protected path {name}")
    require(name.removeprefix("build/") not in tracked, f"Tracked file {name}")
    path = blend_pack.existing(root, name)
    info = path.stat()
    require(info.st_nlink == 1 and info.st_size == meta["size"] and stat.S_IMODE(info.st_mode) == meta["mode"]
            and info.st_mtime_ns == meta["mtime_ns"] and info.st_uid == os.getuid(),
            f"Packed file or metadata changed {name}")
    if hasattr(os, "listxattr"):
        require(not set(os.listxattr(path)) - {"com.apple.provenance"}, f"Preserve extra attributes on {name}")
    return path


def plan(root, tracked):
    folder = root / ARCHIVE
    report, _ = blend_pack.read_archive(folder, PIN)
    all_pairs = blend_pack.cameras(root, 53, False)
    targets = blend_pack.cameras(root, 49, False)
    entries = {q["path"]: q for q in report["files"]}
    require(not report["sources"] and entries.keys() == all_pairs.keys(), "Expected a self-contained 53-file archive")
    require({Path(n).name for n in all_pairs.keys() - targets.keys()} == blend_pack.FINAL,
            "Keep all four final portable camera files")
    require(all(entries[n]["sha256"] == sha for n, (sha, _, _) in all_pairs.items()),
            "Camera receipt does not match retained archive")
    observed = {}

    def watch(path):
        rel = str(path.relative_to(root))
        blend_pack.existing(root, rel)
        observed.setdefault(path, receipts.signature(path))
        return rel

    for key in ("manifest.json", "manifest.sha256", "frames.bin"):
        watch(folder / key)
    for page in viewer_links.PAGES:
        watch(page)
    for name in SNAPSHOTS | {CATALOG}:
        watch(root / name)
    audit = viewer_links.Audit(require_linked=True)
    index = receipts.Index(root).scan()
    require(not index.errors, str(index.errors[:3]))
    batch = []
    for name, (sha, _, _) in sorted(all_pairs.items()):
        legacy = root / name
        old = legacy.with_suffix(".json")
        linked = legacy.parent.parent / "linked" / (legacy.stem + "-link.blend")
        model = viewer_links.cameras.source_for(old, viewer_links.load(old))
        watch(old)
        watch(linked.with_suffix(".json"))
        watch(linked)
        watch(model)
        survivor = audit.valid_rig(old, linked.with_suffix(".json"), model)
        if name in targets and not os.path.lexists(legacy):
            continue
        watch(legacy)
        if name in targets:
            check_candidate(root, name, tracked, entries[name])
            check_users(index, name)
            batch.append(Copy(name, entries[name]["size"], sha, watch(linked), survivor["sha256"],
                              watch(model), survivor["source_sha256"]))
        require(audit.sha(legacy) == sha, f"Original changed {name}")
    for page in viewer_links.PAGES:
        audit.prepare(page, page.read_text(), False)
    for path, size, mtime in audit.checked:
        watch(path)
        require(observed[path][2:4] == (size, mtime), f"Changed dependency {path}")
    # Read every frame from the archive alone, including archived-only originals.
    blend_pack.verify(root, folder, PIN)
    return batch, observed


def unchanged(observed):
    for path, expected in observed.items():
        require(path.resolve() == path and path.is_file() and receipts.signature(path) == expected,
                f"File changed during inspection {path}")


def approved(batch, apply):
    payload = json.dumps([ARCHIVE, PIN, [asdict(row) for row in batch]], sort_keys=True)
    token = hashlib.sha256(payload.encode()).hexdigest()[:24]
    print("DRY RUN" if apply is None else "Checking approved plan")
    print(f"Keep archive {ARCHIVE}/ with manifest SHA-256 {PIN}")
    print("Keep all original JSON receipts and both Z and Z2 portable pairs.")
    print("Historical HTML snapshots require an archive restore for their old packed links.")
    for q in batch:
        print(f"  {q.size:,} bytes  {q.path}  SHA-256 {q.sha256}")
        print(f"    keep {ARCHIVE}/manifest.json entry {q.path}")
        print(f"    keep {q.linked} and {q.model}")
    total = sum(q.size for q in batch)
    print(f"{len(batch)} camera copies, {total:,} logical bytes ({total / 1e9:.3f} GB)")
    if batch:
        print(f"Plan ID {token}  /  group camera-packs")
    if apply is not None:
        require(batch and token == apply, "No matching approval. Run the exact dry run again.")
    return token


def review(root, tracked, apply):
    require(root == viewer_links.ROOT, "Use the primary study checkout")
    with idle(root):
        batch, observed = plan(root, tracked)
        unchanged(observed)
        token = approved(batch, apply)
        if apply is None:
            print("Nothing removed.")
            return token
        paths = [root / q.path for q in batch]
        # Only an empty, successful no-match result permits retirement.
        check = subprocess.run(["lsof", "-nP", "-Fn", "--", *map(str, paths)], capture_output=True)
        require(check.returncode == 1 and not check.stdout and not check.stderr, "File open or unable to establish idle state")
        unchanged(observed)
        for path in paths:
            unchanged({path: observed[path]})
            path.unlink()
            print("Removed", path.relative_to(root))
        return token
