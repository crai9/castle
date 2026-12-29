"""Lease one machine for a whole review, across all linked worktrees."""

from contextlib import contextmanager, ExitStack
import fcntl
import os
import time

from src.blender_queue import primary_checkout
from src.thermal import thermal_state

LOCKS = {"rtx": ".rtx.lock", "mac": ".lock"}
# Per side, two 2400 x 1350 reviews at 12 samples. Crops pay for visible pixels only.
SMALL_REVIEW = 2 * 2400 * 1350 * 12


def routes(request, views, *, lake=False):
    if request in LOCKS:
        return (request,)
    if request != "auto":
        raise ValueError("Choose auto, mac or rtx")
    cost = sum(
        (right - x) * (bottom - y) * view["samples"]
        for view in views
        for x, y, right, bottom in [view["crop"]]
    )
    return ("rtx",) if lake or cost > SMALL_REVIEW else ("rtx", "mac")


def try_lock(stream):
    try:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def queue_root():
    folder = primary_checkout() / "build/refinements"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def away_file():
    return queue_root() / ".away"


def worker_available():
    if away_file().exists():
        print("Away mode is on. Skipping the home network. Use make render-home when back.", flush=True)
        return False
    from src.refinement.remote import worker_reachable

    if worker_reachable():
        return True
    print("RTX worker unreachable before submission.", flush=True)
    return False


def queue_snapshot(root):
    """Local state only. No network, new files or changing the current mode."""
    folder = root / "build/refinements"
    mode = "away" if (folder / ".away").exists() else "home"
    summary = []
    for host, name in LOCKS.items():
        path = folder / name
        busy = False
        if path.exists():
            with path.open("r") as stream:
                busy = not try_lock(stream)
        summary.append(f"{host} queue {'busy' if busy else 'free'}")
    return f"{mode} mode · " + " · ".join(summary)


def status():
    print(queue_snapshot(primary_checkout()), "· Mac thermal state", thermal_state(), flush=True)
    if worker_available():
        print("RTX reachable via pinned SFTP. Cycles checks the device at render time.")
    else:
        print(
            "Automatic foreground reviews: small pairs on Metal only at nominal pressure. Large and lake pairs deferred."
        )


def offline_choices(choices):
    if "mac" not in choices:
        raise SystemExit(
            "Review deferred. Nothing submitted or scheduled. Rerun the review when "
            "the PC is available, or explicitly select RENDER_HOST=mac for one local pair."
        )
    print("Small review will use the Mac queue.", flush=True)
    return ("mac",)


@contextmanager
def review_slot(request, views=(), *, lake=False):
    if os.environ.get("WORKERS", "1") != "1":
        raise ValueError("Use WORKERS=1 per machine")
    choices = routes(request, views, lake=lake)
    if "rtx" in choices and away_file().exists():
        print("Away mode is on. Use make render-home when back.", flush=True)
        choices = offline_choices(choices)
    root = queue_root()
    with ExitStack() as stack:
        streams = {h: stack.enter_context((root / LOCKS[h]).open("a")) for h in choices}
        start = time.monotonic()
        announced = False
        while True:
            for host in choices:
                stream = streams[host]
                if try_lock(stream):
                    if host == "mac":
                        level = thermal_state()
                        if level != "nominal" and not (request == "mac" and level == "fair"):
                            fcntl.flock(stream, fcntl.LOCK_UN)
                            if "rtx" not in choices:
                                raise SystemExit(f"Mac thermal state {level}. Local review deferred.")
                            print(f"Mac thermal state {level}. Keeping this review on the RTX.", flush=True)
                            choices = ("rtx",)
                            break
                    if host == "rtx" and not worker_available():
                        fcntl.flock(stream, fcntl.LOCK_UN)
                        choices = offline_choices(choices)
                        break
                    waited = time.monotonic() - start
                    print(f"Review → {host} ({request}, waited {waited:.1f}s)", flush=True)
                    yield host, stream, waited
                    return
            if not announced:
                print("Waiting for " + " or ".join(choices), flush=True)
                announced = True
            if len(choices) == 1:
                fcntl.flock(streams[choices[0]], fcntl.LOCK_EX)
            else:
                time.sleep(0.5)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="status", choices=["status", "away", "home"])
    action = parser.parse_args().action
    if action == "away":
        away_file().touch()
        print("Away mode on for new reviews across worktrees. Use make render-home to reconnect.")
    elif action == "home":
        away_file().unlink(missing_ok=True)
        print("Home network checks enabled for new reviews across worktrees.")
    else:
        status()
