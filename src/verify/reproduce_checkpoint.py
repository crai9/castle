"""Rebuild the pinned before and current after; compare to the published evidence."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from gate2 import pass_check, BUILD, EVIDENCE
from feature_pairs import pair_features


def verify(stage, original=None):
    result = pass_check(stage)
    expected = json.loads((EVIDENCE/f'{stage}.json').read_text())
    for key in ('inputs','arrays','geometry','cameras','gates','deleted_cap'):
        if result[key] != expected[key]:
            raise ValueError(f'{stage}: {key} differs from checkpoint')
    for old,new in pair_features(expected['measurements'],result['measurements']):
        if old!=new:
            raise ValueError(f"{stage}: {old['feature']} changed")
    if original:
        for side in ('above','below'):
            filename = side+'.png'
            a,b=[np.asarray(Image.open(p/stage/filename).convert('RGB'),dtype=np.int16)
                 for p in (original,BUILD)]
            diff=np.abs(a-b)
            print(f'{stage} {side} render RGB (8-bit) MAE={diff.mean():.6f} '
                  f'max={diff.max()} changed_pixels={np.any(diff,axis=2).sum()}',flush=True)
    print(f'{stage}: geometry arrays, matrices, measurements and four gates reproduced exactly',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compare-rgb',type=Path,help='A different checkout’s build/gate2 directory')
    original=p.parse_args().compare_rgb
    if original and original.resolve()==BUILD.resolve():
        p.error('Supply a different checkout for RGB comparison')
    for stage in ('before','after'):
        verify(stage,original)
