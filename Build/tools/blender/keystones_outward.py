"""Turn the keystones outward (16 Dec 2026, Halim: "rotate each keystone so their angled side looks outwards from the
center"): the slanted touch surface of every stone faces away from the middle of the four stones. Positions, shapes and
materials stay. Safe to run again (it measures the present direction first).

  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/keystones_outward.py -- [--save]
"""
import bpy, math, sys
from mathutils import Vector as V, Matrix as M
D = bpy.data

def centre(o):
    c = [o.matrix_world @ v.co for v in o.data.vertices]
    return V([(min(p[i] for p in c) + max(p[i] for p in c)) / 2 for i in (0, 1)] + [0]), min(p.z for p in c), max(p.z for p in c)

def facing(o):
    """horizontal direction of the slanted top (degrees)"""
    _, lo, hi = centre(o); R = o.matrix_world.to_3x3().inverted().transposed(); n = V()
    for p in o.data.polygons:
        q = (R @ p.normal).normalized()
        if q.z > .8 and (o.matrix_world @ p.center).z > lo + .75 * (hi - lo): n += q * p.area
    return math.degrees(math.atan2(n.y, n.x))

S = [(D.objects[f'keystone-0{k}'], D.objects[f'keystone-0{k}-body']) for k in (1, 2, 3, 4)]
mid = sum((centre(b)[0] for _, b in S), V()) / 4
for root, body in S:
    c = centre(body)[0]; was = facing(body); want = math.degrees(math.atan2(c.y - mid.y, c.x - mid.x))
    root.matrix_world = M.Translation(c) @ M.Rotation(math.radians(want - was), 4, 'Z') @ M.Translation(-c) @ root.matrix_world
    bpy.context.view_layer.update(); n = centre(body)[0]
    print(f'OUTWARD {root.name} centre {n.x:.2f} {n.y:.2f} (was {c.x:.2f} {c.y:.2f}) faces {facing(body):.0f} deg (was {was:.0f}, wanted {want:.0f})', flush=True)
if '--save' in sys.argv: bpy.ops.wm.save_mainfile(); print('SAVED')
