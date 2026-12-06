"""Make same-camera review sheets from the two reopened checkpoint captures."""
import json
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from check_turret import ROOT, SPEC, FEATURES

GOLD, CYAN, PINK = '#ffd138','#00ffff','#ff8fd7'


def panel(im, title):
    frame = Image.new('RGB',(im.width,im.height+34),'#172025')
    frame.paste(im,(0,34))
    ImageDraw.Draw(frame).text((10,7),title,fill='white',font=ImageFont.load_default(size=17))
    return frame


def sheet(panels, cols, path):
    w,h = panels[0].size
    out = Image.new('RGB',(cols*w,h*((len(panels)+cols-1)//cols)),'#172025')
    for i,im in enumerate(panels):
        out.paste(im,(w*(i%cols),h*(i//cols)))
    out.save(path)


def pick_grid(out):
    box = SPEC['crop']
    ref = Image.open(ROOT/'reference/above.png')
    im = ref.crop(tuple(box)).resize(((box[2]-box[0])*2,(box[3]-box[1])*2))
    d = ImageDraw.Draw(im)
    for x in range(1375,1780,25):
        u = (x-box[0])*2
        d.line((u,0,u,im.height),fill='#586963')
        d.text((u+2,1),str(x))
    for y in range(425,675,25):
        v = (y-box[1])*2
        d.line((0,v,im.width,v),fill='#586963')
        d.text((2,v),str(y))
    for key,color in [('crown','gold'),('rim','#ff80ec'),('gap_left','coral'),('gap_right','coral')]:
        pts = [((x-box[0])*2,(y-box[1])*2) for x,y in FEATURES[key]['points']]
        if len(pts)>1:
            d.line(pts,fill=color,width=2)
        x,y = pts[0]
        d.ellipse((x-4,y-4,x+4,y+4),outline=color,width=2)
        d.text((x-40,y+10),key,fill=color,stroke_width=2,stroke_fill='black')
    d.line([(634,135),(638,332)],fill='coral',width=2)
    d.text((640,195),'roof return',fill='coral',stroke_width=2,stroke_fill='black')
    im.save(out/'picks.png')


def make_review(base, after, out):
    out.mkdir(parents=True,exist_ok=True)
    pick_grid(out)
    box = tuple(SPEC['crop'])
    ref = Image.open(ROOT/'reference/above.png').convert('RGB')
    panels,wide,lower = [],[],[]
    for title,folder in [('Before',base),('After',after)]:
        curves = np.load(folder/'contours.npz')
        render = Image.open(folder/'above.png')
        def enlarge(im):
            return im.crop(box).resize(((box[2]-box[0])*2,(box[3]-box[1])*2),Image.Resampling.NEAREST)
        panels.append(panel(enlarge(render),f'{title}  |  aerial camera, 2× native pixels'))
        im = ref.copy()
        d = ImageDraw.Draw(im)
        for key in ('crown','rim'):
            d.line(list(map(tuple,FEATURES[key]['points'])),fill=GOLD if key=='crown' else PINK,width=2)
            if key in curves:
                d.point(list(map(tuple,np.rint(curves[key]).astype(int))),fill=CYAN)
        panels.append(panel(enlarge(im),f'{title}  |  plate crest in gold, reserved rim in pink, measured mesh in cyan'))
        wide.append(panel(im.crop((990,392,1810,667)),f'{title}  |  full crown extent through the frozen aerial camera'))
        low = Image.open(folder/'below.png').convert('RGB')
        low.thumbnail((842,468))
        lower.append(panel(low,f'{title}  |  lower camera, full frame'))
    sheet([panels[0],panels[2],panels[1],panels[3]],2,out/'crown.png')
    sheet(wide,1,out/'overlap.png')
    sheet(lower,2,out/'lower.jpg')
    # The unresolved garden and crag rows use the historical owner-edge diagnostic.
    for name,side,key in [('garden','above','front walk edge'),('crag','below','left crag break')]:
        spec=json.loads((ROOT/'specs/phase1/plate_traces.json').read_text())
        ft=next(f for f in spec[side]['features'] if f['feature'].strip()==key)
        pts=np.asarray(ft['points'])
        box=(*np.maximum(0,pts.min(axis=0)-50),*np.minimum(spec[side]['size'],pts.max(axis=0)+51))
        im=Image.open(after/f'{side}_edges.jpg').convert('RGB')
        ImageDraw.Draw(im).line(list(map(tuple,pts)),fill=GOLD,width=3)
        crop=im.crop(box);crop.thumbnail((1000,550))
        panel(crop,f'{key}  |  painted edge in gold, visible mesh in cyan').save(out/f'{name}.jpg')
