from hill import *
from rise import xs,ys,tops,socket
def selected():
    row=min((row for row in csv.DictReader((M/'span-fit.csv').open()) if row['rule']=='supported'),key=lambda row:float(row['tip_RMS']))
    return {tag:np.array([float(row[j+str(i+1)])for j in 'xyz']) for i,tag in enumerate(ids)}
def settings(key):
    return load(P/key/'design.json')
def rigid_tower(v,name,spec):
    tag=name.split('_')[1]
    moved=shift(v,tag,spec['towers'])
    if name.endswith('_Foot'):
        moved[np.isclose(v[:,2],17),2]=17
    return moved
def proposal(key,amount,pos):
    return dict(version=key,retreat=amount,towers=dims(pos),tip_positions=pos,stationX=xs,stationY=ys,tops=tops,socket=socket)
def simulate(a,spec):
    b=preview(a,spec['retreat'])
    for n in a['names']:
        if n.startswith(('West_S01_','West_S02_')):
            j=tri(a,n);b['v'][j]=rigid_tower(a['v'][j],n,spec)
    return b
