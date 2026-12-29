"""Submit frozen review pairs or the Lake F pilot to a pinned Windows worker."""

from copy import deepcopy
import json
import ipaddress
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid
import zipfile

import numpy as np
from PIL import Image

from src import receipts
from src.blender_queue import primary_checkout
from src.refinement.routing import review_slot
from src.refinement.projection import check_projection
from src.study.provenance import ROOT, digest

# The rendering slice of the checkout. Never transfer .git, credentials or other sessions.
FILES = (
    "specs/masterplan.json",
    "src/refinement/render_worker.py",
    "src/refinement/frame_cache.py",
    "src/refinement/projection.py",
    "src/refinement/scene.py",
    "src/study/__init__.py",
    "src/study/build.py",
    "src/study/check.py",
    "src/study/portal.py",
    "src/study/provenance.py",
    "src/study/roofing.py",
    "src/study/surfaces.py",
    "src/greybox/__init__.py",
    "src/greybox/build_greybox.py",
    "src/greybox/plate_visibility.py",
    "src/verify/audit_phase1.py",
)
WORKER = "src/refinement/render_worker.py"
PILOT = ROOT / "build/rtx-pilot"
REMOTE = "C:/CastleRender"
BLENDER = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"


def read(path):
    return json.loads(path.read_bytes())


def batch(recipe, sha, cameras):
    # Leave provenance and Mac-local paths on the host.
    return dict(
        recipe={k: recipe[k] for k in ("views", "render_profile") if k in recipe},
        digest=sha,
        cameras=cameras,
    )


def pilot():
    base = read(PILOT / "mac-baseline.json")
    for name, sha in base["verified_mac_sha256"].items():
        if digest(name) != sha:
            raise ValueError(f"Lake F input drift: {name}")
    path = ROOT / base["scene"]
    sha = base["verified_mac_sha256"][base["scene"]]
    batches = {}
    for frame in base["frames"]:
        mode = frame["mode"].removeprefix("F-")
        batches[mode] = batch(read(ROOT / frame["recipe"]), sha, read(ROOT / frame["projections"]))
    return batches, {sha: path}


def stage(out, batches, scenes, backend, benchmark, *, lake_mode=None):
    if os.environ.get("WORKERS", "1") != "1":
        raise ValueError("Use WORKERS=1 per device")
    if lake_mode is not None:
        expected = ["before", "after"] + [f"after_{i}" for i in range(2, len(batches))]
        if list(batches) != expected:
            raise ValueError("Use one lake baseline followed by ordered candidates")
    for key, data in batches.items():
        extra = lake_mode is not None and re.fullmatch(r"after_[0-9]+", key)
        if (key not in ("before", "after", "wooded", "air") and not extra) or data["digest"] not in scenes:
            raise ValueError("Invalid job inputs")
        names = [v["name"] for v in data["recipe"]["views"]]
        if (
            not names
            or len(set(n.casefold() for n in names)) != len(names)
            or not all(n.isidentifier() for n in names)
        ):
            raise ValueError("Unsafe or ambiguous view names")
    if not all(re.fullmatch("[0-9a-f]{64}", sha) for sha in scenes):
        raise ValueError("Invalid scene digest")
    work = out / ("job-" + uuid.uuid4().hex)
    bundle = work / "bundle"
    for name in FILES:
        target = bundle / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    job = dict(
        id=work.name,
        backend=backend,
        pilot=benchmark,
        lake_mode=lake_mode,
        batches=deepcopy(batches),
        scripts={name: digest(bundle / name) for name in FILES},
    )
    if backend == "METAL":
        for item in job["batches"].values():
            item["local"] = str(scenes[item["digest"]])
    (bundle / "job.json").write_text(json.dumps(job, indent=2))
    # The local receipt can name private scenes. Only bundle/ is sent.
    receipts.record(ROOT, work, "stage", [*scenes.values(), *(ROOT / name for name in FILES)],
                    [bundle / "job.json", *(bundle / name for name in FILES)])
    return work


def mac(work):
    start = time.monotonic()
    with (work / "worker.log").open("x") as log:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.blender_queue",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(work / "bundle" / WORKER),
            ],
            cwd=ROOT,
            check=True,
            stdout=log,
            stderr=subprocess.STDOUT,
            env={**os.environ, "WORKERS": "1"},
        )
    return {"local_with_queue_s": round(time.monotonic() - start, 3)}


def worker_target():
    """Keep the LAN endpoint out of source and every staging bundle."""
    path = primary_checkout() / "build/render-farm/worker.json"
    if not path.is_file():
        raise RuntimeError(f"Missing local RTX endpoint at {path}. See docs/render_worker.md")
    target = read(path)["target"]
    if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]*@[0-9.]+", target):
        raise ValueError("Use one account@IPv4 worker target")
    ipaddress.IPv4Address(target.split("@")[1])
    return target


def ssh_options(connect_timeout=10):
    key = Path.home() / ".ssh/castle_render"
    known = Path.home() / ".ssh/castle_render_known_hosts"
    if not key.is_file() or not known.is_file():
        raise RuntimeError("Missing castle key or verified Windows host key. See docs/render_worker.md")
    return [
        "-F",
        "/dev/null",
        "-i",
        str(key),
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "IdentityAgent=none",
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "HostKeyAlgorithms=ssh-ed25519",
        "-o",
        f"UserKnownHostsFile={known}",
        "-o",
        "GlobalKnownHostsFile=/dev/null",
        "-o",
        f"ConnectTimeout={connect_timeout}",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "ServerAliveCountMax=4",
    ]


def worker_reachable():
    """Read-only probe. Only a failure to connect qualifies for offline routing."""
    target = worker_target()
    result = subprocess.run(
        ["sftp", "-b", "-", *ssh_options(connect_timeout=4), target],
        text=True,
        input=f"cd /{REMOTE}\npwd\n",
        capture_output=True,
        env={**os.environ, "LC_ALL": "C"},
        timeout=12,
    )
    if not result.returncode:
        return True
    # A host-key or login failure (including another machine at the same
    # address on a new LAN) must never be misreported as an offline worker.
    prefix = f"ssh: connect to host {target.split('@')[-1]} port 22: "
    offline = {
        "Connection timed out",
        "Operation timed out",
        "Connection refused",
        "No route to host",
        "Network is unreachable",
        "Host is down",
        "Network is down",
    }
    if any(
        line.startswith(prefix) and line.removeprefix(prefix) in offline
        for line in result.stderr.splitlines()
    ):
        return False
    raise RuntimeError(f"RTX preflight failed. Stop and inspect SSH/SFTP. {result.stderr.strip()}")


def transfer(work, *lines):
    # All local names are generated here. No paths from a recipe enter the SFTP command stream.
    return subprocess.run(
        ["sftp", "-b", "-", *ssh_options(), worker_target()],
        cwd=work,
        text=True,
        check=True,
        input="\n".join([f"cd /{REMOTE}", *lines, ""]),
        stdout=subprocess.PIPE,
    ).stdout


def windows(work, scenes):
    with review_slot("rtx") as (_, _, waited):
        return _send(work, scenes, waited)


def _send(work, scenes, waited):
    """Caller must hold the RTX lease for upload, rendering and retrieval."""
    if not re.fullmatch("job-[0-9a-f]{32}", work.name):
        raise ValueError("Invalid job name")
    queued = time.monotonic()
    entries = set(transfer(work, "ls -1").splitlines())
    commands = []
    uploaded = 0
    for sha, scene in scenes.items():
        if not re.fullmatch("[0-9a-f]{64}", sha):
            raise ValueError("Invalid cache key")
        filename = sha + ".blend"
        if filename in entries:
            continue
        temp = work.name + "-" + filename + ".part"
        # A link inside the private job avoids passing arbitrary local paths to SFTP.
        (work / filename).symlink_to(scene)
        commands.extend([f"put {filename} {temp}", f"rename {temp} {filename}"])
        uploaded += scene.stat().st_size
    transfer(work, *commands, f"mkdir {work.name}", f"cd {work.name}", "put -R bundle")
    sent = time.monotonic()
    print(f"Remote job {work.name}, uploaded {uploaded} scene bytes", flush=True)
    script = f"{REMOTE}/{work.name}/bundle/{WORKER}"
    command = (
        f"& '{BLENDER}' -b --factory-startup --disable-autoexec --python-exit-code 1 "
        f"-P '{script}'; exit $LASTEXITCODE\r\n"
    )
    # Durable boundary. After this marker any recovery is download-only.
    with (work / "submitted").open("x") as flag:
        flag.write(str(time.time()))
        flag.flush()
        os.fsync(flag.fileno())
    with (work / "worker.log").open("xb") as log:
        result = subprocess.run(
            ["ssh", "-T", *ssh_options(), worker_target(), "powershell.exe -NoProfile -NonInteractive -Command -"],
            input=command.encode("ascii"),
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    if result.returncode == 255:
        raise ConnectionError(
            f"Lost RTX connection. Job state unknown. Check {work.name} on the PC "
            f"and {work / 'worker.log'} before retrying. No local restart."
        )
    if result.returncode:
        (work / "worker-failed").write_text(str(result.returncode))
        raise RuntimeError(f"Worker failed ({result.returncode}). See {work / 'worker.log'}")
    rendered = time.monotonic()
    fetch(work)
    end = time.monotonic()
    return dict(
        queue_s=waited,
        submit_s=sent - queued,
        render_command_s=rendered - sent,
        return_s=end - rendered,
        total_excluding_queue_s=end - queued,
        scene_bytes_sent=uploaded,
    )


def fetch(work):
    """A result is published atomically by Blender and again on the Mac."""
    if not re.fullmatch("job-[0-9a-f]{32}", work.name):
        raise ValueError("Invalid recovery job name")
    partial = work / "results.part"
    transfer(work, f"get {work.name}/results.zip results.part")
    os.replace(partial, work / "results.zip")


def receive(work, timings):
    """Validate the complete returned pair in a new directory before building any review."""
    job = read(work / "bundle/job.json")
    output = work / ("checking-" + uuid.uuid4().hex)
    output.mkdir()
    with zipfile.ZipFile(work / "results.zip") as archive:
        report = json.loads(archive.read("report.json"))
        if (
            report["job"] != job["id"]
            or report["backend"] != job["backend"]
            or report["version"] != "5.3.1"
            or (job["backend"] == "OPTIX" and report["device"] != "NVIDIA GeForce RTX 4080")
        ):
            raise ValueError("Unexpected worker identity, version or GPU")
        if report.get("request_sha256") != digest(work / "bundle/job.json"):
            raise ValueError("Worker returned results for a different request")
        profiles = set()
        baseline = None
        for side, expected in job["batches"].items():
            actual = report["batches"][side]
            views = expected["recipe"]["views"]
            if actual["scene"] != expected["digest"] or len(actual["render_s"]) != len(views):
                raise ValueError("Wrong scene or incomplete batch")
            dest = output / side
            dest.mkdir()
            for name in ["cycles-profile.txt", "cycles-cameras.json"]:
                (dest / name).write_bytes(archive.read(side + "/" + name))
            profile = (dest / "cycles-profile.txt").read_text().strip()
            if profile not in ("campus", "rear") or profile != expected["recipe"].get(
                "render_profile", profile
            ):
                raise ValueError("Unexpected render profile")
            profiles.add(profile)
            cameras = read(dest / "cycles-cameras.json")
            if baseline is None:
                baseline = cameras
            for view in views:
                key = view["name"]
                check_projection(cameras[key], expected["cameras"][key], view["size"])
                np.testing.assert_allclose(
                    cameras[key],
                    baseline[key],
                    rtol=0,
                    atol=1e-5,
                    err_msg=f"Unmatched camera for {side}/{key}",
                )
                name = f"cycles-{key}.png"
                path = dest / name
                path.write_bytes(archive.read(side + "/" + name))
                x, y, right, bottom = view["crop"]
                with Image.open(path) as image:
                    if image.format != "PNG" or image.size != (right - x, bottom - y):
                        raise ValueError(f"Incorrect render: {path}")
                    image.load()
        if len(profiles) != 1:
            raise ValueError("Mismatched profiles")
    output = output.rename(work / "review")
    report["timing"] = timings
    (work / "receipt.json").write_text(json.dumps(report, indent=2))
    print(f"Verified {report['device']} job: {work / 'receipt.json'}")
    return output


def submit_review(work, recipe, waited=None, *, queue=False):
    """The host's ordinary frozen-input, solid and clearance gates run before this."""
    scenes = {}
    batches = {}
    for side, filename in (("before", "baseline.blend"), ("after", "candidate.blend")):
        scene = work / filename
        sha = (
            recipe["baseline_sha256"]
            if side == "before"
            else (work / "candidate.sha256").read_text().strip()
        )
        scenes[sha] = scene
        batches[side] = batch(recipe, sha, read(work / side / "solid-cameras.json"))
    folder = stage(work / "rtx", batches, scenes, "OPTIX", False)
    print(f"RTX review: {folder}", flush=True)
    from src.refinement import farm

    if queue:
        return farm.register(folder, scenes, recipe["feature"], queue=True, refs=recipe["reference_sha256"])
    return folder, farm.submit_now(
        folder, scenes, waited, recipe["feature"], refs=recipe["reference_sha256"]
    )


def compare_pilot(output):
    """Compare the four returned frames to retained Metal evidence without resampling."""
    stats = {}
    rows = []
    backend = read(output.parent / "receipt.json")["backend"]
    for frame in read(PILOT / "mac-baseline.json")["frames"]:
        reference = ROOT / frame["reference_image"]
        side = frame["mode"].removeprefix("F-")
        path = output / side / reference.name
        with Image.open(reference) as a, Image.open(path) as b:
            delta = np.abs(np.asarray(a.convert("RGB"), dtype=np.int16) - np.asarray(b.convert("RGB")))
        title = f"{side} / {frame['view']['name']}"
        stats[title] = dict(
            mean_absolute_8bit=float(delta.mean()),
            max_8bit=int(delta.max()),
            percent_pixels_over_8=float(100 * (delta.max(axis=2) > 8).mean()),
        )
        rows.append(
            f"<h2>{title}</h2><div>"
            + "".join(
                f'<figure><figcaption>{label}</figcaption><a href="{os.path.relpath(image, output)}">'
                f'<img src="{os.path.relpath(image, output)}"></a></figure>'
                for label, image in (("Lake F · original Metal", reference), ("Pilot · " + backend, path))
            )
            + "</div>"
        )
    (output / "differences.json").write_text(json.dumps(stats, indent=2))
    (output / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Lake F comparison</title>"
        "<style>body{background:#191d20;color:white;font:16px system-ui;margin:2%}div{display:flex;gap:1%}"
        "figure{flex:1;margin:0}img{width:100%}figcaption{padding-bottom:8px}</style>"
        "<h1>Lake F · 12 samples</h1>Open a frame for native pixels." + "".join(rows)
    )
    print(output / "index.html", stats)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", choices=["metal", "rtx"])
    options = parser.parse_args()
    batches, scenes = pilot()
    local = options.device == "metal"
    work = stage(PILOT, batches, scenes, "METAL" if local else "OPTIX", True)
    print(f"Lake F job: {work}", flush=True)
    timings = mac(work) if local else windows(work, scenes)
    compare_pilot(receive(work, timings))
