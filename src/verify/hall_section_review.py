"""Native-pixel evidence for the Hall aisle, belfry stages and repeated flyers."""
import argparse
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw

from compare_plates import ROOT, measure_edges
from gate2 import snapshot
from great_hall_review import score
from greybox.plate_visibility import raster_faces, visible_edges
from mesh_features import HALL, solids

PICKS = ROOT / 'specs/phase1/hall_section.json'
SPEC = json.loads(PICKS.read_text())
EAST = json.loads((PICKS.parent/'hall_section_east_check.json').read_text())
SPEC['crops']['east_check'] = EAST['crop']
SPEC['traces']['east_check'] = EAST['traces']
OUT = ROOT / 'renders/phase1/hall_section'
CACHE = ROOT / 'build/hall_section'
COLORS = {'clear':'yellow', 'soft':'orange', 'occluded':'magenta'}


def plot(stage, edges=None, sections=None):
    plate = Image.open(ROOT/SPEC['plate']).convert('RGB')
    clean = None if stage == 'targets' else Image.open(CACHE/stage/'above.png')
    for region, box in SPEC['crops'].items():
        x, y, r, b = box
        base = plate.crop(box)
        if clean:
            clean.crop(box).save(OUT/f'{region}_{stage}.png')
            pixels = (np.asarray(base)*.50).astype('uint8')
            pixels[edges[y:b,x:r]] = [0,255,255]
            base = Image.fromarray(pixels)
        draw = ImageDraw.Draw(base)
        if stage == 'targets':
            for u in range((x+49)//50*50,r,50):
                draw.line((u-x,0,u-x,b-y),fill='#586474')
                draw.text((u-x+2,2),str(u),stroke_width=1,stroke_fill='black')
            for v in range((y+49)//50*50,b,50):
                draw.line((0,v-y,r-x,v-y),fill='#586474')
                draw.text((2,v-y+1),str(v),stroke_width=1,stroke_fill='black')
        for label,(band,points) in SPEC['traces'].get(region,{}).items():
            local = [(u-x,v-y) for u,v in points]
            draw.line(local,fill=COLORS[band],width=2)
            if stage=='targets':
                draw.text((local[0][0],local[0][1]+3),label.split()[0],
                          fill=COLORS[band],stroke_width=1,stroke_fill='black')
        if region=='openings':
            for role,data in SPEC['openings'].items():
                for i,(row,left,right) in enumerate(data['sections']):
                    draw.line((left-x,row-y,right-x,row-y),fill='lime',width=2)
                    if sections:
                        ends=sections[role][i]['model']
                        if ends:
                            draw.line((ends[0]-x,row-y+3,ends[1]-x,row-y+3),fill='white',width=2)
                    elif i==0:
                        draw.text((left-x,row-y+3),role,stroke_width=1,stroke_fill='black')
        suffix = 'targets' if clean is None else stage+'_edges'
        base.save(OUT/f'{region}_{suffix}.png')


def crossings(parts, face_buffer, depth, matrix):
    results = {}
    for role, bay in SPEC['openings'].items():
        def at_pier(x):
            return [(f,v) for f,_,v in parts if abs(v[:,0].mean()-x)<.08]
        fore = np.concatenate([f for f,v in at_pier(bay['foreground_x']) if v[:,1].max()<10.5])
        supports = [(f,v) for f,v in at_pier(bay['support_x']) if v[:,1].min()<10]
        far = np.concatenate([f for f,_ in supports])
        rows = []
        for row,left,right in bay['sections']:
            a = np.flatnonzero(np.isin(face_buffer[row],fore))
            b = np.flatnonzero(np.isin(face_buffer[row],far))
            b = b[b>a[-1]] if len(a) else []
            record = dict(row=row, target=[left,right], model=None)
            if len(b):
                u,v = int(a[-1]),int(b[0])
                _,points = next((fs,p) for fs,p in supports if face_buffer[row,v] in fs)
                # Recover the visible triangle sample at its actual raster depth.
                w=1.0/float(depth[row,v])
                ndc=[(v+.5)/2140-1,1-(row+.5)/1074,1]
                axes=matrix[[0,1,3]]
                world=np.linalg.solve(axes[:,:3],w*np.array(ndc)-axes[:,3])
                record.update(right_xyz_m=world.round(3).tolist(),
                              above_aisle_eave_m=round(float(world[2]-76.47),3),model=[u,v],signed=[u-left,v-right],width_error=v-u-(right-left),
                              right_component='flyer' if points[:,1].max()>11 else 'supporting pier',
                              right_face=int(face_buffer[row,v]),
                              right_bounds=np.asarray([points.min(0),points.max(0)],dtype=float).round(3).tolist(),
                              inside=abs(u-left)<=SPEC['bands_px']['corrected_left' if role=='corrected' else 'crossing']
                              and abs(v-right)<=SPEC['bands_px']['crossing'])
            rows.append(record)
        results[role]=rows
    return results


def contour_lines(code, parts):
    """Extract the surveyed arris or aperture curve from the corresponding solid."""
    for _,_,v in parts:
        lo,hi=v.min(0),v.max(0)
        extent=hi-lo
        if code in ('A1','W1','A2'):
            if len(v)==8 and extent[0]>25 and 76<lo[2]<77 and 78<hi[2]<79:
                side=v[v[:,1]==(lo[1] if code=='A2' else hi[1])]
                yield side[side[:,2]==side[:,2].max()]
            continue
        if code in ('B1','B2','B3','N1','N2'):
            if len(v)!=8 or not 88.2<lo[2]<88.7 or not 88.8<hi[2]<89.2:
                continue
            if (lo[1]>20)!=(code[0]=='N'):
                continue
            levels=[v[v[:,2]==z] for z in (lo[2],hi[2])]
            if code in ('B3','N2'):
                yield np.array([p[np.lexsort((p[:,1],p[:,0]))[0]] for p in levels])
            else:
                p=levels[int(code=='B2')]
                for axis in (0,1):
                    yield p[p[:,axis]==p[:,axis].min()]
            continue
        if code=='P1':
            if len(v)==8 and extent[1]>8 and 87.4<hi[2]<87.8 and extent[2]<.2:
                for x in (lo[0],hi[0]):
                    yield v[(v[:,2]==hi[2]) & (v[:,0]==x)]
            continue
        if code.startswith(('A','W','E')):
            center = {'A':-45.03,'W':-49.83,'E':-34.93}[code[0]]
            if abs((hi[0]+lo[0])/2-center)>.2:
                continue
            upper = code in ('A3','A4','W2','W3','E1','E2')
            if not (72<lo[2]<73 if upper else 66<lo[2]<69):
                continue
            if code in ('A4','A6','W3','W5','E2'):
                if len(v)==8 and extent[2]<.15 and lo[1]<10.6:
                    yield v[(v[:,1]==lo[1]) & (v[:,2]==hi[2])]
                continue
            axis=1
        elif code.startswith('G'):
            if not (-55.1<(lo[0]+hi[0])/2<-54.6 and hi[0]-lo[0]<1 and 14.1<lo[1]<14.3):
                continue
            axis=1
        else:
            if not (14.9<lo[1]<17.5 and -56<lo[0]<-53):
                continue
            if (lo[2]>88)!=(code in ('B6','B7')) or lo[2]<86:
                continue
            axis = 0 if code in ('B4','B6') else 1
        if len(v)<30:
            continue
        # An extrusion has exactly two end faces perpendicular to its depth.
        if len(np.unique(v[:,axis]))!=2:
            continue
        front=v[v[:,axis]==lo[axis]]
        if code=='G2':
            yield front[front[:,0]==hi[0]]
        else:
            arc=front[(front[:,2]>lo[2]) & (front[:,2]<hi[2])]
            if len(arc)>2:
                arc=arc[arc[:,1-axis].argsort()]
                if code.startswith(('B','G')):
                    # The reveal picks include the jamb below the spring.
                    left,right=arc[[0,-1]].copy()
                    left[2]=right[2]=lo[2]
                    arc=np.vstack([left,arc,right])
                yield arc


def projected_visible(line, matrix, depth):
    """Depth-test the physical curve at subpixel spacing against the whole campus."""
    chunks=[]
    for a,b in zip(line,line[1:]):
        world=np.linspace(a,b,max(2,int(np.linalg.norm(a-b)*180)))
        clip=world@matrix[:,:3].T+matrix[:,3]
        uv=(clip[:,:2]/clip[:,3,None]*[1,-1]+1)*[2140,1074]
        u,v=np.floor(uv).astype(int).T
        keep=(u>=0)&(u<4280)&(v>=0)&(v<2148)
        # A crease shared by two faces may land just across the pixel centre.
        # Permit 3 cm of view-space depth difference at this grazing incidence.
        vis=1/(clip[keep,3]-.03)>=depth[v[keep],u[keep]]
        chunks.append(uv[keep][vis])
    return np.concatenate(chunks) if chunks else np.empty((0,2))


def invariant_solids(parts):
    groups={'nave roof':[], 'spire tips':[], 'nine gallery arches':[], 'ledge return':[], 'hall floor':[]}
    for _,_,v in parts:
        lo,hi=v.min(0),v.max(0)
        if len(v)==8 and np.allclose([lo[2],hi[2]],[63.2,64.0]) and hi[0]-lo[0]>30:
            group='hall floor'
        elif len(v)==6 and hi[0]-lo[0]>30 and lo[2]>80:
            group='nave roof'
        elif hi[2]>96 and lo[2]>89:
            group='spire tips'
        elif len(v)>30 and abs(lo[0]+56.4)<.001 and abs(hi[0]+55.85)<.001:
            group='nine gallery arches'
        elif lo[0]<-59 and hi[0]>-57.2 and 80.45<lo[2]<81.3:
            group='ledge return'
        else:
            continue
        groups[group].append(hashlib.sha256(v[np.lexsort(v.T)].tobytes()).hexdigest())
    return {key:sorted(value) for key,value in groups.items()}


def review(stage):
    folder=CACHE/stage
    g=dict(np.load(folder/'scene.npz'))
    m=np.array(json.loads((folder/'above.json').read_text()))
    edges,_=visible_edges(g,m,*SPEC['frame'])
    faces,depth=raster_faces(g,m,*SPEC['frame'])
    parts=list(solids(g,HALL))
    sections=crossings(parts,faces,depth,m)
    plot(stage,edges,sections)
    result={'sections':sections,'contours':{},'fixed_solids':invariant_solids(parts),
            'camera_lock':json.loads((folder/'cameras.json').read_text())==
                          json.loads((CACHE/'before/cameras.json').read_text()),
            'picks_sha256':hashlib.sha256(PICKS.read_bytes()).hexdigest()}
    front_faces=[]
    for fs,_,v in parts:
        if len(v)>30 and np.allclose([v[:,0].min(),v[:,0].max()],[-56.4,-55.85]):
            triangles=g['v'][g['f'][fs]]
            front_faces.extend(fs[np.isclose(triangles[:,:,0],-56.4).all(axis=1)])
    mask=np.isin(faces,front_faces)
    result['front_arcade_mask_sha256']=hashlib.sha256(np.packbits(mask).tobytes()).hexdigest()
    result['front_arcade_pixels']=int(mask.sum())
    result['checkpoint']=SPEC['checkpoint']
    blend = CACHE/'before/checkpoint.blend' if stage=='before' else ROOT/'build/castle_greybox.blend'
    result['blend_sha256']=hashlib.sha256(blend.read_bytes()).hexdigest()
    result['camera_sha256']=hashlib.sha256((folder/'cameras.json').read_bytes()).hexdigest()
    archived=json.loads((ROOT/'renders/phase1/north_turret/after.json').read_text())['cameras']
    assert json.loads((folder/'cameras.json').read_text())==archived
    for features in SPEC['traces'].values():
        for label,(band,points) in features.items():
            record={'status':'occluded on plate'}
            if band!='occluded':
                curves=[projected_visible(line,m,depth) for line in contour_lines(label.split()[0],parts)]
                candidates=np.concatenate(curves) if curves else []
                record=score(points,candidates,SPEC['bands_px'][band]) if len(candidates) else {
                    'status':'no visible matching section'}
            result['contours'][label]=record
    measure_edges(stage,'above',g,Image.open(ROOT/SPEC['plate']).convert('RGB'),folder,folder)
    coverage=json.loads((folder/'above_coverage.json').read_text())
    result['ridge_p95']=next(c['p95_px'] for c in coverage if c['feature']=='roof ridge east')
    if stage=='after':
        before=json.loads((OUT/'before.json').read_text())
        old,new=snapshot(CACHE/'before'),snapshot(folder)
        result['changed_visible_objects']=sorted(k for k in old.keys()|new.keys() if old.get(k)!=new.get(k))
        assert result['changed_visible_objects']==[HALL]
        assert [r['model'] for r in sections['control']]==[r['model'] for r in before['sections']['control']]
        assert all(r['inside'] and r['width_error']==0 for r in sections['corrected'])
        # Compare the reopened solids after registering both on their pier stations.
        profiles=[]
        for role in ('corrected','holdout'):
            face=sections[role][0]['right_face']
            arm=next(v.copy() for fs,_,v in parts if face in fs)
            arm[:,0]-=SPEC['openings'][role]['support_x']
            profiles.append(arm[np.lexsort(arm.T)])
        assert np.allclose(*profiles,atol=1e-5,rtol=0)
        result['held_out_flyer_matches_corrected']=True
        assert result['front_arcade_mask_sha256']==before['front_arcade_mask_sha256']
        assert result['fixed_solids']==before['fixed_solids']
        assert {k:len(v) for k,v in result['fixed_solids'].items()}=={
            'nave roof':1,'spire tips':3,'nine gallery arches':9,'ledge return':5,'hall floor':1}
        assert result['ridge_p95']==before['ridge_p95']==1.2 and result['camera_lock']
    (OUT/f'{stage}.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['targets','before','after'])
    stage=parser.parse_args().stage
    OUT.mkdir(exist_ok=True,parents=True)
    if stage=='targets':
        plot(stage)
    else:
        review(stage)
