"""Native-pixel measurements for the north turret checkpoint. Positive x/y = right/down."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from compare_plates import ROOT
from greybox.plate_visibility import raster_faces
from mesh_features import HALL, TURRET, bay_cap, parapet, belfry_sections

SPEC = json.loads((ROOT/'specs/phase1/north_turret.json').read_text())
FEATURES = SPEC['features']


def sampled(points):
    points = np.asarray(points)
    parts = [points[:1]]
    for a, b in zip(points, points[1:]):
        parts.append(np.linspace(a,b,int(np.ceil(np.linalg.norm(b-a)))+1)[1:])
    return np.concatenate(parts)


def direction(source, target, sign):
    diff = target[None,:,:] - source[:,None,:]
    distances = np.linalg.norm(diff,axis=2)
    nearest = distances.argmin(axis=1)
    errors = distances[np.arange(len(source)),nearest]
    worst = errors.argmax()
    return dict(p95=float(np.percentile(errors,95)), max=float(errors[worst]),
                delta=(sign*diff[worst,nearest[worst]]).tolist(),
                at_source_px=source[worst].tolist())


def evaluate(folder, mesh_file="scene.npz"):
    scene = dict(np.load(folder/mesh_file))
    matrix = np.array(json.loads((folder/'above.json').read_text()))
    w,h = 4280,2148
    faces,_ = raster_faces(scene,matrix,w,h)
    names = list(scene['names'])
    owners = np.r_[scene['ids'],-1][faces]
    model, records = {}, {}
    for key, indices, top in zip(('crown','rim'),parapet(scene),(True,False)):
        record = records[key] = {'status':'absent'}
        if not len(indices):
            continue
        # Pick the upper/lower silhouette of the isolated solid first. Discard
        # samples hidden in the full scene, including self-occlusion by other solids.
        isolated,_ = raster_faces(dict(v=scene['v'],f=scene['f'][indices]),matrix,w,h)
        inside = isolated >= 0
        x = np.flatnonzero(inside.any(axis=0))
        if not len(x):
            record['status']='cropped'
            continue
        y = inside[:,x].argmax(axis=0) if top else h-1-inside[::-1,x].argmax(axis=0)
        visible = np.isin(faces[y,x],indices)
        offscreen = (x==0)|(y==0)|(x==w-1)|(y==h-1)
        visible &= ~offscreen
        blockers,counts = np.unique(owners[y[~visible],x[~visible]],return_counts=True)
        record.update(occluded_by={str(names[i]) if i>=0 else 'background':int(c) for i,c in zip(blockers,counts)},
                      cropped_columns=int(offscreen.sum()), isolated_span=[int(x[0]),int(x[-1])])
        xy = np.column_stack((x[visible],y[visible]))
        record['status'] = 'visible' if len(xy)==len(x) else 'partly occluded' if len(xy) else 'occluded'
        if len(xy):
            # Sample vertical crenel sides too, but never bridge a hidden interval.
            parts = np.split(xy,np.flatnonzero(np.diff(xy[:,0])!=1)+1)
            model[key] = np.concatenate([sampled(part) for part in parts])
            record.update(visible_columns=len(xy), visible_span=xy[[0,-1],0].tolist())
    for key,indices in zip(('gap_left','gap_right'),belfry_sections(scene)):
        _,y = FEATURES[key]['points'][0]
        records[key] = {'status':'absent'}
        if not len(indices):
            continue
        section,_ = raster_faces(dict(v=scene['v'],f=scene['f'][indices]),matrix,w,h)
        xs = np.flatnonzero(section[y]>=0)
        if not len(xs):
            records[key]['status']='section misses row'
            continue
        u = int(xs[-1] if key=='gap_left' else xs[0])
        if faces[y,u] not in indices:
            records[key].update(status='occluded',foreground_owner=str(names[owners[y,u]]))
            continue
        model[key] = np.array([[u,y]])
        records[key]['status']='visible'
    cap = bay_cap(scene)
    records['bay_cap_corner'] = {'status':'absent'}
    if cap:
        indices,_,corner = cap
        p = matrix @ [*corner,1]
        xy = (p[:2]/p[3]*[1,-1]+1)*[w/2,h/2]
        u,v = np.rint(xy).astype(int)
        status = 'cropped'
        if p[3]>0 and 0<=u<w and 0<=v<h:
            patch = faces[max(0,v-2):v+3,max(0,u-2):u+3]
            status = 'visible' if np.isin(patch,indices).any() else 'occluded'
        records['bay_cap_corner'] = dict(status=status, world=corner.tolist())
        if status=='visible':
            model['bay_cap_corner']=xy[None,:]
    for key,xy in model.items():
        ref = sampled(FEATURES[key]['points'])
        records[key].update(plate_to_model=direction(ref,xy,1),model_to_plate=direction(xy,ref,-1))
    return records,model
