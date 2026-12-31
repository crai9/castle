"""Compare frozen R4 camera views against photographed landmarks without rendering."""
import argparse
from pathlib import Path
from subprocess import CalledProcessError
import sys
from zipfile import BadZipFile

from .runner import calculate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=["J", "Q", "Z", "Z2"],
                        help="Revision folders under recon4. Include Q.")
    parser.add_argument("--delta", action="append", default=[], metavar="NAME",
                        help="Read incremental geometry directly from memory under this name")
    parser.add_argument("--candidate", action="append", default=[], metavar="NAME=NPZ",
                        help="Add evaluated detail triangles from a packet under build/")
    parser.add_argument("--labels", type=Path, help="JSON object mapping new mesh names to atlas codes")
    parser.add_argument("--views", nargs="+", help="One or more comparison frame IDs, requires --run NAME")
    parser.add_argument("--run", help="Write a named scorecard beside the default full comparison")
    parser.add_argument("--fresh", action="store_true", help="Recompute every requested measurement")
    try:
        calculate(parser.parse_args())
    except (BadZipFile, CalledProcessError, KeyError, OSError, RuntimeError, ValueError) as error:
        print(f"Scoring stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
