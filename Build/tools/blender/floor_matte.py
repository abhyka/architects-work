"""Matte floors after the A@W event photo (15 Dec 2026, Halim: "it should be matte"): the fair's floor is dark carpet with
a matte white zebra path (it links the two halls through the corridor); the globes glow on it but are not mirrored. The model's hall floor was polished concrete with a thin
glossy clear coat, which mirrored the globes, lamps and LED branches.

  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/floor_matte.py -- [--save]
Without --save it only changes the open scene (to render tests in the same run: add a second -P render_client_mockups.py).
"""
import bpy, sys

def is_floor(o):
    n = o.name.lower()
    return o.type == 'MESH' and 'globe' not in n and (any(k in n for k in ('floor', 'carpet', 'stripe', 'zebra', 'walkway', 'plank'))
        or (o.dimensions.z < .06 and o.matrix_world.translation.z < .15 and max(o.dimensions) > .8 and not any(k in n for k in ('projection', 'frame', 'canvas'))))

done = set()
for o in bpy.context.scene.objects:
    if not is_floor(o): continue
    for sl in o.material_slots:
        m = sl.material
        if not m or not m.use_nodes or m.name in done: continue
        for n in m.node_tree.nodes:
            if n.type != 'BSDF_PRINCIPLED': continue
            old = []
            for k, v in (('Roughness', 1.0), ('Specular IOR Level', 0.05), ('Coat Weight', 0.0)):
                i = n.inputs[k]; old.append('linked' if i.is_linked else round(i.default_value, 2))
                for l in list(i.links): m.node_tree.links.remove(l)
                i.default_value = v
            print('MATTE', o.name, '|', m.name, '| roughness, specular, coat were', old)
        done.add(m.name)
if '--save' in sys.argv:
    bpy.ops.wm.save_mainfile(); print('SAVED')
