"""Local, durable records for checked RTX reviews. Jobs contain data, never shell commands."""

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import threading
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import time
import uuid

from src.blender_queue import primary_checkout
from src import storage
from src.refinement import remote, routing
from src.study.provenance import ROOT, digest

BASE = primary_checkout()
FARM = BASE / "build/render-farm"
JOBS = FARM / "jobs"
LABEL = "local.castle.reviews." + uuid.uuid5(uuid.NAMESPACE_URL, str(BASE)).hex[:10]
DOMAIN = f"gui/{os.getuid()}"
ACTIVE = ("queued", "sending", "retrieving")
MAX_WAIT = 12 * 3600


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix("." + uuid.uuid4().hex + ".tmp")
    temp.write_text(json.dumps(data, indent=2))
    os.replace(temp, path)


def entries():
    return sorted((remote.read(p) for p in JOBS.glob("job-*.json")), key=lambda j: j["created"])


def record(j, state, message=""):
    j.update(state=state, updated=time.time(), message=message)
    write(JOBS / (j["id"] + ".json"), j)


@contextmanager
def exclusive(path, wait=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as lock:
        if wait:
            fcntl.flock(lock, fcntl.LOCK_EX)
        elif not routing.try_lock(lock):
            raise BlockingIOError(f"Already active: {path.name}")
        yield


def visible_jobs():
    waiting = []
    for path in FARM.glob("wait-*.json"):
        try:
            entry = remote.read(path)
        except FileNotFoundError:
            continue
        if alive(entry["pid"]):
            waiting.append(entry)
    return entries() + waiting


def dashboard():
    from src.refinement.dashboard import render

    try:
        render(BASE, FARM, visible_jobs())
    except OSError as exc:
        # UI failures must never reclassify a submitted or completed job.
        print(f"Dashboard update failed: {exc}", file=sys.stderr, flush=True)


@contextmanager
def foreground_slot(title, request, views, frames):
    """Expose foreground requests waiting for a lease without persisting a second job."""
    ticket = FARM / f"wait-{os.getpid()}.json"
    write(
        ticket,
        dict(
            id=ticket.stem,
            title=title,
            state="waiting",
            work=str(ROOT),
            pid=os.getpid(),
            created=time.time(),
            host=request.upper(),
            frames=frames,
        ),
    )
    stop = threading.Event()
    refresh = threading.Thread(target=pulse, args=(stop, False), daemon=True)
    refresh.start()
    try:
        with routing.review_slot(request, views) as slot:
            ticket.unlink(missing_ok=True)
            yield slot
    finally:
        stop.set()
        refresh.join()
        ticket.unlink(missing_ok=True)
        dashboard()


def register(work, scenes, title, labels=None, *, queue=False, refs=None):
    job = remote.read(work / "bundle/job.json")
    if job["backend"] != "OPTIX" or job["pilot"] or job["id"] != work.name:
        raise ValueError("Only staged RTX reviews can enter this queue")
    key = digest(work / "bundle/job.json")
    request = {k: job[k] for k in ("batches", "lake_mode", "scripts")}
    signature = json.dumps(request, sort_keys=True)
    fingerprint = hashlib.sha256(signature.encode()).hexdigest()
    peak = storage.batches(job["batches"], remote=True)
    j = dict(
        id=work.name,
        title=title,
        labels=labels,
        created=time.time(),
        work=str(work),
        checkout=str(ROOT),
        scenes={sha: str(p) for sha, p in scenes.items()},
        request=key,
        refs=refs or {},
        fingerprint=fingerprint,
        frames=sum(len(b["recipe"]["views"]) for b in job["batches"].values()),
        peak_bytes=peak.total,
        background=queue,
        pid=None if queue else os.getpid(),
    )
    with exclusive(FARM / ".register"):
        for old in entries():
            if old["state"] in ACTIVE and old.get("fingerprint") == fingerprint:
                raise SystemExit(f"Identical review still pending: {old['id']}. Check make render-jobs.")
        storage.preflight(BASE, "RTX admission", peak)
        record(j, "queued" if queue else "sending")
    print(f"RTX {'queue' if queue else 'job'}: {work.name}", flush=True)
    dashboard()
    if queue:
        print("Keep the checked scenes and worktree in place until collection.", flush=True)
        if not (FARM / "paused").exists():
            try:
                start()
            except (OSError, subprocess.SubprocessError) as exc:
                raise SystemExit(
                    f"Job saved. Run make render-start with LAN access to start the runner. {exc}"
                ) from exc
    return j


@contextmanager
def local_review(work, title, frames, peak_bytes=None, *, labels=None):
    j = dict(
        id="job-" + uuid.uuid4().hex,
        title=title,
        labels=labels,
        created=time.time(),
        work=str(work),
        frames=frames,
        peak_bytes=peak_bytes or frames * 100_000_000,
        host="Metal",
        pid=os.getpid(),
        background=False,
    )
    with exclusive(FARM / ".register"):
        storage.preflight(BASE, "Metal admission", storage.Estimate(frames=j["peak_bytes"]))
        record(j, "local")
    dashboard()
    try:
        yield j
    except BaseException as exc:
        record(j, "failed", str(exc))
        raise
    else:
        j["seconds"] = time.time() - j["created"]
        record(j, "done")
    finally:
        dashboard()


def validate(j, *, sending):
    work = Path(j["work"])
    root = Path(j["checkout"])
    if (root != BASE and root.parent != BASE / "build/sessions") or root.resolve() != root:
        raise ValueError("Unexpected job checkout")
    if (
        not work.resolve().is_relative_to(root / "build")
        or work.resolve() != work
        or not re.fullmatch(r"job-[0-9a-f]{32}", j["id"])
        or j["id"] != work.name
    ):
        raise ValueError("Invalid job folder")
    path = work / "bundle/job.json"
    if digest(path) != j["request"]:
        raise ValueError("The staged job changed")
    spec = remote.read(path)
    if spec["id"] != j["id"] or spec["backend"] != "OPTIX":
        raise ValueError("Unexpected job identity")
    for name, sha in j["refs"].items():
        if digest(root / name) != sha:
            raise ValueError(f"Changed reference: {name}")
    if sending:
        if (work / "submitted").exists() or (work / "worker.log").exists():
            raise ValueError("Job already attempted. Recovery only.")
        if set(spec["scripts"]) != set(remote.FILES):
            raise ValueError("Worker files changed since preparation")
        expected_files = {"job.json", *remote.FILES}
        actual_files = {
            str(p.relative_to(work / "bundle")) for p in (work / "bundle").rglob("*") if p.is_file()
        }
        if actual_files != expected_files:
            raise ValueError("Unexpected worker bundle contents")
        for name, sha in spec["scripts"].items():
            if digest(BASE / name) != sha or digest(work / "bundle" / name) != sha:
                raise ValueError(f"Worker changed since preparation: {name}")
        if set(j["scenes"]) != {b["digest"] for b in spec["batches"].values()}:
            raise ValueError("Scene list mismatch")
        for sha, src in j["scenes"].items():
            scene = Path(src).resolve()
            if not scene.is_relative_to(root / "build") or scene.suffix != ".blend" or digest(scene) != sha:
                raise ValueError(f"Changed or invalid frozen scene: {scene}")
    return work, spec


def finish(j, times):
    """Verify first. Only a complete, matched result gets a board."""
    from src.refinement.run import comparison

    work, spec = validate(j, sending=False)
    output = work / "review"
    if times.get("recovered") or not (work / "receipt.json").exists():
        if output.exists():
            output.rename(work / ("unverified-" + uuid.uuid4().hex))
        output = remote.receive(work, times)
    receipt = remote.read(work / "receipt.json")
    if receipt["request_sha256"] != j["request"]:
        raise ValueError("Receipt mismatch")
    recipe = dict(spec["batches"]["before"]["recipe"], feature=j["title"])
    comparison(output, "cycles", recipe, labels=j["labels"])
    j["cached"] = sum(len(v["render_s"]) for v in receipt["batches"].values() if v.get("cache_from"))
    j["seconds"] = receipt["timing"].get("total_excluding_queue_s")
    j["recovered"] = bool(times.get("recovered"))
    record(j, "done")
    print(f"Reused {j['cached']}/{j['frames']} verified RTX frames.", flush=True)
    return output


def interrupted(j, error):
    work = Path(j["work"])
    if (work / "worker-failed").exists():
        record(j, "failed", str(error))
        (FARM / "paused").touch()
    elif (work / "submitted").exists() and not (work / "results.zip").exists():
        record(j, "retrieving", str(error))
        print(f"Recovery only. No resubmission. Job {j['id']}", flush=True)
    else:
        record(j, "failed", str(error))


def submit_now(work, scenes, waited, title, labels=None, refs=None):
    j = register(work, scenes, title, labels, refs=refs)
    try:
        return remote._send(work, scenes, waited)
    except BaseException as exc:
        interrupted(j, exc)
        raise


def complete_now(work, times):
    j = remote.read(JOBS / (work.name + ".json"))
    try:
        return finish(j, times)
    except BaseException as exc:
        interrupted(j, exc)
        raise
    finally:
        dashboard()


def alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        # A restricted caller cannot prove the submitting process has exited.
        return True


def process(j):
    """Claim under the single runner lock. A submitted job is never rendered twice."""
    work = Path(j["work"])
    if j["state"] == "sending":
        if alive(j.get("pid")):
            return
        if not (work / "submitted").exists() or (work / "worker-failed").exists():
            record(
                j, "failed", "Stopped during staging or worker failure. Inspect the log before retrying."
            )
            return
        record(j, "retrieving", "Checking for a completed archive")
    if time.time() - j["created"] > MAX_WAIT:
        record(j, "held", "12-hour window elapsed. Check status before resuming.")
        return
    recover = j["state"] == "retrieving"
    work, spec = validate(j, sending=not recover)
    try:
        storage.preflight(BASE, "RTX recovery" if recover else "RTX dispatch",
                          storage.batches(spec["batches"], remote=True), excluding=j["id"])
    except storage.SpaceError as error:
        print(error, flush=True)
        return
    times = {"recovered": True}
    if not (recover and (work / "results.zip").exists()):
        if routing.away_file().exists():
            return
        with routing.review_slot("rtx") as (_, _, waited):
            if (FARM / "paused").exists() or routing.away_file().exists():
                return
            if recover:
                files = remote.transfer(work, f"ls -1 {work.name}")
                if not any(name.split("/")[-1] == "results.zip" for name in files.splitlines()):
                    record(j, "retrieving", "No complete result yet. Checking again in one minute.")
                    return
                remote.fetch(work)
            else:
                with exclusive(FARM / ".register"):
                    if remote.read(JOBS / (j["id"] + ".json"))["state"] != "queued":
                        return
                    record(j, "sending")
                dashboard()
                times = remote._send(work, {sha: Path(src) for sha, src in j["scenes"].items()}, waited)
    finish(j, times)


def drain():
    """One pass through the queue. launchd wakes us again for offline work."""
    (FARM / "heartbeat").touch()
    with exclusive(FARM / ".drain", wait=False):
        for j in entries():
            if (FARM / "paused").exists() or routing.away_file().exists():
                break
            if j["state"] == "local" and not alive(j.get("pid")):
                record(j, "failed", "Mac process ended. Check local evidence before retrying.")
            if j["state"] not in ACTIVE:
                continue
            try:
                process(j)
            except SystemExit as exc:
                if "Review deferred" not in str(exc):
                    raise
                with exclusive(FARM / ".register"):
                    if remote.read(JOBS / (j["id"] + ".json"))["state"] == j["state"]:
                        record(j, j["state"], "PC offline. Will check again in one minute.")
                break
            except (Exception, KeyboardInterrupt) as exc:
                interrupted(j, exc)
                print(f"{j['id']} · {exc}", file=sys.stderr, flush=True)
                if isinstance(exc, (RuntimeError, KeyboardInterrupt)):
                    (FARM / "paused").touch()
                    break
                if isinstance(exc, subprocess.SubprocessError):
                    break
            finally:
                dashboard()
            if j["state"] == "retrieving":
                break


def service_loaded():
    return (
        subprocess.run(["/bin/launchctl", "print", DOMAIN + "/" + LABEL], capture_output=True).returncode
        == 0
    )


def start():
    FARM.mkdir(exist_ok=True, parents=True)
    if service_loaded():
        subprocess.run(["/bin/launchctl", "kickstart", DOMAIN + "/" + LABEL], check=True)
    else:
        log = str(FARM / "runner.log")
        service = dict(
            Label=LABEL,
            WorkingDirectory=str(BASE),
            RunAtLoad=True,
            StartInterval=60,
            ProgramArguments=[
                "/usr/bin/caffeinate",
                "-i",
                str(BASE / ".venv/bin/python"),
                "-u",
                "-m",
                "src.refinement.farm",
                "tick",
            ],
            StandardOutPath=log,
            StandardErrorPath=log,
            ProcessType="Background",
        )
        path = FARM / "runner.plist"
        path.write_bytes(plistlib.dumps(service))
        subprocess.run(["/bin/launchctl", "bootstrap", DOMAIN, str(path)], check=True)
    print(f"Runner enabled for this login. Dashboard: {FARM / 'index.html'}")


def pulse(stop, runner=True):
    while not stop.wait(6):
        if runner:
            (FARM / "heartbeat").touch()
        dashboard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["start", "stop", "resume", "pause", "jobs", "recover", "tick", "dashboard", "cancel"],
    )
    parser.add_argument("--job", default="")
    args = parser.parse_args()
    FARM.mkdir(exist_ok=True, parents=True)
    if args.action == "tick":
        stop = threading.Event()
        thread = threading.Thread(target=pulse, args=(stop,), daemon=True)
        thread.start()
        try:
            drain()
        finally:
            stop.set()
            thread.join()
            dashboard()
        return
    if args.action in ("start", "resume"):
        if args.action == "resume":
            (FARM / "paused").unlink(missing_ok=True)
        start()
    if args.action == "pause":
        (FARM / "paused").touch()
        print("Paused after any active job.")
    if args.action == "stop":
        with exclusive(FARM / ".drain", wait=False):
            if service_loaded():
                subprocess.run(["/bin/launchctl", "bootout", DOMAIN + "/" + LABEL], check=True)
            (FARM / "heartbeat").unlink(missing_ok=True)
    if args.action in ("recover", "cancel"):
        if not re.fullmatch(r"job-[0-9a-f]{32}", args.job):
            parser.error("Supply the full JOB=job-... from make render-jobs")
        with exclusive(
            FARM / (".register" if args.action == "cancel" else ".drain"), wait=args.action == "cancel"
        ):
            j = remote.read(JOBS / (args.job + ".json"))
            if args.action == "cancel":
                if j["state"] != "queued":
                    parser.error("Only waiting jobs can be cancelled")
                record(j, "cancelled")
            else:
                if j["state"] in ("done", "cancelled") or alive(j.get("pid")):
                    parser.error("Job already complete, cancelled or still active")
                if not (Path(j["work"]) / "submitted").exists():
                    parser.error("Nothing submitted for this job")
                j["created"] = time.time()
                record(j, "retrieving")
        if args.action == "recover":
            start()
    if args.action == "jobs":
        print(routing.queue_snapshot(BASE))
        print(
            "Runner:",
            "paused" if (FARM / "paused").exists() else "enabled" if service_loaded() else "stopped",
        )
        for j in visible_jobs():
            print(j["state"], j["id"], j["title"], j.get("message", ""))
    dashboard()
    from src.studio import HOME
    print("Render queue:", HOME + "#renders")


if __name__ == "__main__":
    main()
