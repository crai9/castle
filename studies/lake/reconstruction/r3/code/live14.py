from ward14 import *
def prepare14(folder,tag,ctor=setup14,roster=use12,site=None,watershed=None,forest=forest13,clean=clean13,canopy=canopy13,desc='South gallery and turning stair',wall=None):
 p,s=plan13()if watershed is None else watershed
 X=site14()if site is None else site
 live12.forest4=forest;live12.clean5=clean;live12.clip5=canopy
 walk=tunnel14(X) if wall is None else wall.tunnel14(X)
 packet12(folder,tag,d12,ctor,roster,dict(south_court=X,study=desc),walk)
 d=R/folder
 dump(d/'watershed.json',dict(terrain=p,south=s,views=rigs13()['P'],source='Loch13'))
 r=(pass14 if wall is None else wall.pass14)(dict(np.load(M/(tag+'-raw.npz'))),X)
 dump(d/'screen.json',r)
 assert max(abs(np.array(r['treads']['dz'])))<.001
 assert all(b['maximum']<.001 for b in r['walk'].values())
if __name__=='__main__':prepare14(*sys.argv[1:],desc='Two polygonal drums, 53 risers and an eight-window south gallery')
