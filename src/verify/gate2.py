"""Run a complete north turret checkpoint pass. See docs/phase1_gate2.md."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image
import numpy as np
from check_turret import evaluate, ROOT, SPEC, FEATURES
from compare_plates import measure_edges
from feature_pairs import pair_features

BUILD = ROOT/'build/gate2'
EVIDENCE = ROOT/'renders/phase1/north_turret'
BLENDER = os.getenv('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender')
BASE = SPEC['baseline_commit']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(stage, args, env=None):
    print(f'[{stage}]', *args, flush=True)
    try:
        subprocess.run(args,check=True,cwd=ROOT,env=env)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f'FAILED {stage} (exit {exc.returncode})') from exc


def snapshot(folder):
    g = np.load(folder/'scene.npz')
    objects = {}
    for i,name in enumerate(g['names']):
        faces = g['f'][g['ids']==i]
        vertices, inverse = np.unique(faces,return_inverse=True)
        data = g['v'][vertices].tobytes() + inverse.reshape(-1).astype('<i4').tobytes()
        objects[str(name)] = hashlib.sha256(data).hexdigest()
    return objects


def checkout_before():
    # Only tracked generator inputs from the pinned revision enter this build.
    dest = BUILD/'baseline_source'
    paths = ['src/greybox','src/verify/visible_faces.c','specs/masterplan.json',
             'reference/above.png','reference/below.png']
    files = subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'--',*paths],cwd=ROOT)
    for name in files.decode().splitlines():
        path = dest/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(subprocess.check_output(['git','show',f'{BASE}:{name}'],cwd=ROOT))
    return dest


def compare(before, after):
    if before['cameras'] != after['cameras']:
        raise ValueError('Checkpoint camera matrices changed')
    changed = {k for k in before['geometry'].keys()|after['geometry'].keys()
               if before['geometry'].get(k)!=after['geometry'].get(k)}
    if changed - {SPEC['owner']}:
        raise ValueError(f'Unexpected geometry changes: {changed}')
    pairs = pair_features(before['measurements'],after['measurements'])
    lines = []
    for a,b in pairs:
        for direction in ('plate_to_model','model_to_plate'):
            if direction in a and direction in b:
                old,new = a[direction]['p95'],b[direction]['p95']
                change = 'improved' if new<old else 'regressed' if new>old else 'unchanged'
                lines.append(f"{b['feature']} {direction} p95 {old:.2f} -> {new:.2f} px ({change})")
            else:
                lines.append(f"{b['feature']} {a['status']} -> {b['status']}")
    return lines


def pass_check(stage):
    folder = BUILD/stage
    folder.mkdir(parents=True,exist_ok=True)
    source = checkout_before() if stage=='before' else ROOT
    generator = source/'src/greybox/build_greybox.py'
    qa = source/'renders/phase1'
    run('build and render',[BLENDER,'-b','--factory-startup','--python-exit-code','1','-P',str(generator),'--','--samples','8'])
    scene = folder/'scene.blend'
    shutil.copyfile(source/'build/castle_greybox.blend',scene)
    return inspect(stage,scene,qa,source)


def inspect(stage, scene, qa, source):
    folder = scene.parent
    blend = [BLENDER,'-b',str(scene),'--python-exit-code','1','-P']
    env = dict(os.environ,CASTLE_QA_DIR=str(qa),CASTLE_MASTERPLAN=str(source/'specs/masterplan.json'))
    run('reopen and audit',blend+['src/verify/audit_phase1.py'],env)
    audit = json.loads((qa/'audit_report.json').read_text())
    if Path(audit['blend_file']) != scene or audit['blender_version'] != '5.2.1' or not audit['overall_pass']:
        raise ValueError('Audit scene, version or result mismatch')
    run('capture reopened scene',blend+['src/verify/capture_phase1.py','--',stage,str(folder)])
    geometry = dict(np.load(folder/'scene.npz'))
    for side in ('above','below'):
        ref = Image.open(ROOT/f'reference/{side}.png').convert('RGB')
        measure_edges(stage,side,geometry,ref,folder,folder)
    rows,curves = evaluate(folder)
    for key, row in rows.items():
        row.update(feature=key,structure='STR_GreatHall' if key.startswith(('gap','bay')) else SPEC['owner'])
    run('absent cap regression',blend+['src/verify/test_bay_cap.py','--',str(folder/'without_cap.blend')])
    negative,_ = evaluate(folder,'without_cap.npz')
    if rows['bay_cap_corner']['status']!='visible' or negative['bay_cap_corner']!={'status':'absent'}:
        raise ValueError('Cap removal must change a visible measured corner to absent')
    commit = BASE if stage=='before' else subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    inputs = [*sorted((source/'src/greybox').glob('*.py')),source/'specs/masterplan.json']
    input_hashes = {str(p.relative_to(source)):digest(p) for p in inputs}
    result = dict(commit=commit,inputs=input_hashes,
                  arrays={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in geometry.items()},
                  captures={side:digest(folder/f'{side}.png') for side in ('above','below')},
                  scene=str(scene.relative_to(ROOT)),scene_sha256=digest(scene),
                  blender=audit['blender_version'],gates={k:v['passed'] for k,v in audit['gates'].items()},
                  cameras=json.loads((folder/'cameras.json').read_text()),geometry=snapshot(folder),
                  measurements=list(rows.values()),deleted_cap='absent')
    np.savez(folder/'contours.npz',**curves)
    if stage!='before':
        baseline=json.loads((BUILD/'before/record.json').read_text())
        result['comparison']=compare(baseline,result)
        for side in ('above','below'):
            coverage = [json.loads((p/f'{side}_coverage.json').read_text()) for p in (BUILD/'before',folder)]
            changes = {}
            for prev,now in pair_features(*coverage):
                old,new = prev.get('p95_px'),now.get('p95_px')
                if old!=new:
                    changes[now['structure']+'/'+now['feature']] = [old,new]
            result[f'{side}_coverage_changes'] = changes
            print(f'{side} owner-edge p95 changes (native px): {changes}')
            a = np.load(BUILD/'before'/f'{side}_visibility.npz')
            b = np.load(folder/f'{side}_visibility.npz')
            result[f'{side}_changed_pixels'] = {k:int((a[k]!=b[k]).sum()) for k in a}
        if any(result['below_changed_pixels'].values()):
            raise ValueError(f"Lower-view regression: {result['below_changed_pixels']}")
        print('\n'.join(result['comparison']))
        worst = max((rows['crown'][d] for d in ('plate_to_model','model_to_plate')
                     if d in rows['crown']),key=lambda r:r['max'],default=None)
        print('Worst fitted crown miss (model minus plate):',worst)
        print('Lower view changed pixels:',result['below_changed_pixels'])
    (folder/'record.json').write_text(json.dumps(result,indent=2)+'\n')
    if stage=='after':
        from turret_review import make_review
        make_review(BUILD/'before',folder,folder/'review')
    print('Checked', scene, result['scene_sha256'], result['gates'])
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['before','after'])
    args=parser.parse_args()
    try:
        pass_check(args.stage)
    except Exception as exc:
        raise SystemExit(f'FAILED {args.stage} verification: {exc}') from exc
