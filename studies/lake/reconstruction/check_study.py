"""Small numerical regressions for an installed archive. No Blender or image input."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import restore


def fingerprint(parts):
    """Hash each tagged solid in a canonical order at micrometre resolution."""
    import numpy as np
    value = hashlib.sha256()
    total = {"groups": len(parts), "vertices": 0, "faces": 0}
    for name, row in sorted(parts.items()):
        total["vertices"] += len(row["v"])
        total["faces"] += len(row["f"])
        value.update(name.encode() + b"\0")
        for key in ("v", "f", "mi"):
            arr = np.asarray(row[key])
            if key == "v":
                # Bias the half-way case by 0.1 nm before quantization.
                arr = np.rint(arr.astype(float) * 1.e6 + .0001)
            value.update(str(arr.shape).encode())
            value.update(arr.astype("<i8").tobytes())
        value.update(json.dumps([row["solids"], row["decor"], row["mats"]]).encode())
    return dict(total, digest=value.hexdigest())


def numeric_digest(data):
    """Compare fitted parameters rounded to eight decimal places."""
    def norm(value):
        if hasattr(value, "tolist"):
            value = value.tolist()
        if isinstance(value, dict):
            return {str(key): norm(entry) for key, entry in value.items()}
        if isinstance(value, (list, tuple)):
            return [norm(entry) for entry in value]
        if isinstance(value, float):
            return round(value, 8)
        return value
    raw = json.dumps(norm(data), sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_q(ref):
    import numpy as np
    import live19
    import proof19  # Include the historical post-build checks in the import test.
    pre = live19.sample19(None)
    old = live19.read(live19.R / "Lantern19/stairs19.json")
    require(set(pre) == set(old), "Stair route names changed")
    for key, lane in pre.items():
        np.testing.assert_allclose(lane["points"], old[key]["points"], atol=1.e-8, rtol=0)
    ground, ridge = live19.model15.plan15()
    require(numeric_digest([ground, ridge]) == ref["watershed_digest"], "R3 terrain plan changed")
    np.testing.assert_allclose(live19.ward17.site14(), live19.read(
        live19.R / "Lantern19/design.json")["south_court"], atol=1.e-8, rtol=0)
    print(f"Q matched {len(pre)} pre-correction routes, terrain parameters and southern court")


def check_z(ref, private_root):
    import numpy as np
    import packet4
    import climber10  # Exercise the R3 dependencies of the ivy generator.
    import keys4
    import sites4
    import site4
    import winter_saddle4
    import lantern4
    import curve6
    import portals4
    import section4
    from path4 import sw

    require(keys4.guide == restore.load(restore.HERE / "landmarks.json"), "Building key changed")
    require(len(keys4.guide) == 114, "Unexpected landmark count")
    require(keys4.code("P3_HighLantern", "J") == "HL" and keys4.code(
        "P3_HighLantern", "Z") == "JL", "Lantern and landing key collision")
    cams = site4.cams
    cams.update(site4.read(site4.M / "auxiliary-poses.json"))
    count, peak = 0, 0.
    for key, pose in cams.items():
        xy, xyz = map(np.array, zip(*pose["checks"]))
        projected = site4.uv(key, xyz)
        peak = max(peak, float(abs(projected - xy).max()))
        count += len(xy)
    require(len(cams) == 28 and count == 420 and peak < .012, "Camera control failure")
    distance = np.linalg.norm(site4.pose("ivynear")[:3] - site4.pose("ivyring")[:3])
    np.testing.assert_allclose(distance, ref["ivy_baseline_m"], atol=1.e-7, rtol=0)
    print(f"{count} projections over {len(cams)} cameras, largest error {peak:.8f} px")

    pre = np.array(site4.read(site4.R / "Lantern19/stairs19.json")["courtSteps"]["points"])
    np.testing.assert_allclose(np.diff(pre[:-1, 1]), .321, atol=1.e-9, rtol=0)
    pre[:-1, 1] = 153.23 + (pre[:-1, 1] - 153.23) * (.266 / .321)
    np.testing.assert_allclose(pre, ref["corrected_service_points"], atol=1.e-9, rtol=0)
    np.testing.assert_allclose(section4.service(), pre, atol=1.e-9, rtol=0)
    np.testing.assert_allclose(sw.L, ref["Z"]["candidate"]["gallery"]["curved_m"], atol=1.e-8, rtol=0)
    line = np.c_[sw.C[::5], np.full(len(sw.C[::5]), curve6.Z)]
    require(numeric_digest(line) == ref["gallery_path_digest"], "Gallery path changed")

    for grey, stem in ((True, "layout"), (False, "candidate")):
        parts = dict(curve6.build(grey).arrays())
        doors = dict(portals4.build(grey).arrays())
        require(not set(parts) & set(doors), "Portal name reused")
        parts.update(doors)
        actual = fingerprint(parts)
        require(actual == ref["gallery_solids"][stem], f"Gallery packet mismatch for {stem}")
        print(f"{stem} gallery and portals matched {actual['groups']} groups, {actual['faces']} faces")

    east = site4.read(site4.M / "east-finalists.json")[1]["param"]
    require(lantern4.remap("R3_Watch_Test", np.zeros((1, 3)))[2] is None, "Watch Tower survived")
    for label, target in [("Z", winter_saddle4.PLACEMENT), ("Z2", east)]:
        cfg = ref[label]["options"]
        np.testing.assert_allclose(target, cfg["placement"], atol=1.e-9, rtol=0)
        pts = np.array([[*lantern4.W, 56.], [*lantern4.W, 96.04]])
        moved, _, key = lantern4.remap("R3_WestLantern_Test", pts, key=cfg["placement"])
        expected = [[target[0], target[1], target[index]] for index in (5, 2)]
        np.testing.assert_allclose(moved, expected, atol=1.e-7, rtol=0)
        require(keys4.code(key, label) == "HL", f"High Lantern key changed for {label}")
        require(cfg["saddle"] == (label == "Z") and len(cfg["trees"]) == 6, "Wrong support or trees")

    old = site4.read(site4.N / "r4_roof.json")["views"]
    final = site4.read(site4.N / "r4_sites.json")["views"]
    for i in (0, 1):
        lamps = sites4.site_lamps(old[i]["lamps"], chamber=bool(i))
        np.testing.assert_allclose(lamps, final[i]["lamps"], atol=1.e-7, rtol=0)
    require(final[0]["lamps"] == final[1]["lamps"][:69] + final[1]["lamps"][70:],
            "The two night views disagree on permanent lamps")
    print("Matched 266 mm stair, both High Lantern sites, keys and 71 permanent night lights")

    if private_root is not None:
        import pocket4
        root = private_root.resolve()
        expected = restore.load(restore.HERE / "requirements.json")["packet"]
        for name in ("build/lake/recon4/inputs/Q/detail.npz", "build/lake/recon4/measure/six-pairs.npz"):
            record = next(x for x in expected if x["path"] == name)
            data = restore.child(root, name)
            require(data.is_file() and restore.digest(data) == record["sha256"], f"Missing or changed {name}")
        # Point only the Q and tree array readers at private data, keeping all code and fits here.
        assets = root / "build/lake/recon4"
        site4.I = assets / "inputs"
        pocket4.M = assets / "measure"
        for label in ("Z", "Z2"):
            actual = json.loads(json.dumps(packet4.design(label), default=lambda a: a.tolist()))
            require(numeric_digest(actual) == numeric_digest(ref[label]["options"]),
                    f"Design changed for {label}")
        print("Recomputed Z and Z2 options from Q, including all six tree placements")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", help="Checkout where restore.py installed the archive")
    parser.add_argument("--scratch", action="store_true", help="Check a temporary clean install")
    parser.add_argument("stage", nargs="?", choices=("q", "z"))
    parser.add_argument("--private", type=Path, help="Optional root containing Q and plant arrays to verify")
    args = parser.parse_args()
    if args.scratch:
        if args.root or args.stage:
            parser.error("Use --scratch without a positional root or stage")
        with tempfile.TemporaryDirectory(prefix="castle-check-") as folder:
            scratch = Path(folder).resolve()
            restore.install(restore.plan(scratch, restore.manifest()))
            command = [sys.executable, "-B", str(Path(__file__).resolve()), str(scratch)]
            if args.private is not None:
                command.extend(["--private", str(args.private.resolve())])
            subprocess.run(command, check=True)
        return
    if args.root is None:
        parser.error("Pass an installed root or --scratch")
    root = args.root.resolve()
    if not args.stage:
        missing = restore.plan(root, restore.manifest())
        require(not missing, f"Install the archive first. Missing {len(missing)} files")
        for stage in ("q", "z"):
            cmd = [sys.executable, "-B", str(Path(__file__).resolve()), str(root), stage]
            if args.private is not None:
                cmd.extend(["--private", str(args.private.resolve())])
            subprocess.run(cmd, check=True)
        return
    for key in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS",
                "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENCV_FOR_THREADS_NUM", "BLIS_NUM_THREADS"):
        os.environ[key] = "1"
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(root), str(root / "src"), str(root / "build/lake/recon3/code")]
    if args.stage == "z":
        sys.path.insert(0, str(root / "build/lake/recon4/code"))
    reference = restore.load(restore.HERE / "measurements.json")
    if args.stage == "q":
        check_q(reference)
    else:
        check_z(reference, args.private)


if __name__ == "__main__":
    main()
