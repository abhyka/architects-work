"""trim_venue.py - make a lighter copy of the venue model for the installation.

Run (Blender in the background, the source file is never changed):
    /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
        "Blender/floor-plan_final copy.blend" --python Build/tools/blender/trim_venue.py -- Blender/venue_trimmed.blend

What it does (13 Dec 2026, Halim: keep Hall 5, shrink the unused areas so they need no light,
canvas 7 x 4 m from a 0.7 throw ratio at 5 m):
  1. Keeps only the areas in use (KEEP): Hall 4 around the stands and the installation, the corridor,
     the entrance lobby and Hall 5 around its stands and screens. The extruded floor-plan block
     ('Plane', doubled faces) is replaced by a clean floor + walls built from those areas (no roof).
     Hall structure (roof girders, purlins, pipes, hall lights, columns, signs) is cut to the areas.
  2. Lights outside the kept areas are deleted (most of the 176 fill lights).
  3. Keystones: one simplified mesh (about 6 % of the 42k faces) shared by the four stones.
  4. Trusses: a planar + a 0.3 collapse Decimate first in each truss stack (looks the same at eye level); curtains
     subdivide once in the viewport (twice in renders, as before).
  5. Leftovers: old hidden keystone and screen cubes removed; the old v9 video is unlinked and its
     planes become projection surfaces (black placeholder) for the new clip.
  6b. Real heights (Kortrijk Xpo datasheets): Hall 4 10 m, Hall 5 10.1 m; ceiling in collection hall-ceiling.
  6. Canvas marker 7 x 4 m (7 wide, facing the interaction zone, 4 deep), the projection plane on it.
  7. Keystone textures point to //textures/, node groups from Blender's own library are made local.
"""
import math
import sys

import bmesh
import bpy
import mathutils

D = bpy.data
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '//venue_trimmed.blend'

# (x0, y0, x1, y1, wall height) in metres, world space; rectangles touch but never overlap
KEEP = {
    'hall4':    (-24.0, -17.0, 24.85, 12.0, 10.0),    # stands x -20..21, green walls, installation, aisles; 10 m (datasheet)
    'corridor': (24.85, -5.39, 63.22, 0.17, 4.5),     # the tunnel between the halls (4.5 m ceiling)
    'lobby':    (36.86, -32.34, 51.28, -5.39, 10.0),  # entrance block south of the corridor
    'hall5':    (63.22, -20.0, 86.0, 23.0, 10.1),     # stands x 74..82, screens at x 73; 10.1 m (datasheet)
}
CANVAS = (-9.36, -5.83, -5.36, 1.17)     # 4 deep (x) x 7 wide (y), shares its edge with the interaction zone
log = []


def inside(x, y, margin=0.0):
    return any(r[0] - margin <= x <= r[2] + margin and r[1] - margin <= y <= r[3] + margin for r in KEEP.values())


def faces(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    m = e.to_mesh()
    n = len(m.polygons)
    e.to_mesh_clear()
    return n


def total_faces():
    return sum(faces(o) for o in D.objects if o.type == 'MESH')


before = (total_faces(), sum(1 for o in D.objects if o.type == 'LIGHT'))

# ---------------------------------------------------------------- 1. building: floor + walls from KEEP
xs = sorted({v for r in KEEP.values() for v in (r[0], r[2])})
ys = sorted({v for r in KEEP.values() for v in (r[1], r[3])})


def region(cx, cy):
    for r in KEEP.values():
        if r[0] <= cx <= r[2] and r[1] <= cy <= r[3]:
            return r
    return None


cells = {}
for i in range(len(xs) - 1):
    for j in range(len(ys) - 1):
        r = region((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)
        if r:
            cells[(i, j)] = r[4]

fb, wb = bmesh.new(), bmesh.new()
for (i, j), h in cells.items():
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
    fb.faces.new([fb.verts.new(p) for p in ((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0))])
    for (di, dj), (a, b) in (((1, 0), ((x1, y0), (x1, y1))), ((-1, 0), ((x0, y1), (x0, y0))),
                             ((0, 1), ((x1, y1), (x0, y1))), ((0, -1), ((x0, y0), (x1, y0)))):
        nb = cells.get((i + di, j + dj))
        if nb is None:                                   # outside: a full wall
            z0, z1 = 0.0, h
        elif nb < h:                                     # corridor meets a hall: wall above the corridor
            z0, z1 = nb, h
        else:
            continue
        wb.faces.new([wb.verts.new(p) for p in ((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1))])
for bm in (fb, wb):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges)
shell = D.collections['hall-shell']
for name, bm, mat in (('hall-floor', fb, 'Fair_Carpet_Black'), ('hall-walls', wb, 'Hall_Wall_Anthracite')):
    me = D.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(D.materials.get(mat))
    ob = D.objects.new(name, me)
    shell.objects.link(ob)
for n in ('Plane', 'floor-carpet'):
    D.objects.remove(D.objects[n])
log.append('building: extruded floor plan + site carpet replaced by hall-floor (%d cells) and hall-walls, no roof' % len(cells))

# ---------------------------------------------------------------- 1a. real hall heights + a ceiling
# Kortrijk Xpo datasheets: Hall 4 10 m (steel-beam ceiling), Hall 5 10.1 m (Gyproc ceiling); the model was 9 m,
# so the roof structure, hall lights and fill lights go up 1.0 m (Hall 5: 1.1 m)
RAISE = ['roof-girders-hall4', 'roof-girders-hall5', 'roof-purlins-hall4', 'roof-purlins-hall5', 'roof-pipes-yellow-hall4',
         'roof-pipes-yellow-hall5', 'hall-lights-round-hall4', 'hall-lights-round-hall5', 'hall-lights-round-hall5-strip',
         'hall-lights-tubes-hall4', 'hall-lights-tubes-hall5', 'hall-lights-tubes-hall5-strip']
for n in RAISE:
    if n in D.objects:
        D.objects[n].location.z += 1.1 if 'hall5' in n else 1.0
for o in D.collections['lights-fill'].objects:
    o.location.z += 1.1 if o.location.x > 60 else 1.0


def mat(name, rgb, rough, metal=0.0):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m


ceil_steel = mat('Hall4_Ceiling_Steel', (0.03, 0.03, 0.035), 0.6, 0.4)
ceil_gyproc = mat('Hall5_Ceiling_Gyproc', (0.55, 0.55, 0.55), 0.9)
cb = bmesh.new()
for (i, j), h in cells.items():
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
    f = cb.faces.new([cb.verts.new(p) for p in ((x0, y0, h), (x0, y1, h), (x1, y1, h), (x1, y0, h))])
    f.material_index = 1 if x0 >= KEEP['hall5'][0] - 1e-3 else 0
me = D.meshes.new('hall-ceiling')
cb.to_mesh(me)
cb.free()
me.materials.append(ceil_steel)
me.materials.append(ceil_gyproc)
cc = D.collections.new('hall-ceiling')
bpy.context.scene.collection.children.link(cc)
cc.objects.link(D.objects.new('hall-ceiling', me))
log.append('heights: Hall 4 / lobby 10 m, Hall 5 10.1 m, corridor 4.5 m; roof structure and fill lights raised; ceiling in its own collection hall-ceiling (hide it for top views)')

# ---------------------------------------------------------------- 1b. cut hall structure to KEEP
CUT = ['roof-girders-hall4', 'roof-girders-hall5', 'roof-purlins-hall4', 'roof-purlins-hall5',
       'roof-pipes-yellow-hall4', 'roof-pipes-yellow-hall5', 'hall-lights-round-hall4', 'hall-lights-round-hall5',
       'hall-lights-round-hall5-strip', 'hall-lights-tubes-hall4', 'hall-lights-tubes-hall5',
       'hall-lights-tubes-hall5-strip', 'wall-columns', 'wall-firepoints', 'wall-exit-signs', 'wall-gates-hall4',
       'stand-spot-cans']
for n in CUT:
    o = D.objects.get(n)
    if o is None:
        continue
    src = bmesh.new()
    src.from_mesh(o.data)
    src.transform(o.matrix_world)
    out = bmesh.new()
    for x0, y0, x1, y1, _ in KEEP.values():
        bm = src.copy()
        for co, no in (((x0, 0, 0), (-1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, -1, 0)), ((0, y1, 0), (0, 1, 0))):
            geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)
        tmp = D.meshes.new('_tmp')
        bm.to_mesh(tmp)
        bm.free()
        out.from_mesh(tmp)
        D.meshes.remove(tmp)
    src.free()
    out.transform(o.matrix_world.inverted())
    old = len(o.data.polygons)
    out.to_mesh(o.data)
    out.free()
    o.data.update()
    if len(o.data.polygons) == 0:
        D.objects.remove(o)
        log.append('cut %s: nothing inside, removed' % n)
    else:
        log.append('cut %s: %d -> %d faces' % (n, old, len(o.data.polygons)))

# ---------------------------------------------------------------- 2. lights outside the kept areas
gone = {}
for o in [o for o in D.objects if o.type == 'LIGHT']:
    p = o.matrix_world.translation
    if not inside(p.x, p.y, margin=1.0):
        c = o.users_collection[0].name if o.users_collection else '?'
        gone[c] = gone.get(c, 0) + 1
        D.objects.remove(o)
log.append('lights removed outside the kept areas: %s' % gone)

# ---------------------------------------------------------------- 3. keystones: one simplified mesh
body = D.objects['keystone-01-body']
mod = body.modifiers.new('decimate_tmp', 'DECIMATE')
mod.ratio = 0.06
dg = bpy.context.evaluated_depsgraph_get()
low = D.meshes.new_from_object(body.evaluated_get(dg))
low.name = 'keystone-simplified'
body.modifiers.remove(mod)
for o in D.objects:
    if o.type == 'MESH' and o.data.name == 'keystone-low':
        o.data = low
log.append('keystones: 42,236 -> %d faces each (shared mesh keystone-simplified)' % len(low.polygons))

# ---------------------------------------------------------------- 4. trusses and curtains
nt = 0
for o in D.objects:
    if o.type == 'MESH' and o.name.startswith('Thomas Truss'):
        m = o.modifiers.new('Decimate_Planar', 'DECIMATE')
        m.decimate_type = 'DISSOLVE'
        m.angle_limit = math.radians(5)
        c = o.modifiers.new('Decimate_Collapse', 'DECIMATE')   # 0.3 looked the same at eye level (13 Dec test)
        c.ratio = 0.3
        for mm, idx in ((m, 0), (c, 1)):
            while o.modifiers.find(mm.name) > idx:
                with bpy.context.temp_override(object=o):
                    bpy.ops.object.modifier_move_up(modifier=mm.name)
        nt += 1
nc = 0
for o in D.objects:
    for m in o.modifiers:
        if m.type == 'SUBSURF' and m.name == 'Curtain_Smooth':
            m.levels = 1
            nc += 1
log.append('trusses: planar + collapse 0.3 decimate first in %d truss stacks; curtains: %d subdivide once in the viewport (renders unchanged)' % (nt, nc))

# ---------------------------------------------------------------- 5. leftovers and the old video
for n in ('Keystone-01.001', 'Keystone-01.002', 'Keystone-01.004', 'Keystone-01.005', 'Cube', 'Cube.001'):
    if n in D.objects:
        D.objects.remove(D.objects[n])
ph = D.materials.new('projection-placeholder')
ph.diffuse_color = (0, 0, 0, 1)
ph.use_nodes = True
bsdf = ph.node_tree.nodes.get('Principled BSDF')
if bsdf:
    bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
    bsdf.inputs['Roughness'].default_value = 1.0
for old, new in (('2026-12-01_v9_loop_20s', 'projection-canvas'), ('2026-12-01_v9_loop_20s.001', 'projection-hall5-screen')):
    o = D.objects.get(old)
    if o:
        o.name = new
        o.data.name = new
        o.data.materials.clear()
        o.data.materials.append(ph)
for m in [m for m in D.materials if m.name.startswith('2026-12-01_v9_loop_20s')]:
    D.materials.remove(m)
for i in [i for i in D.images if 'loop_20s' in i.name]:
    D.images.remove(i)
log.append('leftovers: 4 old keystone cubes + 2 old screen cubes removed; old v9 video unlinked, its planes are projection-canvas / projection-hall5-screen (black placeholder)')

# ---------------------------------------------------------------- 6. canvas 7 x 4 m


def set_rect(o, r, z):
    inv = o.matrix_world.inverted()
    vs = o.data.vertices
    cx = sum((o.matrix_world @ v.co).x for v in vs) / len(vs)
    cy = sum((o.matrix_world @ v.co).y for v in vs) / len(vs)
    for v in vs:
        w = o.matrix_world @ v.co
        w = mathutils.Vector((r[0] if w.x < cx else r[2], r[1] if w.y < cy else r[3], z))
        v.co = inv @ w


set_rect(D.objects['main-canvas'], CANVAS, 0.004)
for n in ('interaction-zone', 'awareness-zone', 'green-zone', 'green-zone.001'):
    o = D.objects[n]
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        w.z = 0.004
        v.co = o.matrix_world.inverted() @ w
if 'projection-canvas' in D.objects:
    set_rect(D.objects['projection-canvas'], CANVAS, 0.03)
out_k = [o.name for o in D.objects if o.name.endswith('-body') and o.name.startswith('keystone')
         and not (CANVAS[0] <= o.matrix_world.translation.x <= CANVAS[2] and CANVAS[1] <= o.matrix_world.translation.y <= CANVAS[3])]
log.append('canvas marker and projection plane: 7 m wide x 4 m deep, x %.2f..%.2f, y %.2f..%.2f; keystones outside it: %s' % (CANVAS[0], CANVAS[2], CANVAS[1], CANVAS[3], out_k or 'none'))

# ---------------------------------------------------------------- 7. textures and local node groups
for i in D.images:
    if i.filepath and 'irinamoldovan' in i.filepath:
        i.filepath = '//textures/' + i.filepath.replace('\\', '/').split('/')[-1]
        i.reload()
for g in [g for g in D.node_groups if g.library]:
    g.make_local()
for lib in list(D.libraries):
    if lib.users == 0:
        D.libraries.remove(lib)
D.orphans_purge(do_recursive=True)
log.append('textures relinked to //textures/; node groups local; libraries left: %s' % [l.filepath for l in D.libraries])

after = (total_faces(), sum(1 for o in D.objects if o.type == 'LIGHT'))
log.append('faces %d -> %d, lights %d -> %d' % (before[0], after[0], before[1], after[1]))
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(OUT), compress=True, relative_remap=True)
for line in log:
    print('TRIM', line)
print('TRIM saved', bpy.path.abspath(OUT))
