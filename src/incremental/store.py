"""Array store shared by host Python and Blender. No Blender import or scene save."""

from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import tempfile

import numpy as np

from src import receipts

FORMAT = "castle-delta-v1"
STEMS = {"layout": "grey", "candidate": "detail"}
ROOT = Path(__file__).resolve().parents[2]
STUDY = Path("build/lake/recon4")
PINS = Path("studies/lake/reconstruction/requirements.json")
CONTROL = "R3_EastGable_Stooping"
DETAIL_ONLY = ("FOL_", "STUDY_Foliage_", "STUDY_Ground_ValleyCanopy", "STUDY_ValleyAir",
               "STUDY_Slate_", "STUDY_Ascent_FOL_", "STUDY_Timber_", "STUDY_Iron_", "STUDY_Masonry_")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def read(path):
    def unique(pairs):
        data = dict(pairs)
        require(len(data) == len(pairs), f"Duplicate keys in {path}")
        return data

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def label(name):
    require(isinstance(name, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,39}", name)
            and name.lower() not in {"q", "j", "objects", "recipes", "provenance"},
            f"Invalid or reserved revision name {name!r}")
    return name


def publish(path, raw):
    """Install only complete files. A repeat may reuse identical bytes, never replace them."""
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent) as d:
            tmp = Path(d) / "payload"
            tmp.write_bytes(raw)
            tmp.chmod(0o444)
            try:
                os.link(tmp, path)
            except FileExistsError:
                pass
    require(path.is_file() and not path.is_symlink() and path.read_bytes() == raw,
            f"Conflicting or damaged immutable file {path}")


def geometry_hash(g):
    """Includes dtype and order. Vertex welding or changes in face ownership invalidate it."""
    h = sha256()
    for key in ("names", "ids", "v", "f"):
        array = np.ascontiguousarray(g[key])
        h.update(canonical([key, array.shape, array.dtype.str]))
        h.update(array.view(np.uint8))
    return h.hexdigest()


def split(g):
    """Invert evaluated_triangles, retaining original per-object topology and vertex order."""
    v, f, ids, names = (g[k] for k in ("v", "f", "ids", "names"))
    require(v.dtype == np.float32 and v.shape == (len(v), 3) and np.isfinite(v).all()
            and f.dtype == np.int32 and f.shape == (len(ids), 3)
            and ids.dtype == np.int64 and ids.ndim == 1 and ids.size
            and ids.min() == 0 and ids.max() == len(names) - 1 and np.all(ids[1:] >= ids[:-1])
            and names.dtype.kind == "U" and names.tolist() == sorted(set(names.tolist())),
            "Expected sorted evaluated triangles")
    sections = np.bincount(ids)
    require(np.all(sections), "Structural mesh without faces")
    start = end = 0
    groups = {}
    for name, count in zip(names.tolist(), sections, strict=True):
        block = f[start:start + count]
        start += count
        require(block.min() == end, f"Discontinuous vertex range for {name}")
        stop = int(block.max()) + 1
        groups[name] = (v[end:stop], block - end)
        end = stop
    require(end == len(v), "Unexpected trailing or absent vertices")
    return groups


def join(groups):
    require(groups, "Empty structural model")
    names = sorted(groups)
    vertices, faces, counts = [], [], []
    offset = 0
    for name in names:
        v, f = groups[name]
        vertices.append(v)
        faces.append(f + offset)
        counts.append(len(f))
        offset += len(v)
    return {"names": np.array(names), "ids": np.repeat(np.arange(len(names), dtype=np.int64), counts),
            "v": np.concatenate(vertices).astype(np.float32, copy=False),
            "f": np.concatenate(faces).astype(np.int32, copy=False)}


def mesh_checked(arrays, slots):
    v, f, mi = (arrays[key] for key in ("v", "f", "mi"))
    require(v.dtype in (np.float32, np.float64) and v.shape == (len(v), 3)
            and len(v) and np.isfinite(v).all(), "Invalid mesh vertices")
    require(f.dtype == np.int32 and f.ndim == 2 and f.shape[1] == 3 and len(f)
            and f.min() >= 0 and f.max() < len(v), "Invalid mesh faces")
    require(mi.dtype == np.int32 and mi.shape == (len(f),) and mi.min() >= 0 and mi.max() < slots,
            "Invalid material indices")


def payloads(layer):
    return {row["blob"] for row in layer["write"].values() if "blob" in row} | set(layer["structure"].values())


class Study:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        self.output = self.safe("build/incremental")
        self.study = self.safe(STUDY)
        self.pins = {r["path"]: r["sha256"] for r in read(self.safe(PINS))["packet"]}
        self.checked = {}

    def safe(self, name):
        path = self.root / name
        require(path.is_relative_to(self.root) and path.resolve() == path, f"Unsafe path {path}")
        return path

    def folder(self, name):
        return self.safe(self.output / label(name))

    def control(self, stem, kind):
        key = {"blend": f"inputs/Q/{stem}.blend", "raw": f"measure/raw-{stem}.json",
               "arrays": f"inputs/Q/{STEMS[stem]}.npz"}[kind]
        path = self.safe(STUDY / key)
        expected = self.pins[str(path.relative_to(self.root))]
        current = receipts.signature(path)
        if self.checked.get(path) != current:
            require(self.digest(path) == expected, f"Frozen Q input changed {path}")
            self.checked[path] = current
        return path

    def digest(self, path):
        name = str(self.safe(path).relative_to(self.root))
        return receipts.describe(self.root, [self.root / name])[name]["sha256"]

    def pool(self, digest):
        require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest), "Bad object key")
        return self.safe(self.output / "objects" / (digest + ".npz"))

    def put(self, **arrays):
        require(all(x.dtype.kind in "biuf" for x in arrays.values()), "A payload must be numerical")
        buf = io.BytesIO()
        np.savez_compressed(buf, **dict(sorted(arrays.items())))
        data = buf.getvalue()
        key = sha256(data).hexdigest()
        publish(self.pool(key), data)
        return key

    def get(self, key):
        path = self.pool(key)
        data = path.read_bytes()
        require(sha256(data).hexdigest() == key, f"Corrupt object {path.name}")
        with np.load(io.BytesIO(data), allow_pickle=False) as arrays:
            return dict(arrays)

    def layers(self, name):
        seen, chain = set(), []
        expected = None
        while name:
            require(name not in seen, "Circular incremental dependency")
            seen.add(name)
            row = read(self.folder(name) / "delta.json")
            digest = row.pop("sha256")
            require(digest == fingerprint(row) and (expected is None or digest == expected)
                    and row["format"] == FORMAT and row["name"] == name
                    and set(row["models"]) == set(STEMS), f"Wrong or damaged manifest {name}")
            row["sha256"] = digest
            for stem, model in row["models"].items():
                pin = self.pins[str(STUDY / "inputs/Q" / (stem + ".blend"))]
                require(model["base_sha256"] == pin, f"Wrong Q base for {name}/{stem}")
            chain.append(row)
            name, expected = row["parent"], row["parent_sha256"]
            require(bool(name) == bool(expected), "Incomplete parent pin")
        require(chain and chain[-1]["name"] in ("Z", "Z2"), "Missing root study")
        return chain[::-1]

    def manifest(self, name):
        return self.layers(name)[-1]

    def save(self, name, models, inputs, parent=None):
        """The manifest is the commit point. Each name can denote only one immutable edit."""
        folder = self.folder(name)
        bases = [self.control(stem, kind) for stem in STEMS for kind in ("blend", "raw", "arrays")]
        data = dict(format=FORMAT, name=name, parent=parent and parent["name"],
                    parent_sha256=parent and parent["sha256"], models=models)
        data["sha256"] = fingerprint(data)
        path = folder / "delta.json"
        objects = {self.pool(key) for layer in models.values() for key in payloads(layer)}
        if self.root == ROOT:
            generator = "recipe.py" if parent else "reconstruction.py"
            inputs = [*inputs, Path(__file__), Path(__file__).with_name(generator)]
        publish(path, canonical(data) + b"\n")
        receipts.record(self.root, folder, "build", [*inputs, self.safe(PINS), *bases], [path, *objects])
        return data

    def arrays(self, name, stem):
        """Reconstruct each ancestor from immutable Q. The 0.266 m correction lives in the root layer."""
        chain = self.layers(name)
        with np.load(self.control(stem, "arrays"), allow_pickle=False) as src:
            groups = split(src)
        for row in chain:
            change = row["models"][stem]
            self.update(groups, change)
            result = join(groups)
            require(geometry_hash(result) == change["geometry_sha256"],
                    f"Triangle replay failed for {row['name']}/{stem}")
        return result

    def update(self, groups, change):
        for name in change["remove"]:
            groups.pop(name, None)
        for name, op in change["write"].items():
            if op["op"] == "move" and name in groups:
                v, f = groups[name]
                groups[name] = ((v.astype(np.float64) + op["delta"]).astype(np.float32), f)
        for name, key in change["structure"].items():
            mesh = self.get(key)
            groups[name] = (mesh["v"].astype(np.float32, copy=False), mesh["f"])

    def verify(self, name):
        """Recheck all persistent mesh payloads, including detail objects excluded from scoring."""
        chain = self.layers(name)
        for stem in STEMS:
            self.control(stem, "blend")
            self.control(stem, "raw")
            for row in chain:
                for key in payloads(row["models"][stem]):
                    require(self.digest(self.pool(key)) == key, f"Damaged geometry payload {key}")
            self.arrays(name, stem)
        return chain[-1]

    def status(self):
        """Small derived index. Incomplete edits and Blender staging folders stay out of it."""
        entries, pool = [], set()
        manifests = 0
        self.output.mkdir(exist_ok=True, parents=True)
        for path in sorted(self.output.glob("*/delta.json")):
            name = path.parent.name
            current = self.manifest(name)
            models = current["models"].values()
            blobs = {self.pool(k) for layer in models for k in payloads(layer)}
            pool.update(blobs)
            manifests += path.stat().st_size
            previews = []
            if self.safe(path.parent / "preview/result.json").is_file():
                for stem in STEMS:
                    p = self.safe(path.parent / "preview" / f"{stem}.blend")
                    if p.is_file():
                        previews.append(str(p.relative_to(self.root)))
            row = dict(name=name, parent=current["parent"] or "Q",
                       manifest=str(path.relative_to(self.root)), previews=previews,
                       state="preview" if len(previews) == 2 else "stored",
                       preview_bytes=sum((self.root / n).stat().st_size for n in previews),
                       delta_bytes=path.stat().st_size + sum(p.stat().st_size for p in blobs),
                       scene_bytes=sum(c["scene_bytes"] for c in models),
                       changed=sum(len(c["write"]) for c in models),
                       removed=sum(len(c["remove"]) for c in models), reused=sum(c["reused"] for c in models))
            entries.append(row)
        status = dict(format=FORMAT, updated_at=datetime.now(timezone.utc).isoformat(), base="Q",
                      delta_bytes=manifests + sum(p.stat().st_size for p in pool),
                      scene_bytes=sum(r["scene_bytes"] for r in entries),
                      preview_bytes=sum(r["preview_bytes"] for r in entries), variants=entries)
        with tempfile.TemporaryDirectory(dir=self.output) as tmp:
            out = Path(tmp) / "status.json"
            out.write_bytes(canonical(status) + b"\n")
            os.replace(out, self.safe(self.output / "status.json"))
        return status


def triangles(name, stem="candidate", *, root=ROOT):
    """Build the measured review arrays in memory. No temporary full-scene or .npz outputs."""
    return Study(root).arrays(name, stem)
