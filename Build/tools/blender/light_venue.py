"""light_venue.py - A@W Kortrijk lighting and venue surfaces on the trimmed venue model.

Run after trim_venue.py (works on the trimmed file and saves it in place):
    /Applications/Blender.app/Contents/MacOS/Blender --background Blender/venue_trimmed.blend \
        --python Build/tools/blender/light_venue.py

Sources (13 Dec 2026):
- Kortrijk Xpo technical datasheets:
  - Hall 4: polished concrete floor, concrete-slab walls, steel-beam ceiling, LED round + tube lights.
  - Hall 5: asphalt-concrete floor, Gyproc ceiling, LED lights + uplighters on the walls.
- A@W event photo (architectatwork.com, A@W Kortrijk page): the hall lighting is off, so the hall reads black.
  Stands are black truss with black drapes and brightly lit white interiors; glowing globes stand on the floor
  along the aisles; spots leave pools of light on a dark floor; the entrance area is normally lit.
"""
import bpy

D = bpy.data
sc = bpy.context.scene
log = []


def principled(name, rgb, rough, metal=0.0, coat=0.0):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat
    m.diffuse_color = (*rgb, 1)
    return m


# ---------------------------------------------------------------- hall lights off (A@W darkens the hall)
for name, strength in (('HallLight_RoundLED_Cool', 0.15), ('HallLight_Tube_Warm', 0.1)):
    m = D.materials.get(name)
    if m:
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION':
                n.inputs['Strength'].default_value = strength
fill = [o for o in D.objects if o.type == 'LIGHT' and o.users_collection and o.users_collection[0].name == 'lights-fill']
for o in fill:
    o.data.energy = 6.0                       # only a trace of the hall around the stands
    o.data.color = (0.85, 0.9, 1.0)
log.append('hall lights: fixtures barely glow (30/20 -> 0.15/0.1), %d fill lights 240 -> 6 W' % len(fill))

# ---------------------------------------------------------------- stands: black truss, bright white interiors
for m in D.materials:
    if m.name.startswith('Riging'):
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1)
        b.inputs['Metallic'].default_value = 0.6
        b.inputs['Roughness'].default_value = 0.45
        m.diffuse_color = (0.012, 0.012, 0.014, 1)
spots = [o for o in D.objects if o.type == 'LIGHT' and o.users_collection and o.users_collection[0].name == 'stand-lights']
for o in spots:
    o.data.energy = 1000.0
    o.data.color = (1.0, 0.93, 0.85)          # about 4000 K: the stands in the photo read neutral white
log.append('truss black (powder-coated, as the A@W stand system); %d stand spots 350 W 3000 K -> 1000 W ~4000 K (stand interiors read bright, as in the photo)' % len(spots))

# ---------------------------------------------------------------- floor globes glow, each with a small light inside
g = D.materials.get('Globe_Opal_White')
if g:
    b = g.node_tree.nodes.get('Principled BSDF')
    b.inputs['Emission Strength'].default_value = 6.0
    for l in list(b.inputs['Emission Color'].links):
        g.node_tree.links.remove(l)
    b.inputs['Emission Color'].default_value = (1.0, 0.95, 0.88, 1)
coll = D.collections['lights-globes']
for o in [o for o in D.objects if o.type == 'MESH' and o.name.startswith('floor-globe')]:
    name = o.name + '-glow'
    if name in D.objects:
        continue
    ld = D.lights.new(name, 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = 25.0, (1.0, 0.95, 0.88), 0.2
    lo = D.objects.new(name, ld)
    c = sum((o.matrix_world @ __import__('mathutils').Vector(v) for v in o.bound_box), __import__('mathutils').Vector()) / 8
    lo.location = c
    coll.objects.link(lo)
log.append('floor globes glow (emission 6) with a 25 W point light inside each')

# ---------------------------------------------------------------- floors per hall (datasheets)
floor = D.objects.get('hall-floor')
if floor:
    concrete = principled('Hall4_Floor_PolishedConcrete', (0.045, 0.045, 0.047), 0.32, coat=0.15)
    asphalt = principled('Hall5_Floor_AsphaltConcrete', (0.03, 0.03, 0.03), 0.75)
    floor.data.materials.clear()
    floor.data.materials.append(concrete)
    floor.data.materials.append(asphalt)
    for p in floor.data.polygons:
        c = floor.matrix_world @ p.center
        p.material_index = 1 if c.x > 63.2 else 0
    log.append('floor: Hall 4, corridor and lobby polished concrete (dark, satin); Hall 5 asphalt concrete')

# ---------------------------------------------------------------- Hall 5 uplighters on the walls (dim)
walls = D.objects.get('hall-walls')
ul = D.collections.get('lights-uplighters') or D.collections.new('lights-uplighters')
if ul.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(ul)
x0, y0, x1, y1 = 63.22, -20.0, 86.0, 23.0          # Hall 5 kept area (trim_venue.py KEEP)
pts = []
for i in range(5):
    y = y0 + (i + .5) * (y1 - y0) / 5
    pts += [((x0 + .4, y), (1, 0)), ((x1 - .4, y), (-1, 0))]
for i in range(3):
    x = x0 + (i + .5) * (x1 - x0) / 3
    pts += [((x, y0 + .4), (0, 1)), ((x, y1 - .4), (0, -1))]
for k, ((x, y), (dx, dy)) in enumerate(pts):
    name = 'hall5-uplighter-%02d' % k
    if name in D.objects:
        continue
    ld = D.lights.new(name, 'SPOT')
    ld.energy, ld.color, ld.spot_size, ld.spot_blend = 60.0, (1.0, 0.9, 0.78), 1.2, 0.8
    lo = D.objects.new(name, ld)
    lo.location = (x, y, 0.3)
    import math
    lo.rotation_euler = (math.radians(-12) * (dy if dy else 0) * -1 if dy else 0,
                         math.radians(12) * dx if dx else 0, 0)       # mostly straight up, a little off the wall
    ul.objects.link(lo)
log.append('Hall 5: %d dim wall uplighters (60 W warm), as in the datasheet' % len(pts))

# ---------------------------------------------------------------- world and render
w = sc.world
bg = w.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.004, 0.0045, 0.005, 1)
bg.inputs['Strength'].default_value = 1.0
e = sc.eevee
e.use_raytracing = True
e.ray_tracing_method = 'SCREEN'
e.use_fast_gi = True
e.taa_render_samples = 64
sc.view_settings.view_transform = 'AgX'
log.append('world: near-black ambient; EEVEE ray tracing (screen) + fast GI on')

# ---------------------------------------------------------------- stone lights: dimmer and soft (13 Dec, Halim)
# They washed the projection out with hard-edged pools. Wider edge blend + a bigger lamp radius give soft
# edges and soft shadows; the energy drops so the projection stays the brightest thing on the canvas.
SOFT = {                    # name: (energy W, edge blend 0-1, lamp radius m)
    'Spot': (120.0, 1.0, 0.6),                 # straight over the stones (was 700 W, blend .15, radius 0)
    'hanging-stones-spot': (250.0, 0.8, 0.35),  # grazes the hanging stones (was 500 W, .3, .05)
}
for side in ('north', 'south'):
    for n in ('06', '09', '12'):
        SOFT['stones-%s-%s' % (side, n)] = (850.0, 0.75, 0.35)   # side spots on the hanging stones (was 1500 W, .25, .03)
done = []
for name, (en, blend, radius) in SOFT.items():
    o = D.objects.get(name)
    if o is not None and o.type == 'LIGHT':
        o.data.energy, o.data.spot_blend, o.data.shadow_soft_size = en, blend, radius
        done.append(name)
log.append('stone lights dimmed and softened: %s' % ', '.join(done))

# ---------------------------------------------------------------- pin spots: one soft, narrow spot per keystone
# (Halim: the stones a bit brighter.) Brightening the overhead spot brings the grey disc back, so each stone gets
# its own spot from the truss on the visitors' side, sized to the stone: the stone reads, the projection around
# it stays clean. They follow the stones, so rerun this script after the stones move.
import math
import mathutils
PIN_W, PIN_POOL, PIN_FROM = 300.0, 1.4, 1.6        # watt, pool diameter at the stone (m), offset toward the zone (m)
pins = []
for k in range(1, 5):
    body = D.objects.get('keystone-%02d-body' % k)
    if body is None:
        continue
    bb = [body.matrix_world @ mathutils.Vector(c) for c in body.bound_box]
    tgt = sum(bb, mathutils.Vector()) / 8                            # stone centre (about 0.5 m up)
    pos = mathutils.Vector((tgt.x + PIN_FROM, tgt.y, 4.75))          # on the truss line, toward the zone (+x)
    name = 'stone-pin-K%d' % k
    lo = D.objects.get(name)
    if lo is None:
        lo = D.objects.new(name, D.lights.new(name, 'SPOT'))
        D.collections['lights-canvas'].objects.link(lo)
    d = (tgt - pos)
    lo.location = pos
    lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    ld = lo.data
    ld.energy, ld.color = PIN_W, (1.0, 0.96, 0.9)
    ld.spot_size = 2 * math.atan((PIN_POOL / 2) / d.length)
    ld.spot_blend, ld.shadow_soft_size = 0.7, 0.15
    pins.append(name)
log.append('pin spots on the keystones: %s (%d W, %.1f m pool, soft edge)' % (', '.join(pins), PIN_W, PIN_POOL))

bpy.ops.wm.save_mainfile(compress=True)
for line in log:
    print('LIGHT', line)
