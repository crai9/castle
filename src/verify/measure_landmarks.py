"""Compare named mesh landmarks and section cuts with independent plate measurements."""
import json
from pathlib import Path
import numpy as np
from mesh_features import bay_cap

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'renders/phase1/comparison'
MARKS = json.loads((ROOT/'specs/phase1/landmarks.json').read_text())

def project(matrix, world, width, height):
    clip = matrix @ [*world,1.]
    x,y = clip[:2]/clip[3]
    return np.array([(x+1)*width/2,(1-y)*height/2]),clip[3]

def enclosing_run(mask, coordinate):
    if not mask[coordinate]:
        return None
    false = np.flatnonzero(~mask)
    left = false[false<coordinate]
    right = false[false>coordinate]
    return [int(left[-1]+1) if len(left) else 0,int(right[0]-1) if len(right) else len(mask)-1]

def measure(stage,side):
    cache=ROOT/f'build/comparison_{stage}'
    matrix=np.array(json.loads((cache/f'{side}.json').read_text()))
    visibility=np.load(cache/f'{side}_visibility.npz')
    geometry=dict(np.load(cache/'scene.npz'))
    cap=bay_cap(geometry) if side=='above' else None
    names=geometry['names']
    ids=visibility['ids']
    depth=visibility['inv_depth']
    h,w=ids.shape
    measurements=[]
    for mark in MARKS[side]:
        x,y=mark['px']
        owner=mark['structure']
        keep=[i for i,n in enumerate(names) if n==owner or n.startswith(owner+'_')]
        result=dict(structure=owner,feature=mark['feature'],plate_px=[x,y],held_out=mark['held_out'])
        mode=mark.get('visible_section')
        if mode:
            if mode=='top':
                ys=np.flatnonzero(np.isin(ids[:,x],keep))
                xy=np.array([x,ys[0]]) if len(ys) else None
            else:
                xs=np.flatnonzero(np.isin(ids[y,:],keep))
                xy=np.array([xs[0] if mode=='left' else xs[-1],y]) if len(xs) else None
            result['method']='visible owner '+mode+' section'
            status='visible' if xy is not None else 'no visible crossing'
        else:
            world=mark['rebuilt_xyz' if stage=='rebuilt' else 'original_xyz']
            is_cap = owner=='STR_GreatHall' and mark['feature']=='bay cap front south corner'
            if is_cap:
                world = cap[2] if cap is not None else None
            xy=None
            if world is None:
                status='feature absent'
            else:
                if 'vertical_z_range' in mark:
                    # Intersect the physical vertical segment with the measured image row.
                    q = matrix[1] - (1-2*y/h)*matrix[3]
                    z = -(q[0]*world[0]+q[1]*world[1]+q[3])/q[2]
                    world = [*world[:2],float(z)]
                    if not mark['vertical_z_range'][0] <= z <= mark['vertical_z_range'][1]:
                        result.update(status='segment misses row',method='world vertical at plate row')
                        measurements.append(result)
                        continue
                xy,d=project(matrix,world,w,h)
                u,v=np.rint(xy).astype(int)
                if not(0<=u<w and 0<=v<h):
                    status='cropped'
                else:
                    ry=slice(max(0,v-3),min(h,v+4));rx=slice(max(0,u-3),min(w,u+4))
                    depths=depth[ry,rx];vis=np.isin(ids[ry,rx],keep)&(depths>0)
                    # Allow the local depth gradient on sloping surfaces near a vertex.
                    ok=np.any(np.abs(1/depths[vis]-d)<.55)
                    status='visible' if ok else 'occluded'
                    if not ok:
                        i=ids[v,u];result['foreground_owner']=str(names[i]) if i>=0 else 'sky'
            result['method']='world vertical at plate row' if 'vertical_z_range' in mark else ('evaluated hipped-cap corner' if is_cap else 'historical authored world point')
        result['status']=status
        if xy is not None:
            delta=xy-[x,y]
            result.update(model_px=np.round(xy,1).tolist(),delta_px=np.round(delta,1).tolist(),
                          distance_px=round(float(np.linalg.norm(delta)),1))
        measurements.append(result)
    if side=='below':
        sky=ids<0
        cuts={}
        for y,ref in [(125,[998,1040]),(140,[998,1052]),(165,[1000,1052]),(190,[999,1052]),(220,[1020,1053])]:
            cuts[f'bridge sky @ y={y}']=dict(plate=ref,mesh=enclosing_run(sky[y],1024))
        for x,y in [(1016,222),(1025,232),(1035,235)]:
            run=enclosing_run(sky[:,x],160)
            cuts[f'bridge sky floor @ x={x}']=dict(plate=y,mesh=run[-1]+1 if run else None,held_out=True)
        stair_names=[i for i,n in enumerate(names) if n.startswith('STR_GrandStaircase')]
        for y,ref in [(625,[1065,1120]),(660,[1068,1128]),(700,[1070,1138]),(756,[1120,1160])]:
            row=np.flatnonzero(np.isin(ids[y],stair_names))
            cuts[f'stair outer cheeks @ y={y}']=dict(plate=ref,mesh=[int(row.min()),int(row.max())] if len(row) else None)
        for k,ref in [('front',(729,803,849)),('rear',(685,760,790)),('gold',(764,776,812))]:
            # Identify front and rear figure by actual depth, independent of the orbit angle.
            figs=[]
            for i,n in enumerate(names):
                if not n.startswith('FIG_'):continue
                yy,xx=np.where(ids==i)
                if len(xx): figs.append((np.median(depth[yy,xx]),str(n),int(np.ptp(yy)+1)))
            if k=='gold': chosen=next(f for f in figs if 'Center' in f[1])
            else:chosen=(max if k=='front' else min)(figs)
            cuts['figure height '+k]=dict(plate=ref[2]-ref[1],mesh=chosen[2],object=chosen[1],held_out=True)
        (OUT/stage/'opening_sections.json').write_text(json.dumps(cuts,indent=2)+'\n')
    (OUT/stage/f'{side}_landmarks.json').write_text(json.dumps(measurements,indent=1)+'\n')

if __name__=='__main__':
    for stage in ['baseline','calibrated','rebuilt']:
        for side in ['above','below']:
            measure(stage,side)
