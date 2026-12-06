"""Draw coordinate grids using full-resolution top-left pixel coordinates."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'renders/phase1/comparison/grids'
OUT.mkdir(exist_ok=True,parents=True)
for side,step,boxes in [
    ('above',100,[(0,0,2400,1500),(2100,0,4280,1500),(0,1050,2400,2148),(2100,1050,4280,2148)]),
    ('below',50,[(0,0,900,530),(800,0,1683,530),(0,470,900,935),(800,470,1683,935)])]:
    im=Image.open(ROOT/'reference'/f'{side}.png').convert('RGB')
    for i,box in enumerate([None,*boxes]):
        x,y,r,b=box or (0,0,*im.size)
        tile=im.crop((x,y,r,b))
        dr=ImageDraw.Draw(tile,'RGBA')
        font=ImageFont.load_default(size=22 if side=='above' else 12)
        for u in range((x+step-1)//step*step,r,step):
            dr.line((u-x,0,u-x,b-y), fill=(0,255,255,85),width=1)
            dr.text((u-x+2,3),str(u),font=font,fill='white',stroke_width=2,stroke_fill='black')
        for v in range((y+step-1)//step*step,b,step):
            dr.line((0,v-y,r-x,v-y),fill=(255,220,40,85),width=1)
            dr.text((3,v-y+2),str(v),font=font,fill='white',stroke_width=2,stroke_fill='black')
        tile.save(OUT/f'{side}_{i}.jpg',quality=92)
