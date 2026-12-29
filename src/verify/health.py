"""Offline environment checks. Never launch Blender, claim a queue or contact a worker."""

import argparse
import ctypes
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PROBE = "studies/lake/reconstruction/r3/code/probe3.cpp"
BUILD = "6dba84d904e6"
MAC_PYTHON = "3.13.13"
MAC_NUMPY = "2.3.4"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def packages(root, study):
    """Compare the exact host distributions and exercise their native modules."""
    require(sys.version_info >= (3, 12), "Locked packages require Python 3.12 or newer")
    print(f"{platform.python_implementation()} {platform.python_version()} on {platform.system()} {platform.machine()}")
    locks = ["requirements.lock"]
    if study:
        locks.append("requirements-study.lock")
    for lock in locks:
        for line in (root / lock).read_text().splitlines():
            if not line or line.startswith("#") or line == "-r requirements.lock":
                continue
            name, expected = line.split("==")
            actual = metadata.version(name)
            require(actual == expected, f"{name} {actual} installed, expected {expected}")
            print(f"  {name} {actual}")
    import numpy as np
    from PIL import Image

    pixels = np.arange(4, dtype=np.uint8).reshape(2, 2)
    require(Image.fromarray(pixels).getpixel((1, 1)) == 3, "Pillow array conversion failed")
    if study:
        import cv2
        import shapely
        from scipy.spatial import cKDTree

        require(cv2.countNonZero(pixels) == 3, "OpenCV array check failed")
        require(shapely.box(0, 0, 2, 1).area == 2, "Shapely area check failed")
        require(cKDTree(pixels).query([2, 3])[0] == 0, "SciPy spatial check failed")


def native(root, work, study):
    """Rebuild only in a fresh scratch folder. Ignore any checkout-local shared objects."""
    import numpy as np

    def compile_helper(tool, source, symbol, args):
        output = work / (symbol + ".so")
        subprocess.run([tool, "-O3", "-shared", "-fPIC", *args, root / source, "-o", output], check=True)
        func = getattr(ctypes.CDLL(str(output)), symbol)
        func.restype = None
        return func

    ptr, num = ctypes.c_void_p, ctypes.c_int
    raster = compile_helper("cc", "src/verify/visible_faces.c", "raster", [])
    raster.argtypes = [ptr, ptr, num, num, num, ptr, ptr]
    points = np.array([[-1., -1., 1.], [1., -1., 1.], [-1., 1., 1.]])
    face = np.arange(3, dtype=np.int32)
    depth = np.zeros((4, 4), np.float32)
    owner = np.full((4, 4), -1, np.int32)
    raster(points.ctypes.data, face.ctypes.data, 1, 4, 4, depth.ctypes.data, owner.ctypes.data)
    require(owner[3, 0] == 0 and depth[3, 0] == 1 and owner[0, 3] == -1, "C raster smoke test failed")
    if study:
        cast = compile_helper("clang++", PROBE, "cast3", ["-std=c++17"])
        cast.argtypes = [num, ptr, ptr, num, ptr, ptr, ptr, ptr]
        query = np.array([[-.5, -.5], [1., 1.]])
        z, index, slope = np.empty(2), np.empty(2, np.int32), np.empty(2)
        cast(1, face.ctypes.data, points.ctypes.data, 2, query.ctypes.data,
             z.ctypes.data, index.ctypes.data, slope.ctypes.data)
        require(index.tolist() == [0, -1] and z[0] == 1 and slope[0] == 0, "C++ surface smoke test failed")


def mac(executable, blender_version):
    require(platform.system() == "Darwin", "Run the Mac bundle check on macOS")
    binary = shutil.which(executable)
    require(binary, "Set BLENDER to the Blender executable")
    contents = Path(binary).resolve().parent.parent
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    require(info["CFBundleShortVersionString"] == blender_version, "Blender package and masterplan disagree")
    series = blender_version.rsplit(".", 1)[0]
    interpreter = contents / "Resources" / series / "python/bin/python3.13"
    code = "import platform,numpy; print(platform.python_version(),numpy.__version__)"
    installed = subprocess.check_output([interpreter, "-I", "-B", "-c", code], text=True).split()
    require(installed == [MAC_PYTHON, MAC_NUMPY], f"Unexpected bundled Python and NumPy versions {installed}")
    print(f"macOS {platform.mac_ver()[0]}, Blender {blender_version}, bundled Python {installed[0]}, NumPy {installed[1]}")
    for tool in ("make", "cc", "clang++"):
        print(subprocess.check_output([tool, "--version"], text=True).splitlines()[0])


def latest_receipt(root):
    folders = ("lake-reviews/job-*/receipt.json", "refinements/*/rtx/job-*/receipt.json")
    receipts = (p for pattern in folders for p in (root / "build").glob(pattern))
    latest = max((p for p in receipts if json.loads(p.read_bytes())["backend"] == "OPTIX"),
                 key=lambda p: p.stat().st_mtime_ns, default=None)
    require(latest, "No local OptiX review receipt found")
    return latest


def worker(report, request, blender_version):
    """Verify past worker evidence, independently of network availability."""
    require(report["request_sha256"] == hashlib.sha256(request).hexdigest(), "Worker request hash mismatch")
    job = json.loads(request)
    require(report["job"] == job["id"] and report["backend"] == job["backend"] == "OPTIX",
            "Wrong job or GPU backend")
    require(report["device"] == "NVIDIA GeForce RTX 4080", "Unexpected worker GPU")
    require(report["version"] == blender_version and report["build"] == BUILD, "Unexpected worker Blender build")
    require(job["batches"] and job["batches"].keys() == report["batches"].keys(), "Worker batch mismatch")
    for key, batch in job["batches"].items():
        receipt = report["batches"][key]
        require(receipt["scene"] == batch["digest"], "Worker scene hash mismatch")
        require(receipt["render_s"] and len(receipt["render_s"]) == len(batch["recipe"]["views"]),
                "Missing worker frame timings")
    print(f"Recorded OptiX review, Blender {blender_version} build {BUILD}. Current device availability untested.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=("host", "study", "mac", "worker"))
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if args.scope in ("host", "study"):
        study = args.scope == "study"
        packages(ROOT, study)
        with tempfile.TemporaryDirectory() as temp:
            native(ROOT, Path(temp), study)
        print("PASS locked packages and native helper smoke tests")
    else:
        version = json.loads((ROOT / "specs/masterplan.json").read_bytes())["blender_version"]
        if args.scope == "mac":
            mac(os.getenv("BLENDER", "blender"), version)
        else:
            file = args.receipt or latest_receipt(ROOT)
            worker(json.loads(file.read_bytes()), (file.parent / "bundle/job.json").read_bytes(), version)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, ImportError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Environment check failed. {error}") from None
