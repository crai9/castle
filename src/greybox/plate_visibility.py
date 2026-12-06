"""Visible object boundaries, sharp creases and depth discontinuities on evaluated geometry."""
import ctypes
from pathlib import Path
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[2]

def evaluated_triangles(scene, deps):
    vertices, faces, owners, names = [], [], [], []
    offset = 0
    for obj in sorted(scene.objects, key=lambda o: o.name):
        if obj.type != 'MESH' or obj.hide_render or any(c.hide_render for c in obj.users_collection):
            continue
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        v = np.empty(len(mesh.vertices)*3, np.float32)
        mesh.vertices.foreach_get('co', v)
        m = np.asarray(ev.matrix_world)
        vertices.append(v.reshape(-1,3) @ m[:3,:3].T + m[:3,3])
        f = np.empty(len(mesh.loop_triangles)*3, np.int32)
        mesh.loop_triangles.foreach_get('vertices', f)
        faces.append(f.reshape(-1,3) + offset)
        owners.extend([len(names)] * (len(f)//3))
        names.append(obj.name)
        offset += len(v)//3
        ev.to_mesh_clear()
    return dict(v=np.concatenate(vertices), f=np.concatenate(faces), ids=np.asarray(owners), names=np.asarray(names))


def raster_faces(scene,m,w,h):
    v,f=scene['v'],scene['f']
    m=np.asarray(m,dtype=np.float64)
    f=np.ascontiguousarray(f,dtype=np.int32)
    clip=v@m[:,:3].T+m[:,3]
    pts=np.ascontiguousarray(clip[:,[0,1,3]],dtype=np.float64)
    depth=np.zeros((h,w),np.float32)
    faces=np.full((h,w),-1,np.int32)
    lib = ROOT/'build/phase1_raster.so'
    source = ROOT/'src/verify/visible_faces.c'
    if not lib.exists() or lib.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(['cc','-O3','-shared','-fPIC',str(source),'-o',str(lib)], check=True)
    raster = ctypes.CDLL(str(lib)).raster
    ptr=ctypes.c_void_p
    raster.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_int,ptr,ptr]
    raster(pts.ctypes.data,f.ctypes.data,len(f),w,h,depth.ctypes.data,faces.ctypes.data)
    return faces, depth


def visible_edges(scene,m,w,h,with_depth=False):
    faces, depth = raster_faces(scene,m,w,h)
    v,f = scene["v"],scene["f"]
    tri=v[f]; normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)
    ids=np.r_[scene['ids'],-1][faces]
    edges=np.zeros((h,w),bool)
    for axis in [0,1]:
        other=np.roll(faces,1,axis)
        boundary=ids!=np.roll(ids,1,axis)
        diff=(faces!=other)&(faces>=0)&(other>=0)
        boundary[diff]|=(normal[faces[diff]]*normal[other[diff]]).sum(axis=1)<.90
        boundary |= diff & (abs(depth-np.roll(depth,1,axis))>.00008)
        # Assign foreground side of each discontinuity, including depth-tied creases.
        prev=np.roll(depth,1,axis)
        edges |= (boundary & (depth>=prev))|np.roll(boundary & (depth<prev),-1,axis)
    edges&=faces>=0
    edges[[0,-1],:]=False;edges[:,[0,-1]]=False
    if with_depth:
        return edges,ids,depth
    return edges,ids
