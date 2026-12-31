"""Recheck incremental receipts, including the exact builder scripts saved with a preview."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile, BadZipFile

from src import receipts
from .store import Study, require


def audit(db, revision):
    folder = db.folder(revision)
    archive = db.safe(folder / "preview-builder.zip")
    rows = []
    checked = {}
    for path in sorted(db.safe(folder / "provenance").glob("build-*.json")):
        data = receipts.read_receipt(db.safe(path))
        archived = []
        for group in ("inputs", "outputs"):
            for key, expected in data[group].items():
                local = db.safe(key)
                require(str(local.relative_to(db.root)) == key, f"Noncanonical receipt path {key}")
                before = receipts.signature(local)
                if key not in checked:
                    checked[key] = (before, receipts.describe(db.root, [local])[key])
                stamp, actual = checked[key]
                require(stamp == before, f"Input changed during verification {key}")
                if actual == expected:
                    continue
                # A historical builder can explain only Python input drift. Never extract
                # or execute archived code, and never relax the hashes of geometry or outputs.
                source = Path(key)
                require(group == "inputs" and source.parent == Path("src/incremental")
                        and source.suffix == ".py" and archive.is_file(),
                        f"Changed {group} file {key}")
                with ZipFile(archive) as package:
                    require(package.namelist().count(key) == 1, f"Missing or ambiguous source {key}")
                    require(package.getinfo(key).file_size == expected["bytes"] <= 1_000_000,
                            f"Different archived builder size {key}")
                    require(hashlib.sha256(package.read(key)).hexdigest() == expected["sha256"],
                            f"Different archived builder {key}")
                archived.append(key)
        rows.append(dict(receipt=str(path.relative_to(db.root)), inputs=len(data["inputs"]),
                         outputs=len(data["outputs"]), archived_inputs=archived))
    require(rows, f"No incremental receipts for {revision}")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    db = Study()
    for revision in args.names:
        for row in audit(db, revision):
            print(row["receipt"], "verified", row["inputs"], "inputs and", row["outputs"], "outputs")
            for key in row["archived_inputs"]:
                print("  Exact archived builder", key)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, BadZipFile) as exc:
        raise SystemExit(f"Incremental receipt check stopped. {exc}") from exc
