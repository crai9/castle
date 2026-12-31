"""Run one clean checkout on the pinned home PC. Retain its outputs and fetch evidence."""
from pathlib import Path
import re
import subprocess
import sys
import uuid

from src.refinement.remote import BLENDER, REMOTE, ssh_options, transfer, worker_target
from src.refinement.routing import review_slot
from src.incremental.store import STEMS, Study, read, require
from src.z2.package import HOME, digest


def run(folder):
    manifest = read(folder / "package.json")
    commit = manifest["commit"]
    bundle = folder / "Z2.bundle"
    pin = digest(bundle)
    require(pin == manifest["sha256"] and re.fullmatch("[a-f0-9]{40}", commit), "Invalid package")
    job = "z2-" + uuid.uuid4().hex
    work = folder / job
    work.mkdir()
    print(work, flush=True)
    command = f"""
$ErrorActionPreference='Stop'
Set-Location '{REMOTE}/{job}'
if ((Get-FileHash Z2.bundle -Algorithm SHA256).Hash -ne '{pin}') {{throw 'Bundle checksum'}}
if (([IO.DriveInfo]::new('C')).AvailableFreeSpace -lt 4GB) {{throw 'Insufficient disk'}}
git clone --quiet ./Z2.bundle castle
if ($LASTEXITCODE -ne 0) {{throw 'Clone failed'}}
Set-Location castle
$head=git rev-parse HEAD
if ($head -ne '{commit}' -or (git status --porcelain) -or (Test-Path model/Z2)) {{throw 'Dirty checkout'}}
Write-Output "CLEAN $head"
$env:WORKERS='1'
& '{BLENDER}' -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/z2/rebuild.py
if ($LASTEXITCODE -ne 0 -or !(Test-Path model/Z2/verified.json)) {{throw 'Rebuild failed'}}
if (git status --porcelain) {{throw 'Modified inputs'}}
Write-Output "PASS $head"
"""
    script = "try { " + "; ".join(command.strip().splitlines()) + " } catch { Write-Output $_; exit 1 }; exit 0\r\n"
    with review_slot("rtx"):
        transfer(folder, f"mkdir {job}", f"cd {job}", "put Z2.bundle")
        print("Transferred", pin, flush=True)
        with (work / "worker.log").open("xb") as log:
            proc = subprocess.run(["ssh", "-T", *ssh_options(), worker_target(),
                                   "powershell.exe -NoProfile -NonInteractive -Command -"],
                                  input=script.encode("ascii"), stdout=log, stderr=subprocess.STDOUT)
        log = (work / "worker.log").read_bytes()
        require(proc.returncode == 0 and ("PASS " + commit).encode() in log, f"Inspect {work}/worker.log")
        transfer(work, f"cd {job}/castle/model/Z2", "get verified.json", "get candidate-walk.json", "get layout-walk.json")
    report = read(work / "verified.json")
    row = Study().manifest("Z2")
    require(report["inputs"] == manifest["inputs"] and report["revision"] == row["sha256"]
            and report["platform"] == "win32" and report["device"] == "NVIDIA GeForce RTX 4080"
            and report["build"] == "6dba84d904e6", "Unexpected receipt")
    from src.verify.walk_evidence import walk
    for stem in STEMS:
        m = report["models"][stem]
        require(m["max_world_error_m"] <= .0001 and m["max_transform_error_m"] <= .0001 and
                m["inspection"]["checks"] == 420 and m["inspection"]["max_error_px"] < .01, "Model mismatch")
        print(stem, m, flush=True)
        walk(read(Path("specs/masterplan.json")), read(work / (stem + "-walk.json")))
    print("Verified Windows checkout", commit, work)


if __name__ == "__main__":
    require(re.fullmatch("v[0-9]+", sys.argv[1]), "Use a package version like v1")
    run(HOME / sys.argv[1])
