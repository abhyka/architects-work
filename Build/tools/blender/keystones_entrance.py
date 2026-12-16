"""Short keystones and entrance light (16 Dec 2026, Halim: "go back to old keystones (short ones), keep their positions
and shading as it is now; add some lights to the entrance area, it is pitch black").

Run headless (from the thesis folder), after layout_7x7.py and floor_matte.py:
  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/keystones_entrance.py -- [--save]

Keystones: the original egg (85 cm wide, 96 cm high; layout_7x7.py had narrowed it to 40 cm) comes back from the model's
backup. Only the shapes are swapped: position, direction (touch surface toward the visitors) and materials stay.
Entrance hall (x 36.9 .. 51.3, y -32.3 .. -5.4): opal globes along the way in, like the Hall 4 walk, and a soft spot where
the way in meets the corridor. The overhead wash is in bake_venue_web.py (WASH), with the other halls' wash.
"""
import bpy, os, math, sys
from mathutils import Vector as V
D, s = bpy.data, bpy.context.scene
THESIS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OLD = os.path.join(THESIS, 'Blender', 'venue_walkthrough_before_layout_7x7_15dec.blend')
PARTS = ('body', 'base', 'sensor-lid')

def centre(o):
    c = [o.matrix_world @ v.co for v in o.data.vertices]
    lo, hi = [min(p[i] for p in c) for i in range(3)], [max(p[i] for p in c) for i in range(3)]
    return V(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0)), [hi[i] - lo[i] for i in range(3)]

if not D.objects['keystone-01-body'].get('short'):
    names = [f'keystone-01-{p}' for p in PARTS]
    with D.libraries.load(OLD) as (src, dst): dst.objects = list(names)
    old = {p: o.data for p, o in zip(PARTS, dst.objects)}; loaded = list(dst.objects)
    for k in (1, 2, 3, 4):
        root, body = D.objects[f'keystone-0{k}'], D.objects[f'keystone-0{k}-body']
        was, _ = centre(body)
        for p in PARTS:
            o = D.objects[f'keystone-0{k}-{p}']; mats = [m.material for m in o.material_slots]
            o.data = old[p].copy()
            for i, m in enumerate(mats): o.data.materials[i] = m      # shading as it is now
        body['short'] = True; bpy.context.view_layer.update()
        now, _ = centre(body); root.location += was - now
        bpy.context.view_layer.update(); c, size = centre(body)
        print(f'STONE K{k} centre {c.x:.2f} {c.y:.2f} (was {was.x:.2f} {was.y:.2f}) size', [round(x, 2) for x in size])
    for o in loaded: D.objects.remove(o, do_unlink=True)

col = D.collections.get('entrance-light')
if col:
    for o in list(col.objects): D.objects.remove(o, do_unlink=True)
else:
    col = D.collections.new('entrance-light'); s.collection.children.link(col)
src = D.objects['floor-globe-corr-00']
for i, y in enumerate((-8.5, -13.0, -17.5, -22.0, -26.5)):
    for side, x in (('w', 41.4), ('e', 47.0)):
        g = src.copy(); g.name = f'floor-globe-entrance-{i}{side}'; g.location = (x, y, src.location.z); col.objects.link(g)
l = D.objects.new('entrance-spot', D.lights.new('entrance-spot', 'SPOT')); col.objects.link(l)
l.location = (44.2, -4.9, 4.3); d = l.data; d.energy = 420; d.color = (1, .84, .68); d.spot_size = math.radians(110); d.spot_blend = 1; d.shadow_soft_size = .4
l.rotation_euler = (V((44.2, -1.2, .9)) - l.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.view_layer.update(); print('ENTRANCE', len(col.objects), 'objects', flush=True)
if '--save' in sys.argv: bpy.ops.wm.save_mainfile(); print('SAVED')
