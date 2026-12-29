# Offline health checks

For a reproducible host environment, use CPython 3.12.10 and install [the host lock](../requirements.lock) in a clean virtual environment. The pins require Python 3.12 or newer. The [study lock](../requirements-study.lock) includes the host pins and adds SciPy, Shapely and headless OpenCV. These files pin distribution versions. They do not identify platform-specific wheel bytes.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
make health
```

For reconstruction work, install `requirements-study.lock` in the same way and run `make health-study`. Keep host packages separate from Blender. Neither target launches Blender or accesses the network.

| Target | What it checks |
|---|---|
| `make health` | Host packages, native raster, synthetic failure cases and camera projections |
| `make health-study` | Host and study packages, native raster and C++ terrain probes |
| `make health-mac` | Local Blender bundle version, bundled Python and NumPy, Make and compilers |
| `make health-worker` | Most recently modified local OptiX review receipt, its staged request, Blender build, GPU class and scene records. Select a particular receipt with `RECEIPT=...` |
| `make check-walk` | Saved clean rear walk report against the pinned layout, masterplan, model, stairs, sockets and Hall approach. Reports verifier drift separately |
| `make check-r4` | Saved corrected Q, Z and Z2 reports, stair samples, local passages and swept gallery clearances. Set `R4_REPORTS` for a relocated study |
| `make check-studies` | Host regression tests independently of publication |
| `make check-reconstruction` | Verify source pins, install into temporary storage and compare Q, Z, Z2, 420 projection controls, 150 geometry groups per variant and night lighting. Add `PRIVATE_ROOT=.` for the local packet and tree check. |
| `make check-viewers` | Check active local R3 and R4 camera links and exercise their selectors with Node. |
| `make check-checkpoints` | Both existing publication checks, even if one fails |

The walk and R4 checks require the local study files. They verify saved measurements without new ray casts. The corrected Q court stair has a 0.266 m going. Preserving that trial geometry does not certify it against the 0.30 m production minimum. The original `make check` workflow is unchanged.

## Toolchain evidence

The tested Mac used macOS 27.2 arm64, GNU Make 3.81 and Apple clang 17.0.0. The native checks compile [visible_faces.c](../src/verify/visible_faces.c) with `cc -O3 -shared -fPIC` and [probe3.cpp](../studies/lake/reconstruction/r3/code/probe3.cpp) with `clang++ -O3 -shared -fPIC -std=c++17` in temporary storage. They load each fresh library and test known hit and miss coordinates.

Both Mac Metal and Windows OptiX receipts record Blender 5.3.1 build `6dba84d904e6`. The Mac bundle contains Python 3.13.13 and NumPy 2.3.4. Windows uses the Blender distribution’s bundled interpreter and NumPy. Historical receipts do not record Windows Python, NumPy, OS or driver versions. To inspect the bundled interpreter directly on Windows, run its `python.exe` with `-I -B -c "import sys,numpy; print(sys.version_info,numpy.__version__)"`. The receipt check confirms past work only. Live GPU checks remain in the [render workflow](render_worker.md).
