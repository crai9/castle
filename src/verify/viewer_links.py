"""Offline camera link migration for the two private reconstruction viewers.
Plan and check read only. Apply is explicit and never rewrites a generator or a frozen template.
"""

import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import sys
import subprocess
from urllib.parse import unquote, urlsplit

import numpy as np

if __package__:
    from . import linked_cameras as cameras
elif Path(__file__).with_name("linked_cameras.py").is_file():
    import linked_cameras as cameras
else:
    sys.path.insert(0, str(Path.cwd()))
    from src.verify import linked_cameras as cameras

ROOT = cameras.ROOT
R3 = ROOT / "build/lake/recon3"
R4 = ROOT / "build/lake/recon4"
PAGES = (R3 / "index.html", R4 / "compare.html")
require = cameras.require
load = cameras.load
STEMS = ("candidate", "layout")
BEGIN = "const DB="
END = ";\nconst $"


def rel(path, home):
    return Path(os.path.relpath(path, home)).as_posix()


def local(home, url):
    loc = urlsplit(url)
    part = unquote(loc.path)
    require(not (loc.netloc or loc.scheme or Path(part).is_absolute() or "\\" in part),
            f"Unexpected non-local URL {url}")
    path = (home / part).resolve()
    require(path.is_relative_to(ROOT), f"File outside the project {url}")
    return path


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("src", "href") and v and not v.startswith("#"):
                self.urls.add(v)


def active_links(text, db):
    page = Links()
    page.feed(text)
    urls = page.urls
    for scene in db["scenes"].values():
        for key in ("test", "control", "layout", "candidate", "layoutRig", "candidateRig", "layoutProof", "candidateProof"):
            if scene.get(key):
                urls.add(scene[key])
    for frame in db["frames"].values():
        urls.add(frame["thumb"])
        if frame.get("src"):
            urls.add(frame["src"])
        if frame.get("ref"):
            urls.add(frame["ref"][0])
        for group in frame["models"].values():
            for entry in group.values():
                if isinstance(entry, list) and entry and isinstance(entry[0], str):
                    urls.add(entry[0])
    urls.update(url for _, url in db["links"])
    return urls


def parse(text):
    require(text.count(BEGIN) == 1 and text.count(END) == 1, "Unexpected comparison template")
    pre, data = text.split(BEGIN)
    encoded, after = data.split(END)
    db = json.loads(encoded)
    mark = '"scenes":'
    require(encoded.count(mark) == 1, "Missing unique scene table")
    pos = encoded.index(mark) + len(mark)
    scenes, end = json.JSONDecoder().raw_decode(encoded, pos)
    require(scenes == db["scenes"], "Wrong scene table")
    return pre + BEGIN + encoded[:pos], db, encoded[end:] + END + after


def encode(scenes, page):
    # R3 serializes non-ASCII characters as escapes. R4 uses literal UTF-8.
    return json.dumps(scenes, ensure_ascii=(page.parent == R3), allow_nan=False,
                      separators=(",", ":")).replace("</", "<\\/")


def controls(suffix):
    """Restrict UI changes to the rig label and the two audit links."""
    start = " const useLayout=style==='grey'"
    end = " $('params').textContent=fr.type"
    require(suffix.count(start) == 1 and suffix.count(end) == 1, "Unknown renderer controls")
    left, body = suffix.split(start)
    old, right = body.split(end)
    require(" $('rig').href=rig||m[useLayout?'layout':'candidate']" in old and
            " const m=DB.scenes[rhs],rig=m[(useLayout?'layout':'candidate')+'Rig']" in old,
            "Unexpected model selection semantics")
    area = """
 const m=DB.scenes[rhs],rig=m[(useLayout?'layout':'candidate')+'Rig']
 const stem=useLayout?'layout':'candidate',physical=m[stem+'Frames']?.includes(key)
 $('rig').textContent=rig?(physical?'Camera rig ↗':'Model rig ↗'):(useLayout?'Layout ↗':'Scene ↗')
 $('rig').href=rig||m[useLayout?'layout':'candidate']
 $('rig').title=rig?((physical?'Choose '+fr.scene+' in Blender. ':'This view has no camera in this rig. ')+(m[stem+'External']?'Keep the linked model and photographs together.':'The photographs are packed.')):'Open '+cname(rhs)+' in Blender'
"""
    suffix = left + start + area + end + right
    suffix = suffix.replace("link(m.candidateRig,'Rig · detail')",
                            "link(m.candidateRig,m.candidateExternal?'Linked rig · detail':'Rig · detail')")
    suffix = suffix.replace("link(m.layoutRig,'Rig · greybox')",
                            "link(m.layoutRig,m.layoutExternal?'Linked rig · greybox':'Rig · greybox')")
    suffix = suffix.replace("link(m.candidateProof,'Camera audit')",
                            "link(m.candidateProof,'Detail audit')+link(m.layoutProof,'Layout audit')")
    require("link(m.layoutProof,'Layout audit')" in suffix, "Missing rig audit section")
    return suffix


def match_views(legacy, linked):
    require(legacy["source_sha256"] == linked["source_sha256"] and
            legacy["linked_objects"] == linked["objects"], "Linked model identity or object count differs")
    require(list(legacy["views"]) == list(linked["views"]), "Changed camera set or order")
    for k, v in legacy["views"].items():
        other = linked["views"][k]
        require(all(v[field] == other[field] for field in ("camera", "scene", "size", "has_plate", "samples")),
                f"Changed scene or background in {k}")
        require(other["max_error_px"] < .01, f"Invalid linked camera fit for {k}")
        a, b = np.array(v["matrix"]), np.array(other["matrix"])
        require(a.shape == b.shape == (4, 4) and np.max(np.abs(a - b)) <= 1e-6, f"Changed matrix for {k}")


def verify_frame(frame, view, witness):
    require(frame["scene"] == witness["scene"] == view["name"]
            and frame["id"] == witness["camera"] == view["id"]
            and frame["native"] == witness["size"] == view["size"]
            and bool(frame.get("ref")) == witness["has_plate"] == view["with_background"]
            and frame["pose"] == view["pose"], f"Unrelated physical camera for {view['name']}")
    cameras.matrix_check(view["checks"], witness["matrix"], witness["size"])


def decks():
    deck = {}
    for f in (R4 / "inputs/poses.json", R4 / "measure/closer.json", R4 / "measure/auxiliary-poses.json"):
        deck.update(load(f))
    return deck


def packed_path(home, scene, stem):
    """Follow the receipt even when a regenerated page lost its recon3 prefix on a retired .blend."""
    proof = local(home, scene[stem + "Proof"])
    require(proof.parent.name in ("linked", "cameras") and proof.parent.parent.name == "review"
            and proof.parent.parent.parent in (R3, R4), f"Unknown rig source {proof}")
    packed = proof.parent.parent / "cameras" / (proof.stem.removesuffix("-link") + ".json")
    require(Path(scene[stem + "Rig"]).stem == proof.stem, f"Mismatched rig link and receipt {proof}")
    return packed


class Audit:
    def __init__(self, require_linked=False):
        self.require_linked = require_linked
        self.deck = decks()
        self.checked = {}
        self.proofs = {}

    def sha(self, path):
        path = path.resolve()
        stat = path.stat()
        key = (path, stat.st_size, stat.st_mtime_ns)
        if key not in self.checked:
            self.checked[key] = cameras.sha(path)
        return self.checked[key]

    def valid_rig(self, old_path, selected, model):
        key = (old_path, selected, model)
        if key in self.proofs:
            return self.proofs[key]
        old = load(old_path)
        proof = load(selected)
        actual = selected.with_suffix(".blend")
        require(actual.name == proof["file"] and self.sha(actual) == proof["sha256"],
                f"Stale or mismatched rig {actual}")
        require(cameras.source_for(old_path, old) == model and self.sha(model) == old["source_sha256"],
                f"Packed receipt belongs to another model {model}")
        if selected == old_path:
            require(not self.require_linked, f"Still uses a packed rig {old_path}")
        else:
            match_views(old, proof)
            require(cameras.resolve(proof["source"], selected.parent) == model, f"Incorrect model path in {selected}")
            if proof.get("format") == cameras.FORMAT:
                inputs = proof["inputs"]
                require(inputs["legacy"]["sha256"] == old["sha256"] and
                        inputs["receipt"]["sha256"] == self.sha(old_path)
                        and inputs["model"]["sha256"] == old["source_sha256"],
                        f"Receipt provenance mismatch {selected}")
                require(proof["first"] in proof["views"] and set(proof["views"]) == set(proof["signatures"]),
                        f"Missing view signatures {selected}")
                source_files = {k: cameras.resolve(v["file"], selected.parent) for k, v in inputs["images"].items()}
                require(all(self.sha(source_files[k]) == v["sha256"] for k, v in inputs["images"].items()),
                        f"Missing or changed image in {selected}")
            else:
                require(selected.parent == R4 / "review/linked", f"Unknown linked receipt format {selected}")
                source_files = {v["source"]: R4 / "inputs/ref" / v["source"]
                                for k, v in self.deck.items() if k in proof["views"] and v["with_background"]}
            for k, row in proof["views"].items():
                v = self.deck[k]
                if row["has_plate"]:
                    require(row.get("image", v["source"]) == v["source"] and
                            self.sha(source_files[v["source"]]) == v["sha256"], f"Wrong photograph for {k}")
        self.proofs[key] = proof
        return proof

    def prepare(self, page, text, update):
        before, db, after = parse(text)
        home = page.parent
        summary = Counter()
        rows = []
        for tag, scene in db["scenes"].items():
            for stem in STEMS:
                model = local(home, scene[stem])
                require(self.sha(model) == scene[stem + "Hash"], f"Unexpected model hash for {model}")
                if not scene.get(stem + "Proof"):
                    require(not scene.get(stem + "Rig"), f"Rig without a receipt {tag}/{stem}")
                    summary["plain"] += 1
                    continue
                old = packed_path(home, scene, stem)
                linked = old.parent.parent / "linked" / (old.stem + "-link.json")
                current = local(home, scene[stem + "Proof"])
                selected = linked if update and linked.is_file() else current
                require(selected in (old, linked), f"Unexpected link target {selected}")
                proof = self.valid_rig(old, selected, model)
                external = selected == linked
                frames = list(proof["views"])
                require(scene.get("rigSize") == len(frames), f"Changed rig size for {tag}/{stem}")
                for name, witness in proof["views"].items():
                    frame = db["frames"][name]
                    entry = self.deck[name]
                    verify_frame(frame, entry, witness)
                    if entry["with_background"]:
                        require(self.sha(local(home, frame["ref"][0])) == entry["sha256"],
                                f"Unmatched viewer original {name}")
                values = {"Rig": rel(selected.with_suffix(".blend"), home), "Proof": rel(selected, home),
                          "Frames": frames, "External": external}
                for name, v in values.items():
                    key = stem + name
                    if update:
                        scene[key] = v
                    elif key in scene or name in ("Rig", "Proof") or external:
                        require(scene.get(key) == v, f"Incorrect {tag} {key}")
                rows.append(dict(model=tag, kind=stem, receipt=values["Proof"], views=len(frames),
                                 sha256=proof["sha256"], linked=external))
                summary["linked" if external else "packed"] += 1
                summary["matrices"] += len(frames)
        result = before + encode(db["scenes"], page) + controls(after) if update else text
        urls = active_links(result, db)
        missing = sorted(url for url in urls if not local(home, url).is_file())
        require(not missing, f"Broken links in {page.name} {missing[:8]}")
        s = dict(page=rel(page, ROOT), total_paths=len(urls), changed=result != text, counts=dict(summary),
                 old_sha256=hashlib.sha256(text.encode()).hexdigest(), sha256=hashlib.sha256(result.encode()).hexdigest(),
                 rig_links=rows)
        return result, s


def exercise(page, before, after):
    script = Path(__file__).with_name("viewer_test.js")
    inputs = json.dumps(dict(page=page.as_uri(), before=before, after=after))
    process = subprocess.run(["node", str(script)], input=inputs, stdout=subprocess.PIPE, text=True, check=True)
    return json.loads(process.stdout)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("plan", "check", "apply"), nargs="?", default="plan")
    cli.add_argument("--require-linked", action="store_true", help="Reject any remaining packed rig links.")
    cli.add_argument("--report", type=Path, help="Optional JSON audit, written only when explicitly requested.")
    cli.add_argument("--exercise-js", action="store_true", help="Use Node to compare the viewer selection controls in memory.")
    args = cli.parse_args(argv)
    require(not args.report or not os.path.lexists(args.report), "Choose a new report filename")
    audit = Audit(args.require_linked)
    results = {}
    for page in PAGES:
        text = page.read_bytes().decode("utf-8")
        proposed, row = audit.prepare(page, text, args.mode != "check")
        if args.mode != "check":
            audit.prepare(page, proposed, False)
            again, _ = audit.prepare(page, proposed, True)
            require(again == proposed, "Second migration pass would change the page")
        print(row["page"], row["counts"], "links", row["total_paths"], "would change", row["changed"], flush=True)
        if args.exercise_js:
            row["javascript"] = exercise(page, text, proposed)
            print("offline controls", row["javascript"], flush=True)
        results[page] = text, proposed, row
    if args.mode == "apply":
        require(all(p.read_bytes() == old.encode() for p, (old, _, _) in results.items()), "Page changed during validation")
        for page, (old, proposed, _) in results.items():
            if old != proposed:
                stage = page.with_name("." + page.name + ".links-" + str(os.getpid()))
                with stage.open("xb") as out:
                    out.write(proposed.encode())
                os.replace(stage, page)
            require(page.read_bytes() == proposed.encode(), f"Readback differs for {page}")
    if args.report:
        with args.report.open("x", encoding="utf-8") as out:
            json.dump([row for _, _, row in results.values()], out, indent=2)
            out.write("\n")


if __name__ == "__main__":
    main()
