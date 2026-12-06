"""Measure a reopened capture against the frozen Great Hall picks, in native pixels."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from check_turret import sampled
from compare_plates import ROOT, measure_edges
from greybox.plate_visibility import raster_faces, visible_edges
from mesh_features import HALL, bay_cap, solids
from gate2 import snapshot

SPEC = json.loads((ROOT / 'specs/phase1/great_hall.json').read_text())
OUT = ROOT / 'renders/phase1/great_hall'


def cloud(mask):
    y, x = np.where(mask)
    return np.column_stack((x, y))


def perimeter(mask):
    return mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0)
                    & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))


def score(points, candidates, band):
    distances = [np.linalg.norm(candidates - p, axis=1).min() for p in sampled(points)]
    return dict(p95=round(float(np.percentile(distances, 95)), 1),
                maximum=round(float(max(distances)), 1), inside=bool(max(distances) <= band))


def review(folder, stage):
    scene = dict(np.load(folder/'scene.npz'))
    matrix = np.array(json.loads((folder/'above.json').read_text()))
    assert json.loads((folder/'cameras.json').read_text()) == json.loads(
        (ROOT/'renders/phase1/north_turret/after.json').read_text())['cameras']
    ref = Image.open(ROOT/'reference/above.png').convert('RGB')
    clean = Image.open(folder/'above.png')
    w,h = SPEC['frame']
    assert clean.size == ref.size == (w,h)
    measure_edges(stage, 'above', scene, ref, folder, folder)
    edges, owners = visible_edges(scene, matrix, w, h)
    faces, _ = raster_faces(scene, matrix, w, h)
    pieces = list(solids(scene, HALL))
    def mask(predicate):
        selected = [f for f,_,v in pieces if predicate(v)]
        return np.isin(faces,np.concatenate(selected)) if selected else np.zeros_like(edges)
    def project(world):
        clip = matrix @ [*world, 1]
        return (clip[:2]/clip[3]*[1,-1]+1)*[w/2,h/2]

    def extent(v):
        return np.ptp(v,axis=0)
    cap = bay_cap(scene)
    # Isolate architectural solids before intersecting with full-scene visibility.
    roof = mask(lambda v: v[:,2].min()>89 and abs(v[:,0].mean()+43.3)<2.5)
    lantern = mask(lambda v: v[:,2].min()>82 and abs(v[:,0].mean()+43.3)<2.5 and extent(v)[0]<6)
    seat = np.zeros_like(edges)
    nave = mask(lambda v: len(v)==6 and extent(v)[0]>25 and v[:,2].min()>80)
    for axis in (0,1):
        for shift in (-1,1):
            seat |= lantern & np.roll(nave, shift, axis)


    facade = mask(lambda v: v[:,0].min() < -58 and v[:,2].min()>=70 and v[:,2].max()<82)
    result = {'contours':{},'opening_sections':{}}
    previous = json.loads((ROOT/'renders/phase1/north_turret/after.json').read_text())
    geometry = snapshot(folder)
    result['changed_objects'] = sorted(name for name in geometry.keys() | previous['geometry'].keys()
                                       if geometry.get(name)!=previous['geometry'].get(name))
    assert result['changed_objects'] == ([HALL] if stage=='after' else [])
    result['inputs'] = {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
                        for name in previous['inputs']} if stage=='after' else previous['inputs']
    result['traces_sha256'] = hashlib.sha256((ROOT/'specs/phase1/great_hall.json').read_bytes()).hexdigest()
    result['camera_lock'] = True
    for region,box in SPEC['crops'].items():
        x,y,r,b = box
        overlay = ref.crop(box).point(lambda v:int(v*.55))
        local = np.asarray(overlay).copy()
        local[edges[y:b,x:r]] = [0,255,255]
        overlay = Image.fromarray(local)
        draw = ImageDraw.Draw(overlay)
        clean.crop(box).save(OUT/f'{region}_{stage}.png')
        for name,(level,points) in SPEC['traces'][region].items():
            draw.line([(u-x,v-y) for u,v in points],fill={'clear':'yellow','soft':'orange','occluded':'magenta'}[level])
            if level=='occluded':
                continue
            relevant = edges & (owners==list(scene['names']).index(HALL))
            if name in ('front eave','side return','return end'):
                # Visible lower edge of the slate, with the native subpixel corner
                # joining the front face to the south return.
                relevant = np.zeros_like(edges)
                inside = np.isin(faces,cap[0])
                relevant[:-1] = inside[:-1] & ~inside[1:]
            elif name=='roof junction':
                relevant = seat
            elif region=='lantern':
                relevant = (roof if 'lip' in name else lantern) & edges
                relevant |= perimeter(roof if 'lip' in name else lantern)
            elif region=='west':
                relevant &= facade
            elif region=='south':
                px = SPEC['openings']['reserved' if name.startswith('repeat') else 'fit']['pier_x']
                if 'west edge' in name:
                    px = SPEC['openings']['reserved' if name.startswith('repeat') else 'fit']['foreground_pier_x']
                def part(v):
                    if abs(v[:,0].mean()-px)>=.08:
                        return False
                    if 'arm' in name:
                        return v[:,1].min()<10 and v[:,1].max()>=11
                    return v[:,1].max()<10.5
                body = mask(part)
                relevant = body & (edges | perimeter(body))
            candidates = cloud(relevant[y:b,x:r])+[x,y]
            result['contours'][name] = score(points,candidates,SPEC['bands_px'][level]) if len(candidates) else {'absent':True}
        if region=='south':
            for role,data in SPEC['openings'].items():
                # Opening between the foreground pier and the next flyer. Take the
                # rightmost pier pixel and first flyer or supporting pier pixel to its right at each row.
                def pier(v):
                    return abs(v[:,0].mean()-data['foreground_pier_x'])<.08 and v[:,1].max()<10.5
                def flyer(v):
                    return abs(v[:,0].mean()-data['pier_x'])<.08 and v[:,1].min()<10
                pm, fm = mask(pier), mask(flyer)
                rows = []
                for row,left,right in data['sections']:
                    a = np.flatnonzero(pm[row])
                    c = np.flatnonzero(fm[row])
                    c = c[c>a[-1]] if len(a) else []
                    ends = [int(a[-1]),int(c[0])] if len(c) else None
                    delta = ends[1]-ends[0]-(right-left) if ends else None
                    rows.append(dict(row=row,reference=[left,right],model=ends,width_error=delta,
                                     inside=bool(ends and abs(ends[0]-left)<=24 and abs(ends[1]-right)<=9)))
                    draw.line((left-x,row-y,right-x,row-y),fill='lime',width=2)
                    if ends:
                        draw.line((ends[0]-x,row-y+2,ends[1]-x,row-y+2),fill='white',width=2)
                result['opening_sections'][role] = rows
        overlay.save(OUT/f'{region}_{stage}_edges.png')
        if region=='lantern':
            # Fixed lip tangents and front saddle corner, measured to the
            # corresponding visible contour rather than another Hall surface.
            above_slate = mask(lambda v: v[:,2].max()>98 and abs(v[:,0].mean()+43.3)<1)
            yy,xx=np.where(above_slate)
            near = yy>380
            lip_ends=[]
            for target,pick in [([2109,429],np.min),([2360,428],np.max)]:
                u=pick(xx[near])
                v=yy[near & (xx==u)].max()
                lip_ends.append(dict(reference=target,model=[int(u),int(v)],
                                     distance=round(float(np.linalg.norm(np.array([u,v])-target)),1)))
            result['lip_ends']=lip_ends
            result['seat_corner']=score([[2259,800]],cloud(seat),9)
    result['corner'] = round(float(np.linalg.norm(project(cap[2])-[1582,1329])),3)
    for key,world,target in [('sill',[-59.3,17.73516,70.98],[1561,2024]),
                             ('checked pier',[-51.32,8.5,0],[2469,2079])]:
        if key=='checked pier':
            q = matrix[1]-(1-2*target[1]/h)*matrix[3]
            world[2] = -(q[0]*world[0]+q[1]*world[1]+q[3])/q[2]
        result[key] = round(float(np.linalg.norm(project(world)-target)),2)
    result['checkpoint_p95'] = {r['feature']:r['p95_px'] for r in json.loads((folder/'above_coverage.json').read_text())
                                if r['feature'] in ('roof ridge east','fleche shoulder','bay cap eave and side return','five-light sill')}
    (OUT/f'{stage}.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['before','after'])
    parser.add_argument('folder',type=Path)
    parser.add_argument('--output',type=Path,default=OUT,
                        help='Evidence directory for checking a later scene against these picks')
    args=parser.parse_args()
    OUT=args.output
    OUT.mkdir(parents=True,exist_ok=True)
    review(args.folder,args.stage)
