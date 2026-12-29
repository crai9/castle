from grove16 import *
def prepare16(name='Postern16',tag='n16',ctor=setup16,roster=roster16,forest=forest16,canopy=canopy16,extra=None,walk=None,site=None,scheme=None,wall=ward15,desc='South cliff room with shielded landing and rising parapet'):
 X=wall.site14()if site is None else site
 p,s=scheme if scheme is not None else model15.plan15()
 live12.inside=emit16
 live12.forest4=forest;live12.clean5=model15.clean13;live12.clip5=canopy
 paths={**wall.tunnel14(X),**walk16(),**(walk or {})}
 live12.packet12(name,tag,model15.d12,ctor,roster,dict(south_court=X,postern=X16,study=desc,**(extra or {})),paths)
 d=R/name
 dump(d/'watershed.json',dict(terrain=p,south=s,views=pairs15()['core'],source='Cloister15',cut=X16))
 g=dict(np.load(M/(tag+'-raw.npz')))
 r=wall.pass14(g,X);dump(d/'screen.json',r)
 assert max(abs(np.array(r['treads']['dz'])))<.001
 assert all(b['maximum']<.001 for b in r['walk'].values())
 route=report16(g,False)
 assert all(a['maximum']<.001 for a in route.values())
 dump(d/'postern.json',route)
if __name__=='__main__':prepare16(*sys.argv[1:])
