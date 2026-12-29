"""Bound cross-platform float32 camera roundoff in native pixels."""

import numpy as np


def check_projection(actual, expected, size):
    a, b = (np.asarray(m, dtype=float) for m in (actual, expected))
    if any(m.shape != (4, 4) or not np.isfinite(m).all() for m in (a, b)):
        raise ValueError("Invalid camera matrix")
    # Blender inverts large translations with slightly different rounding on x86 and ARM.
    # Six float32 ULPs at unit magnitude, plus the existing absolute tolerance near zero.
    np.testing.assert_allclose(a, b, rtol=6 * np.finfo(np.float32).eps, atol=1e-5)
    # In the reference frustum x/w and y/w are in [-1,1]. Express the difference
    # in clip x,y,w as an affine map of reference x,y,w. Bound the perspective
    # divide for every point at camera depth >= 1 metre (w >= 1).
    ref = b[[0, 1, 3]]
    delta = a[[0, 1, 3]] - ref
    linear = delta[:, :3] @ np.linalg.inv(ref[:, :3])
    offset = delta[:, 3] - linear @ ref[:, 3]
    bound = np.abs(linear).sum(axis=1) + np.abs(offset)
    if bound[2] >= 1:
        raise ValueError("Invalid camera depth")
    pixels = float(np.max(0.5 * np.array(size) * (bound[:2] + bound[2]) / (1 - bound[2])))
    if not np.isfinite(pixels) or pixels > 0.25:
        raise ValueError(f"Cross-host projection could shift {pixels:.5f} px at 1 m")
    return pixels
