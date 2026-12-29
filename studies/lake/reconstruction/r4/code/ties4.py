"""Exact support, real XY/Z gaps, backfaces and order invariance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bake4 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
gpu()
C=check.audit.SceneRaycaster
rc=C.__new__(C)
rc.poly_obj_name=['Support'];rc.poly_is_stair=[True]
rc.verts=list(map(Vector,[(-1.,-1.,0.),(1.,-1.,0.),(0.,1.,0.)]))
def probe(x=0.,z=0.,rev=False):
 rc.polys=[(2,1,0) if rev else (0,1,2)]
 rc.bvh=BVHTree.FromPolygons(rc.verts,rc.polys)
 hit=dict(location=Vector((x,0,z)),normal=Vector((0,1,0)),distance=1.,object='Edge',is_stair=False)
 return rc.ground_support(Vector((x,0,1)),[hit])
assert probe()['object']=='Support' and probe(.5)['is_stair']
assert not any([probe(.500002),probe(-.500002),probe(z=5e-6),probe(z=-5e-6),probe(rev=True),probe(1.)])
print('8 support predicates pass',flush=True)
for label in ('Z','Z2'):
 d=N4/label;s=open3(d/'layout.blend');check_device(s,'METAL')
 rc=C(exclude_humans=True)
 route=check.audit.audit_gate2_walkthrough(check.SPEC,rc)
 assert route==load(d/'layout-checks.json')['route'] and route['passed']
 print('Identical route on reread',label,route['samples_checked'],flush=True)
 del rc
