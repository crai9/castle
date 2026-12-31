# Z2 private reconstruction

This single-revision checkout includes the corrected Q base scenes, frozen Z2 mesh changes, material and assembly code, 14 private references, two linked inspection rigs and independent checks from the original Z2 pair. Keep it private. The original Z2 models and earlier studies are unnecessary for this rebuild. It starts from baked Q geometry. It does not regenerate Q from architectural parameters.

Clone into a new directory. Use Git and Blender 5.3.1 build `6dba84d904e6` with bundled Python and NumPy. The Windows example assumes the dedicated RTX 4080 worker. Reserve the shared queue first on a commissioned machine. Leave the lock and existing checkouts alone.

```powershell
git clone .\Z2.bundle castle
Set-Location castle
$env:WORKERS='1'
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/z2/rebuild.py
```

On a separate Mac with Metal, use the equivalent single Blender invocation with WORKERS=1. From the primary Mac workspace use its queue wrapper with the absolute script path in this clone.

A passing run writes `model/Z2/verified.json` after rebuilding and reopening both standalone models, checking the walk, sockets, object data and camera projections. Open `model/Z2/layout.blend` or `model/Z2/candidate.blend`. For inspection open either file in `model/review/linked/` after the build. Keep the relative directory layout. Camera calibration and building placements are provisional. Keep the checkout as a reference and use a fresh clone for another build.
