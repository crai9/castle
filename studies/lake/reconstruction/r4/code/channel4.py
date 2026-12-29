"""Test a measured water route against two local numerical meshes. Pass the model file explicitly."""
import os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
            'NUMEXPR_NUM_THREADS','OPENCV_FOR_THREADS_NUM','BLIS_NUM_THREADS'):
    os.environ[var]='1'
import argparse
import json
from pathlib import Path
import numpy as np

def cross(a,b):
    return a[:,0]*b[:,1]-a[:,1]*b[:,0]

def point_d2(p,a,b):
    d=b-a
    den=np.einsum('ij,ij->i',d,d)
    t=np.einsum('ij,ij->i',d,p-a)/np.where(den>0,den,1.)
    e=p-(a+np.clip(t,0.,1.)[:,None]*d)
    return np.einsum('ij,ij->i',e,e)

def distances(a,b,poly):
    """Paired segment-to-closed-convex-polygon distance, retaining degenerate lines/points."""
    d2=np.full(len(a),np.inf)
    left=np.ones((2,len(a)),bool)
    right=left.copy()
    for i in range(poly.shape[1]):
        u=poly[:,i-1]
        v=poly[:,i]
        side=np.array([cross(v-u,a-u),cross(v-u,b-u)])
        left&=side>0
        right&=side<0
        crosses=(side[0]*side[1]<0)&(cross(b-a,u-a)*cross(b-a,v-a)<0)
        d2[crosses]=0
        for p,q,r in ((a,u,v),(b,u,v),(u,a,b),(v,a,b)):
            np.minimum(d2,point_d2(p,q,r),out=d2)
    d2[(left|right).any(0)]=0
    return np.sqrt(d2)

def pairs(route,geo,limit):
    """Enumerate all pairs of XY bounding boxes overlapping after square inflation."""
    low=geo[:,:,:2].min(1)-limit
    high=geo[:,:,:2].max(1)+limit
    lo=np.searchsorted(route[1:,1],low[:,1],side='left')
    hi=np.searchsorted(route[:-1,1],high[:,1],side='right')
    counts=hi-lo
    n=int(counts.sum())
    if n>300000 and len(geo)>1:
        k=len(geo)//2
        for s,t in ((0,k),(k,len(geo))):
            for i,j in pairs(route,geo[s:t],limit):
                yield i+s,j
        return
    if not n:
        return
    i=np.repeat(np.arange(len(geo)),counts)
    j=np.arange(n)+(lo-np.cumsum(counts)+counts)[i]
    x=route[j,0]; y=route[j+1,0]
    ok=(np.maximum(x,y)>=low[i,0])&(np.minimum(x,y)<=high[i,0])
    if ok.any():
        yield i[ok],j[ok]

def support(v,f,r,cap,water=False):
    """Check projected top sheet coverage by cancelling opposite directed edges."""
    z=v[f,2]
    top=z.max()
    idx=f[(z==top).all(1) if water else (z>z.min()).all(1)]
    del z
    for k in range(0,len(idx),30000):
        tri=v[idx[k:k+30000],:2].astype(float)
        assert (cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])>0).all()
    a=idx.ravel()
    b=idx[:,[1,2,0]].ravel()
    keys=np.minimum(a,b).astype(np.int64)
    keys*=len(v); keys+=np.maximum(a,b); keys*=2; keys+=a>b
    del a,b
    keys.sort()
    assert (keys[1:]!=keys[:-1]).all()
    eq=keys[1:]//2==keys[:-1]//2
    single=keys[np.r_[True,~eq]&np.r_[~eq,True]]
    del eq,keys
    verts=np.column_stack(np.divmod(single//2,len(v)))
    rev=(single%2)>0
    verts[rev]=verts[rev,::-1]
    edge=v[verts,:2].astype(float)
    a,b=edge[:,0],edge[:,1]
    p=r[0]; side=cross(b-a,p-a)
    winding=int(((a[:,1]<=p[1])&(b[:,1]>p[1])&(side>0)).sum()-
                ((b[:,1]<=p[1])&(a[:,1]>p[1])&(side<0)).sum())
    d=cap
    for i,j in pairs(r,edge,cap):
        d=min(d,float(distances(r[j],r[j+1],edge[i]).min()))
    return dict(z_max=float(top),top_triangles=len(idx),boundary_edges=len(edge),
                start_winding=winding,edge_clearance_m=d,cap=cap)

def clipped(t,h):
    """Order clipped vertices around each polygon by walking from its unique odd corner."""
    above=t[:,:,2]>=h
    count=above.sum(1)
    for k in (3,1,2):
        ix=np.flatnonzero(count==k)
        if not len(ix):continue
        q=t[ix]
        if k==3:
            yield ix,q[:,:,:2]
            continue
        i=(above[ix] if k==1 else ~above[ix]).argmax(1)
        line=np.arange(len(ix))
        a=q[line,i]; b=q[line,(i+1)%3]; c=q[line,(i+2)%3]
        def cut(v):
            return a[:,:2]+(v-a)[:,:2]*((h-a[:,2])/(v[:,2]-a[:,2]))[:,None]
        if k==1:
            yield ix,np.stack((a[:,:2],cut(b),cut(c)),axis=1)
        else:
            yield ix,np.stack((b[:,:2],c[:,:2],cut(c),cut(b)),axis=1)

def read_mesh(file):
    with np.load(file) as z:
        v=z['v'];f=z['f'];names=list(map(str,z['names']));ids=z['ids']
        assert (ids[1:]>=ids[:-1]).all() and ids[0]>=0 and ids[-1]<len(names)
        bounds=np.searchsorted(ids,np.arange(len(names)+1))
    return v,f,names,bounds

def assay(file,r,radius,draft,level=None):
    v,f,names,bounds=read_mesh(file)
    cap=max(25.,radius+1.)
    result=dict(mesh=str(file),triangles=len(f),distance_cap=cap,minimum_m=cap)
    if level is None:
        for name in ('L2_Water','TER_DistantValley'):
            k=names.index(name)
            feat=support(v,f[bounds[k]:bounds[k+1]],r,max(75.,cap),name=='L2_Water')
            result[name]=feat
        level=result['L2_Water']['z_max']
    h=level-draft
    y0=r[0,1]-cap; y1=r[-1,1]+cap
    x0=r[:,0].min()-cap; x1=r[:,0].max()+cap
    tests=0
    for k,name in enumerate(names):
        if name=='L2_Water':continue
        for start in range(bounds[k],bounds[k+1],20000):
            t=v[f[start:min(bounds[k+1],start+20000)]]
            use=(t[:,:,2].max(1).astype(float)>=h)&(t[:,:,1].min(1)<=y1)&(t[:,:,1].max(1)>=y0)
            use&=(t[:,:,0].max(1)>=x0)&(t[:,:,0].min(1)<=x1)
            ids=np.flatnonzero(use)
            if not len(ids):continue
            tri=t[ids].astype(float)
            for i,j in pairs(r,tri,cap):
                for p,poly in clipped(tri[i],h):
                    tests+=len(p)
                    sel=j[p]
                    ds=distances(r[sel],r[sel+1],poly)
                    b=int(ds.argmin())
                    if ds[b]<result['minimum_m']:
                        result.update(minimum_m=float(ds[b]),obj=name,
                                      face=int(start+ids[i[p[b]]]),segment=int(sel[b]))
    result.update(triangle_segment_pairs=tests,plane_z=h)
    return result

def verify(file,path,rear,radius=18.,draft=2.):
    data=np.loadtxt(path,delimiter=',',skiprows=1)
    r=data[:,:2]
    assert np.isfinite(r).all() and np.all(np.diff(r[:,1])>0)
    assert r[0,1]==-225. and r[-1,1]==11400. and radius>0 and draft>0
    a=assay(file,r,radius,draft)
    level=a['L2_Water']['z_max']
    assert np.max(np.abs(data[:,2]-level))<1.e-6
    b=assay(rear,r,radius,draft,level)
    domain=all(a[k]['start_winding']==1 and a[k]['edge_clearance_m']>radius
               for k in ['L2_Water','TER_DistantValley'])
    clearance=min(a['minimum_m'],b['minimum_m'])
    return dict(passed=bool(domain and clearance>radius),vertices=len(r),radius_m=radius,draft_m=draft,
                minimum_plan_m=clearance,model=a,supplement=b)

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('mesh',type=Path)
    args.add_argument('--rear',type=Path,default=Path('build/lake/recon3/measure/J-mountains.npz'))
    args.add_argument('--path',type=Path,default=Path(__file__).with_name('channel.csv'))
    args.add_argument('--radius',type=float,default=18.)
    args.add_argument('--draft',type=float,default=2.)
    p=args.parse_args()
    report=verify(p.mesh,p.path,p.rear,p.radius,p.draft)
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['passed'] else 1)
