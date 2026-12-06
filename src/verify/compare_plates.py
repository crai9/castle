"""Independent plate traces, visible mesh creases and ownership-restricted distances.
Run with Python 3, numpy, Pillow and a C compiler after capture_phase1.py.
"""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from greybox.plate_visibility import visible_edges

OUT = ROOT/'renders/phase1/comparison'
TRACES=json.loads((ROOT/'specs/phase1/plate_traces.json').read_text())
CROPS={'above':{'westwork':(980,0,2080,2148),'roof_and_court':(1960,340,4220,2148),'gardens':(0,340,1190,2148)},
       'below':{'ascent':(492,345,1300,775),'skybridge':(865,0,1164,282),'east':(1200,0,1620,360)}}
def label(draw,xy,name,color,size):
    draw.text(xy,name,font=ImageFont.load_default(size=size),fill=color,stroke_width=2,stroke_fill='black')
def render_traces(im, side):
    dr=ImageDraw.Draw(im); seen=set()
    for ft in TRACES[side]['features']:
        pts=list(map(tuple,ft['points']));status=ft['status']
        col={'visible':'#ffce3a','inferred':'#e97bf2','occluded':'#ff7962','cropped':'#e2e2e2'}[status]
        if status=='visible':
            dr.line(pts,fill=col,width=2)
        else:
            for a,b in zip(np.array(pts),np.array(pts[1:])):
                d=np.linalg.norm(b-a)
                for s in np.arange(0,d,14):
                    dr.line([tuple(a+(b-a)*s/d),tuple(a+(b-a)*min(s+7,d)/d)],fill=col,width=2)
        if len(pts)==1: dr.ellipse((pts[0][0]-3,pts[0][1]-3,pts[0][0]+3,pts[0][1]+3),outline=col,width=2)
        sid=ft['structure']
        if sid not in seen:
            seen.add(sid)
            label(dr,pts[0],sid.replace('STR_',''),col,18 if side=='above' else 11)
def measure_edges(stage,side,scene,ref,cache=None,folder=None):
    cache = cache or ROOT/f"build/comparison_{stage}"
    folder = folder or OUT/stage
    w,h=ref.size
    m=np.array(json.loads((cache/f'{side}.json').read_text()))
    edges,ids,depth = visible_edges(scene,m,w,h,with_depth=True)
    np.savez_compressed(cache/f"{side}_visibility.npz", ids=ids.astype(np.int16), inv_depth=depth)
    data=np.asarray(ref).copy()
    mask=Image.fromarray(edges)
    rim=np.asarray(mask.convert('L').filter(ImageFilter.MaxFilter(3)))>0
    data[rim] = data[rim]//3
    data[edges]=[0,246,255]
    overlay=Image.fromarray(data)
    dr=ImageDraw.Draw(overlay)
    label(dr,(12,h-32),f'{side} / {stage}   |   cyan: visible mesh edges', '#00f6ff',22)
    overlay.save(folder/f'{side}_edges.jpg',quality=95)
    annotated=overlay.copy()
    render_traces(annotated,side)
    for name,box in CROPS[side].items():
        crop=annotated.crop(box)
        if side=='below':crop=crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST)
        label(ImageDraw.Draw(crop),(6,5),f'{stage} / {name}    mesh cyan   plate gold', 'white',16)
        crop.save(folder/f'{name}.jpg',quality=94)
    names=scene['names']
    edge_y,edge_x=np.where(edges)
    owners=ids[edge_y,edge_x]
    metrics=[]
    for ft in TRACES[side]['features']:
        if ft['status']!='visible':continue
        sid=ft['structure']
        if sid.startswith('GAP'): continue
        keep=np.isin(owners,[i for i,s in enumerate(names) if s==ft.get('edge_owner',sid) or s.startswith(ft.get('edge_owner',sid)+'_')])
        xy=np.column_stack((edge_x[keep],edge_y[keep])).astype(float)
        pts=np.array(ft['points'])
        samples=[pts[0]]
        for a,b in zip(pts,pts[1:]):
            samples.extend(np.linspace(a,b,max(2,round(np.linalg.norm(b-a)/5)),endpoint=True)[1:])
        # Only edges belonging to this structure can contribute. This is a directed
        # coverage diagnostic; a nearby unrelated crease on the same mesh can score low.
        deltas=[]
        for point in samples:
            if len(xy):
                diff=xy-point
                deltas.append(diff[np.argmin(np.einsum('ij,ij->i',diff,diff))])
        result=dict(structure=sid,feature=ft['feature'].strip(),held_out=ft['held_out'])
        if stage in ('before','after') and sid=='STR_NorthRoundTurret' and result['feature']=='crown':
            result.update(held_out=False,role='fitted',historically_held_out=True)
        if deltas:
            dist=np.linalg.norm(deltas,axis=1)
            k = np.argsort(dist)[round(.95*(len(dist)-1))]
            result.update(p95_sample_delta_px=np.round(deltas[k],1).tolist(),
                          p95_sample_ref_px=np.round(samples[k],1).tolist(),mean_px=round(np.mean(dist),1),p95_px=round(np.percentile(dist,95),1),
                          start_to_nearest_edge_px=deltas[0].astype(int).tolist())
        else: result['status']='no visible owner edge'
        metrics.append(result)
    (folder/f'{side}_coverage.json').write_text(json.dumps(metrics,indent=1)+'\n')

if __name__=='__main__':
    for side in ['above','below']:
        ref=Image.open(ROOT/'reference'/f'{side}.png').convert('RGB')
        traced=ref.copy();render_traces(traced,side)
        label(ImageDraw.Draw(traced),(8,traced.height-28),'Plate trace    gold visible    coral occluded    magenta inferred    white cropped','white',19)
        traced.save(OUT/f'{side}_trace.jpg',quality=95)
        grid = Image.open(OUT/'grids'/f'{side}_0.jpg').convert('RGB')
        render_traces(grid,side)
        label(ImageDraw.Draw(grid),(8,grid.height-32),'Native pixel grid    gold visible    coral occluded    magenta inferred    white cropped','white',19)
        grid.save(OUT/f'{side}_trace_grid.jpg',quality=94)
        for stage in sys.argv[1:]:
            measure_edges(stage,side,np.load(ROOT/f'build/comparison_{stage}/scene.npz'),ref)
