"""Run one Blender command at a time across the castle's Git worktrees."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import subprocess
import sys

from src.thermal import guard_local


def primary_checkout():
    # Git lists the primary worktree first. Resolve from the code location,
    # even for commands launched with make -C or from a different directory.
    listing = subprocess.check_output(
        ["git", "worktree", "list", "--porcelain", "-z"],
        cwd=Path(__file__).resolve().parents[1],
    )
    return Path(os.fsdecode(listing.split(b"\0", 1)[0].removeprefix(b"worktree ")))


@contextmanager
def blender_slot(*, render=True):
    # Existing lake jobs take this same lock directly in the primary checkout.
    path = primary_checkout() / "build/refinements/.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"Waiting for the shared Blender queue at {path}", file=sys.stderr, flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
        if render:
            guard_local()
        # A local diagnostic has no farm job. Record only its short script name for Studio.
        # The dashboard also checks this process and the live lock before displaying it.
        try:
            from src.studio.records import write

            index = next((i for i, arg in enumerate(sys.argv[:-1]) if arg in ("-P", "--python")), None)
            script = Path(sys.argv[index + 1] if index is not None else sys.argv[0]).name
            write(path.parent.parent / "studio/blender.json", {"pid": os.getpid(), "script": script})
        except (OSError, ImportError):
            pass
        yield lock


if __name__ == "__main__":
    with blender_slot() as slot:
        command = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
        # Hold the lock through Blender's exit, even if Make is interrupted.
        os.set_inheritable(slot.fileno(), True)
        os.execvp(command, [command, *sys.argv[1:]])
