# Gothic Hilltop Castle

Z2 is the working layout for a metre-scale Gothic campus in Blender. The route from the lawn to the Great Hall is the main circulation check. Building placements and camera fits are provisional.

## Source and local inputs

The public repository contains the reconstruction code, masterplan, building names and input checksums. Keep the photographs, Blender files, geometry arrays and generated reports local. The earlier campus and lake work is preserved in Git history.

Run `make check` or `python3 -B src/z2/check.py` with Python 3.12. A source checkout can check code and public inputs. Rebuilding requires the matching private files.

For a new machine, copy `data/`, `model/inputs/` and `model/review/` from the trusted Z2 v3 checkout into the same relative paths in a fresh clone. Alternatively, clone the local `Z2.bundle` into a separate folder and take those three directories from there. The private inputs include the corrected Q scenes, Z2 mesh edits, 14 reference images and two linked inspection rigs. Keep the generated `model/Z2/` folder out of a fresh build.

```sh
python3 -B src/z2/check.py --require-local
```

## Rebuild and inspect

Use Blender 5.3.1 build `6dba84d904e6` with bundled Python and NumPy. Use one Blender process per machine and reserve the shared queue first on project machines. The Windows worker uses RTX 4080 OptiX. The Mac uses Metal. Stop on GPU errors.

```powershell
$env:WORKERS='1'
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/z2/rebuild.py
```

On a standalone Mac use the following invocation. For the shared Mac, use the existing queue wrapper with the absolute path to this checkout's rebuild script.

```sh
WORKERS=1 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/z2/rebuild.py
```

The build applies Z2 changes to the baked Q geometry and reopens both standalone files. A successful run writes `model/Z2/verified.json` after checking geometry, materials, the 825-point walk, sockets and camera projections.

| View | Standalone scene | Linked reference views |
| --- | --- | --- |
| Layout | `model/Z2/layout.blend` | `model/review/linked/Z2-layout-link.blend` |
| Detail | `model/Z2/candidate.blend` | `model/review/linked/Z2-candidate-link.blend` |

Keep the relative layout intact. Each inspection file contains 28 camera views. Work on separate copies to preserve the baseline.
