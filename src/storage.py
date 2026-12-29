"""Forecast local writes and freeze independent, verified scene copies."""

import argparse
import ctypes
from dataclasses import dataclass
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

GB = 10**9
LARGE = 250_000_000
PENDING = {"queued", "sending", "retrieving", "local"}


@dataclass(frozen=True)
class Estimate:
    copies: int = 0
    arrays: int = 0
    frames: int = 0
    archives: int = 0
    downloads: int = 0

    def __post_init__(self):
        if any(type(n) is not int or n < 0 for n in vars(self).values()):
            raise ValueError("Expected nonnegative byte counts")

    @property
    def total(self):
        return sum(vars(self).values())

    def describe(self):
        return ", ".join(f"{k} {n/GB:.2f} GB" for k, n in vars(self).items() if n)


def images(views, sides, *, remote, solid=False):
    """Allow for an RGBA buffer per crop, evidence and a coexisting result archive."""
    pixels = 0
    for view in views:
        left, top, right, bottom = view.get("crop") or (0, 0, *view["size"])
        if right <= left or bottom <= top:
            raise ValueError("Invalid forecast crop")
        pixels += (right - left) * (bottom - top)
    raw = (pixels * 4 + len(views) * 65536) * sides
    if solid:
        # Depth, face indices, edge plates and supporting geometry dumps.
        return Estimate(arrays=raw * 3 + sides * 100_000_000, frames=raw * 2)
    if remote:
        # The .part is renamed to results.zip, never a second simultaneous copy.
        return Estimate(frames=raw * 2, downloads=raw)
    return Estimate(frames=raw * 2, archives=raw)


def batches(spec, *, remote):
    return images([v for side in spec.values() for v in side["recipe"]["views"]], 1, remote=remote)


def reservations(root, *, excluding=None):
    """Include all worktrees. Old queue records may lack an estimate."""
    pending = {}
    for path in (root / "build/render-farm/jobs").glob("job-*.json"):
        job = json.loads(path.read_bytes())
        if job["state"] in PENDING and job["id"] != excluding:
            cost = job.get("peak_bytes", max(1, job["frames"]) * 100_000_000)
            if type(cost) is not int or cost <= 0:
                raise ValueError(f"Invalid reservation {path}")
            pending[job["id"]] = cost
    return pending


def threshold(name, default):
    value = float(os.environ.get(name, default))
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a nonnegative GB value")
    return int(GB * value)


class SpaceError(RuntimeError):
    """No job has been sent. Leave the queue available for recovery."""


def preflight(root, action, estimate=Estimate(), *, excluding=None, enforce=True):
    free = shutil.disk_usage(root).free
    jobs = reservations(root, excluding=excluding)
    reserved = sum(jobs.values())
    after = free - reserved - estimate.total
    limit = threshold("CASTLE_RESERVE_GB", 30)
    warn = max(limit, threshold("CASTLE_WARN_GB", 60))
    pause = after < 0 or (estimate.total + reserved >= LARGE and after < limit)
    status = "HOLD" if pause else "LOW" if after < warn else "OK"
    detail = f" ({estimate.describe()})" if estimate.total else ""
    print(f"Disk {status} · {action} · {free/GB:.2f} GB free · {len(jobs)} active or queued jobs "
          f"allow {reserved/GB:.2f} GB · new peak {estimate.total/GB:.2f} GB{detail} · "
          f"estimated remaining {after/GB:.2f} GB", flush=True)
    if pause and enforce and estimate.total:
        raise SpaceError(f"{action} deferred. Reserve {limit/GB:g} GB for large writes. Run make disk.")
    return after


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _clone(source, target):
    """A COW clone has its own inode. Never substitute a mutable hard link."""
    if sys.platform != "darwin":
        return False
    clone = ctypes.CDLL(None, use_errno=True).clonefile
    clone.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    if not clone(os.fsencode(source), os.fsencode(target), 1):
        return True
    code = ctypes.get_errno()
    if code in {errno.ENOTSUP, errno.EXDEV, errno.EINVAL, errno.ENOSYS}:
        return False
    raise OSError(code, os.strerror(code), str(target))


def freeze(source, target, *, expected=None):
    """Create a new verified snapshot, refusing overwrite, changed input and aliasing."""
    source, target = Path(source), Path(target)
    if target.is_symlink() or target.exists():
        raise FileExistsError(target)
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"Expected regular input: {source}")
    before = source.stat()
    # Keep copy failures outside the review. The destination must remain absent
    # until verification finishes, even for a cross-volume fallback.
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".freeze-") as folder:
        tmp = Path(folder) / "copy"
        if not _clone(source, tmp):
            shutil.copy2(source, tmp)
        value = _digest(tmp)
        if ((expected and value != expected) or value != _digest(source)
                or tmp.samefile(source) or tmp.stat().st_nlink != 1):
            raise ValueError(f"Unable to freeze independent copy of {source}")
        after = source.stat()
        if any(getattr(before, k) != getattr(after, k)
               for k in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")):
            raise ValueError(f"Source changed during freeze: {source}")
        # Exclusive publication of the *temporary* inode, never the source.
        os.link(tmp, target)
        tmp.unlink()
    return value


def main():
    from src.blender_queue import primary_checkout
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--enforce", action="store_true", help="Stop a write that cannot leave the reserve")
    cli.add_argument("--label", default="workspace")
    cli.add_argument("--copy", type=Path, action="append", default=[], help="Also reserve this file's size")
    for name in vars(Estimate()):
        cli.add_argument("--" + name, type=int, default=0, help="Predicted local bytes")
    args = cli.parse_args()
    args.copies += sum(path.stat().st_size for path in args.copy)
    cost = Estimate(**{key: getattr(args, key) for key in vars(Estimate())})
    preflight(primary_checkout(), args.label, cost, enforce=args.enforce)


if __name__ == "__main__":
    main()
