"""Score native controls with one immutable sample plan per view."""
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import __version__ as PILLOW

from src.incremental.store import geometry_hash
from src.storage import Estimate, preflight

from .evidence import BASE, FROZEN, MOUNTAINS, OUTPUT, RASTER, ROOT, inputs, observations, read, sha
from .metrics import evaluate, number
from .native import Scene, Visibility, corrected_q, validate_mesh
from .sightlines import ANCHOR, region, sightline


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode()).hexdigest()


def publish(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / "report.json"
        temp.write_text(json.dumps(record, allow_nan=False, ensure_ascii=False, separators=(",", ":")) + "\n")
        temp.replace(path)


def slug(name):
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,47}", name):
        raise ValueError(f"Invalid revision or run label {name!r}")
    return name


def plans(models, deltas, candidates):
    result = {}
    for key in models:
        if key in result:
            raise ValueError(f"Duplicate study {key}")
        slug(key)
        result[key] = ("packet", BASE / ("inputs" if key in ("J", "Q") else "") / key / "detail.npz")
    for key in deltas:
        if key.casefold() in {"j", "q"}:
            raise ValueError("J and Q are frozen inputs")
        if key in result and result[key][0] == "delta":
            raise ValueError(f"Duplicate delta {key}")
        result[slug(key)] = ("delta", ROOT / "build/incremental" / key / "delta.json")
    for candidate in candidates:
        name, _, file = candidate.partition("=")
        path = Path(file).resolve()
        if not path.is_relative_to(ROOT / "build") or path.suffix != ".npz":
            raise ValueError("Candidate must use NAME=build/path/to/detail.npz")
        if name in result or name in FROZEN:
            raise ValueError(f"Cannot override existing study {name}")
        result[slug(name)] = ("packet", path)
    labels = [k.casefold() for k in result]
    if any(k.upper() in FROZEN and k not in FROZEN for k in result):
        raise ValueError("Use the exact frozen study name or choose another label")
    if "Q" not in result or len(set(labels)) != len(labels) or len(result) < 2:
        raise ValueError("Require corrected Q, another model and distinct names")
    return result


def mesh_data(path):
    with np.load(path, allow_pickle=False) as packet:
        return {k: packet[k] for k in ("v", "f", "ids", "names")}


def geometry(key, mode, path):
    digest = sha(path)
    if mode == "delta":
        from src.incremental import triangles
        raw = triangles(key, "candidate")
        if key in FROZEN:
            # An existing name may be served by a delta only if it reconstructs that exact study.
            original = BASE / key / "detail.npz"
            if sha(original) != FROZEN[key] or geometry_hash(raw) != geometry_hash(mesh_data(original)):
                raise ValueError(f"{key} differs from its frozen scene")
    else:
        if key in FROZEN and digest != FROZEN[key]:
            raise ValueError(f"Changed frozen model {key}")
        raw = mesh_data(path)
    if digest != sha(path):
        raise ValueError(f"Geometry changed during scoring input read for {key}")
    g = validate_mesh(raw)
    if key == "Q":
        corrected_q(g)
    return g, dict(path=str(path.relative_to(ROOT)), sha256=digest,
                   geometry_sha256=geometry_hash(raw), mode=mode, corrected_stair=key == "Q")


def taxonomy(key, g, additions):
    original = key if key in FROZEN else "Z"
    path = BASE / f"measure/{original}-solid-pins.json"
    tags = read(path)["tags"][1:]
    names = g["names"].tolist()
    if key in FROZEN and [name for name, _ in tags] != names:
        raise ValueError(f"Inconsistent semantic map for {key}")
    labels = dict(tags)
    if key not in FROZEN:
        for model in ("Z2", "Q"):
            for label, code in read(BASE / f"measure/{model}-solid-pins.json")["tags"][1:]:
                labels.setdefault(label, code)
        for name, code in additions.items():
            if name in labels and labels[name] != code:
                raise ValueError(f"Cannot reassign atlas key {name}")
            if not isinstance(code, str) or not re.fullmatch("[A-Z0-9]{2,5}", code):
                raise ValueError(f"Expected a short atlas code for {name}")
            labels[name] = code
    return {k: labels[k] for k in names if k in labels}


def summary(rows, baseline):
    """Withhold improvements where two runs used different subsets of a trace."""
    template = rows[baseline]
    common = {k: v for k, v in template.items() if k not in ("count", "value", "mask", "worst")}
    values, counts, deltas, worst = {}, {}, {}, {}
    ref = template["value"]
    for model, sample in rows.items():
        if sample["expected"] != template["expected"]:
            raise ValueError("Measurement grids differ between candidates")
        value = sample["value"]
        comparable = value is not None and ref is not None and sample["mask"] == template["mask"]
        values[model], counts[model] = value, sample["count"]
        deltas[model] = number(value - ref) if comparable else None
        worst[model] = sample["worst"]
    return dict(**common, values=values, counts=counts, delta=deltas, worst=worst)


def compose(cameras, reports, provenance, controls, run):
    result = []
    for key, camera in cameras.items():
        if key == "reverse":
            notes = ["Winter B has no independent photograph. Only geometric controls apply."]
        elif camera.radial:
            notes = ["Radial ray experiment on the unchanged oriel photograph. Object IDs use nearest samples."]
        elif camera.role == "diagnostic":
            notes = ["Alternate camera on the same photograph. Keep its original camera as the control."]
        elif camera.role == "fitted":
            notes = ["Fitted camera. Some source marks informed the fit and cannot independently validate it."]
        else:
            notes = ["Fixed inspection frame. Alternative viewpoints do not replace it."]
        keys = reports["Q"][key]
        if any(record[key].keys() != keys.keys() for record in reports.values()):
            raise ValueError(f"Different measurement plan for {key}")
        measures = [summary({m: v[key][name] for m, v in reports.items()}, "Q") for name in keys]
        result.append(dict(id=key, name=camera.label, source=(f"reference/{camera.source}"
                           if key != "reverse" else None), size=list(camera.size),
                           camera=camera.role, metrics=measures, notes=notes))
    sources = {v["source"] for v in result if v["source"]}
    return dict(schema=1, generated_at=now(), run=run, baseline="Q", candidates=list(provenance),
                references=len(sources), views=result, provenance=provenance, controls=controls,
                notes=[
                    "Lower errors indicate closer agreement within one view. No overall rank or acceptance is inferred.",
                    "Native pixels, area or percentages. Deltas require matching samples. Missing measurements are unscored.",
                    "The full study uses 11 original PNGs and three field views. Crops and generated spring are dependent evidence.",
                    "Geometry omits instanced foliage, lighting and fog. Terrain profiles restore the frozen rear mountains.",
                ])


def calculate(args):
    variants = plans(args.models, args.delta, args.candidate)
    if not args.run and (args.views or not set(variants).issuperset(FROZEN)):
        raise ValueError("Choose --run NAME for a partial measurement, preserving the full scorecard")
    cameras, controls = inputs()
    if args.views:
        unknown = set(args.views).difference(cameras)
        if unknown:
            raise ValueError(f"Unknown views: {sorted(unknown)}")
        cameras = {k: cameras[k] for k in dict.fromkeys(args.views)}
    run = slug(args.run) if args.run else None
    folder = OUTPUT / "runs" / run if run else OUTPUT
    preflight(ROOT, "measure camera matches", Estimate(copies=15_000_000))
    scripts = ("native.py", "metrics.py", "evidence.py", "sightlines.py", "runner.py")
    for path in (RASTER, *(Path(__file__).parent / file for file in scripts)):
        controls[str(path.relative_to(ROOT))] = sha(path)
    digest = fingerprint(dict(inputs=controls, numpy=np.__version__, pillow=PILLOW, version=1))
    # A partial run without J still uses its frozen lawn mask. J's required hash
    # is already part of the code fingerprint, as are all frozen control hashes.
    if "below" in cameras and "J" not in variants:
        controls[str((BASE / "inputs/J/detail.npz").relative_to(ROOT))] = FROZEN["J"]
    if args.labels:
        if not args.labels.resolve().is_relative_to(ROOT / "build"):
            raise ValueError("Use a label file under build/")
        controls[str(args.labels.resolve().relative_to(ROOT))] = sha(args.labels)
    additions = read(args.labels) if args.labels else {}
    if not isinstance(additions, dict):
        raise ValueError("Custom labels must map mesh names to atlas codes")
    marks = observations()
    measurements, provenance = {}, {}
    cache_hits, complete, total = 0, 0, len(cameras) * len(variants)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        @lru_cache(None)
        def engine():
            return Visibility(RASTER, Path(temporary))

        @lru_cache(None)
        def mountains():
            return validate_mesh(mesh_data(MOUNTAINS))

        anchors = {}

        def fixed_mask(camera, label, scene, codes):
            key = camera.key
            if key not in anchors:
                origin = ANCHOR[key]
                if label != origin:
                    g, _ = geometry(origin, "packet", BASE / "inputs" / origin / "detail.npz")
                    scene = Scene(g, taxonomy(origin, g, {}))
                    codes = engine().project(scene, camera)
                anchors[key] = region(key, scene, codes)
            return anchors[key]

        for label, (mode, source) in variants.items():
            g, record = geometry(label, mode, source)
            labels = taxonomy(label, g, additions)
            record["atlas_sha256"] = fingerprint(labels)
            provenance[label] = record
            base_key = fingerprint([digest, record["geometry_sha256"], record["atlas_sha256"]])
            scene = Scene(g, labels)
            results = measurements[label] = {}
            for key, camera in cameras.items():
                print(f"{label} · {key} ({complete+1}/{total})", flush=True, end=" ")
                path = OUTPUT / "cache" / base_key / f"{key}.json"
                if path.exists() and not args.fresh:
                    cache = read(path)
                    if cache["proof"] != fingerprint([base_key, key, cache["data"]]):
                        raise ValueError(f"Invalid measurement cache {path}. Rerun with --fresh")
                    results[key] = cache["data"]
                    cache_hits += 1
                    print("reused")
                else:
                    codes = engine().project(scene, camera)
                    layers = None
                    if camera.source in {"ivy-turret.png", "ivy-turret-close.png", "night-towers-wide.png",
                                         "night-towers-close.png", "rear-winter.png"} and key != "reverse":
                        layers = engine().ridge(scene, camera, mountains())
                    rows = evaluate(camera, scene, codes, marks[camera.source], layers)
                    if key in ANCHOR:
                        row = sightline(key, scene, codes, fixed_mask(camera, label, scene, codes))
                        rows[row["id"]] = row
                    del codes
                    results[key] = rows
                    publish(path, dict(data=rows, proof=fingerprint([base_key, key, rows])))
                    print("measured")
                complete += 1
            del scene, g
    scorecard = compose(cameras, measurements, provenance, controls, run)
    for path, pin in controls.items():
        if sha(ROOT / path) != pin:
            raise ValueError(f"Input changed during run: {path}")
    for label, detail in provenance.items():
        if sha(ROOT / detail["path"]) != detail["sha256"]:
            raise ValueError(f"Model changed during run: {label}")
    target = folder / "latest.json"
    publish(target, scorecard)
    print(f"Scored {total} frames across {len(variants)} candidates, reused {cache_hits}. {target}")
    return scorecard
