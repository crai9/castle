"""Blender-free checks for the published Gate 2 checkpoint (standard library)."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote
from feature_pairs import pair_features

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from render_phase0_plan import render_svg


def read(name):
    return json.loads((ROOT/name).read_text())


def check():
    tracked = set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines())
    required = {
        'fixtures/phase1/original_greybox.blend','reference/above.png','reference/below.png',
        'specs/masterplan.json','specs/phase1/north_turret.json','specs/phase1/plate_traces.json',
        'specs/phase1/landmarks.json','src/verify/visible_faces.c','src/render_phase0_plan.py',
        *('src/greybox/'+n+'.py' for n in ('__init__','build_greybox','campus_massing','terrain_and_ascent','plate_visibility')),
        *('src/verify/'+n+'.py' for n in ('gate2','capture_phase1','audit_phase1','check_turret',
          'mesh_features','test_bay_cap','compare_plates','feature_pairs','turret_review','reproduce_checkpoint'))
    }
    assert required <= tracked, f'Untracked reproduction inputs: {required-tracked}'
    for doc in sorted(n for n in tracked if n.endswith('.md')):
        for href in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',(ROOT/doc).read_text()):
            if href.startswith(('https://','http://','#')):
                continue
            path = (ROOT/doc).parent/unquote(href.split('#')[0])
            name = str(path.resolve().relative_to(ROOT))
            assert name in tracked and path.is_file(), f'{doc}: missing tracked link {href}'

    spec = read('specs/masterplan.json')
    traces = read('specs/phase1/plate_traces.json')
    marks = read('specs/phase1/landmarks.json')
    turret = read('specs/phase1/north_turret.json')
    structures = [s['id'] for z in spec['zones'] for s in z['structures']]
    assert len(set(structures))==len(structures)==32
    for side in ('above','below'):
        rows=traces[side]['features']
        for group in (rows,marks[side]):
            pair_features(group,group)
            for row in group:
                for owner in (row['structure'],row.get('edge_owner',row['structure'])):
                    assert owner in set(structures)|{'FIG_Human','GAP_Court','GAP_Skybridge','TER_MainCliffCampus'}, owner
        owned={s['id'] for z in spec['zones'] if z['reference_owner'].endswith(side+'.png') for s in z['structures']}
        assert owned <= {r['structure'] for r in rows}
        old=f'renders/phase1/comparison/'
        for kind in ('coverage','landmarks'):
            a,b=[read(old+f'{stage}/{side}_{kind}.json') for stage in ('calibrated','rebuilt')]
            pair_features(a,b)
            expected = {(r['structure'],r['feature'].strip()) for r in
                        (rows if kind=='coverage' else marks[side])
                        if kind!='coverage' or (r['status']=='visible' and not r['structure'].startswith('GAP'))}
            assert {(r['structure'],r['feature'].strip()) for r in a}==expected
    review = 'renders/phase1/north_turret/'
    a,b=[read(review+n+'.json') for n in ('before','after')]
    assert a['commit']==turret['baseline_commit'] and a['cameras']==b['cameras']
    for x,y in pair_features(a['measurements'],b['measurements']):
        assert x['structure'] in structures and x['feature'] in turret['features']
    assert {r['feature'] for r in a['measurements']}==set(turret['features'])
    hall = 'renders/phase1/great_hall/'
    start, end = [read(hall+n+'.json') for n in ('before','after')]
    assert start['inputs']==b['inputs'] and start['changed_objects']==[]
    assert end['changed_objects']==['STR_GreatHall'] and end['camera_lock']
    picks = 'specs/phase1/great_hall.json'
    assert start['traces_sha256']==end['traces_sha256']==hashlib.sha256((ROOT/picks).read_bytes()).hexdigest()
    for n,h in b['inputs'].items():
        data=subprocess.check_output(['git','show',read(picks)['baseline_commit']+':'+n],cwd=ROOT)
        assert hashlib.sha256(data).hexdigest()==h, f'Stale turret input {n}'
    for n,h in end['inputs'].items():
        assert n in tracked and hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h, f'Stale generator input {n}'
    for n,h in a['inputs'].items():
        data=subprocess.check_output(['git','show',a['commit']+':'+n],cwd=ROOT)
        assert hashlib.sha256(data).hexdigest()==h, f'Stale baseline input {n}'
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'plan.svg'
        render_svg(path)
        assert path.read_bytes()==(ROOT/'renders/phase0_plan.svg').read_bytes(), 'Regenerate the masterplan SVG'
    print('PASS tracked inputs, Markdown links, structure/feature identities, paired records and generated plan')


if __name__=='__main__':
    check()
