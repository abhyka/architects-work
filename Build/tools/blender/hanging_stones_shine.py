"""Shinier hanging stones (16 Dec 2026, Halim: "make the hanging stones have a shinier material").

  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/hanging_stones_shine.py -- [--look crystal|mirror] [--save]

They were milky: a soft inner glow, 15 % matte, slightly rough, and nothing bright around to reflect.
  crystal  clear polished glass, stronger refraction, the colour shimmer (thin film) stays
  mirror   polished like a silver pearl (tried: reads almost black in the dark hall)
Four thin light strips give them something to mirror; light linking keeps the strips off everything else.
"""
import bpy, sys
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RIM, STRIP = 0.4, 2.0
LOOK = argv[argv.index('--look') + 1] if '--look' in argv else 'crystal'
D, s = bpy.data, bpy.context.scene
m = D.materials['Stone_Prism_Opal']; nt = m.node_tree; b = nt.nodes['Principled BSDF']; i = b.inputs
def put(name, v):
    for l in list(i[name].links): nt.links.remove(l)
    i[name].default_value = v
put('Roughness', 0.0); put('Specular IOR Level', 1.0); put('Coat Weight', 1.0); put('Coat Roughness', 0.0); put('Coat IOR', 1.8)
nt.nodes['Bump'].inputs['Strength'].default_value = 0.02                  # the fine ripple blurred the reflections
if LOOK == 'crystal':
    put('Transmission Weight', 1.0); put('Metallic', 0.0); put('IOR', 1.75); put('Base Color', (1, 1, 1, 1))
    g = nt.nodes.get('shine_rim') or nt.nodes.new('ShaderNodeMath'); g.name = g.label = 'shine_rim'; g.operation = 'MULTIPLY'
    nt.links.new(nt.nodes['FrontOnly'].outputs[0], g.inputs[0]); g.inputs[1].default_value = RIM      # part of the old coloured glow
    nt.links.new(g.outputs[0], i['Emission Strength'])
else:
    put('Transmission Weight', 0.0); put('Metallic', 1.0); put('IOR', 1.5); put('Emission Strength', 0.0); put('Base Color', (.86, .88, .92, 1))

stones = next(o for o in s.objects if o.type == 'MESH' and any(x.material == m for x in o.material_slots))
only = D.collections.get('hanging-stones-only') or D.collections.new('hanging-stones-only')     # light linking, not in the scene
if stones.name not in only.objects: only.objects.link(stones)
col = D.collections.get('hanging-strips')
if col:
    for o in list(col.objects): D.objects.remove(o, do_unlink=True)
else:
    col = D.collections.new('hanging-strips'); s.collection.children.link(col)
for k, (x, y, z, rx, ry, sx, sy, w) in enumerate((      # along the trusses on both sides, one in front, one low at the back
        (-9.0, 2.4, 4.9, -1.0, 0, 8.0, .10, 60), (-9.0, -7.1, 4.9, 1.0, 0, 8.0, .10, 60),
        (-2.6, -2.33, 4.9, 0, 1.0, .10, 7.0, 60), (-15.0, -2.33, 3.0, 0, -1.7, .10, 7.0, 45))):
    ld = D.lights.new(f'hanging-strip-{k}', 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sx, sy; ld.energy = w * STRIP; ld.color = (1, .95, .88)
    o = D.objects.new(ld.name, ld); col.objects.link(o); o.location = (x, y, z); o.rotation_euler = (rx, ry, 0)
    o.light_linking.receiver_collection = only; o.visible_camera = False
print('SHINE', LOOK, stones.name, flush=True)
if '--save' in sys.argv: bpy.ops.wm.save_mainfile(); print('SAVED')
