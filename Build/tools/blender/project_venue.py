"""project_venue.py - put the v10 projection on the canvas, the interaction zone and the Hall 5 screen.

Run after trim_venue.py and light_venue.py (works on the trimmed file and saves it in place):
    /Applications/Blender.app/Contents/MacOS/Blender --background Blender/venue_trimmed.blend \
        --python Build/tools/blender/project_venue.py

Clips (Blender/projection/, made from media/renders/v10_one_network_60s with ffmpeg, 60 s at 60 fps):
- v10_canvas_7x4.mp4  canvas.mov cropped to 16:9 (top 80 rows off, the seam edge kept) for the 7 x 4 m canvas
- v10_zone_7x5.mp4    zone.mov 4:3 as is, for the 7 x 5.25 m interaction zone

Orientation (TouchDesigner top view -> model): image left -> right = model y -5.83 -> 1.17 (a visitor in the
zone looking at the canvas has image-left on their left); the canvas image's bottom row is its front edge
(the seam, x -5.36), the zone image's top row is the seam (x -5.34). Until TouchDesigner renders 7 x 4 m,
the 4 x 2.5 m network is shown stretched; swap the clips then.

The projected image is an emission on a black satin floor, so it reads as projector light on the floor.
"""
import bpy

D = bpy.data
sc = bpy.context.scene
FPS, FRAMES = 60, 3600
CANVAS = (-9.36, -5.83, -5.36, 1.17)      # x0, y0, x1, y1 (trim_venue.py)
log = []
PROJ = D.collections.get('projection') or D.collections.new('projection')
if PROJ.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(PROJ)


def plane(name, x0, y0, x1, y1, z, uv):
    """Quad over the rectangle; uv(x, y) -> (u, v) for each corner."""
    me = D.meshes.get(name) or D.meshes.new(name)
    me.clear_geometry()
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    me.from_pydata([(x, y, z) for x, y in pts], [], [(0, 1, 2, 3)])
    if (me.polygons[0].normal.z < 0):
        me.polygons[0].flip()
    uvl = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
    for li, loop in enumerate(me.loops):
        x, y, _ = me.vertices[loop.vertex_index].co
        uvl.data[li].uv = uv(x, y)
    ob = D.objects.get(name)
    if ob is None:
        ob = D.objects.new(name, me)
    else:
        ob.data = me
    for c in list(ob.users_collection):           # the zone-markers collection does not render
        c.objects.unlink(ob)
    PROJ.objects.link(ob)
    ob.matrix_world.identity()
    return ob


def clip_material(name, path, strength):
    img = D.images.load(path, check_existing=True)      # one image per clip file, shared
    img.name = path.split('/')[-1]
    img.source = 'MOVIE'
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.extension = 'CLIP'
    tex.image_user.frame_duration = FRAMES
    tex.image_user.frame_start = 1
    tex.image_user.use_cyclic = True
    tex.image_user.use_auto_refresh = True
    bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)      # the black floor under the light
    bsdf.inputs['Roughness'].default_value = 0.6
    bsdf.inputs['Emission Strength'].default_value = strength
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    tex.location, bsdf.location, out.location = (-500, 0), (-200, 0), (100, 0)
    return m


# canvas: u along y, v = 0 at the seam (x1) -> 1 at the back (x0)
cv = D.objects.get('projection-canvas')
if cv:
    D.objects.remove(cv)
cv = plane('projection-canvas', *CANVAS, 0.006,
           lambda x, y: ((y - CANVAS[1]) / (CANVAS[3] - CANVAS[1]), (CANVAS[2] - x) / (CANVAS[2] - CANVAS[0])))
cv.data.materials.clear()
cv.data.materials.append(clip_material('projection-v10-canvas', '//projection/v10_canvas_7x4.mp4', 1.0))

# zone: the interaction-zone marker's rectangle; v = 1 at the seam (x0) -> 0 at the far edge (x1)
zm = D.objects['interaction-zone']
ws = [zm.matrix_world @ v.co for v in zm.data.vertices]
Z = (min(w.x for w in ws), min(w.y for w in ws), max(w.x for w in ws), max(w.y for w in ws))
zp = plane('projection-zone', *Z, 0.006,
           lambda x, y: ((y - Z[1]) / (Z[3] - Z[1]), (Z[2] - x) / (Z[2] - Z[0])))
zp.data.materials.clear()
zp.data.materials.append(clip_material('projection-v10-zone', '//projection/v10_zone_7x5.mp4', 1.0))
log.append('canvas %.2f x %.2f m and zone %.2f x %.2f m carry the v10 clips (emission 1.0 on a black floor)' % (
    CANVAS[2] - CANVAS[0], CANVAS[3] - CANVAS[1], Z[2] - Z[0], Z[3] - Z[1]))

# Hall 5 screen (vertical 7 x 2 m): the canvas clip, centre band, as the Hall 5 twin of the installation
hs = D.objects.get('projection-hall5-screen')
if hs:
    me = hs.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    uvl = me.uv_layers[0]
    ws = [hs.matrix_world @ v.co for v in me.vertices]
    y0, y1 = min(w.y for w in ws), max(w.y for w in ws)
    z0, z1 = min(w.z for w in ws), max(w.z for w in ws)
    band = (z1 - z0) / (y1 - y0) * (16 / 9)          # height share of the 16:9 image that fills 7 x 2 m
    for li, loop in enumerate(me.loops):
        w = hs.matrix_world @ me.vertices[loop.vertex_index].co
        uvl.data[li].uv = ((w.y - y0) / (y1 - y0), 0.5 + ((w.z - z0) / (z1 - z0) - 0.5) * band)
    me.materials.clear()
    me.materials.append(clip_material('projection-v10-hall5', '//projection/v10_canvas_7x4.mp4', 1.2))
    log.append('Hall 5 screen: canvas clip, centre band')

# the old placeholder material is no longer used
ph = D.materials.get('projection-placeholder')
if ph and ph.users == 0:
    D.materials.remove(ph)

# projector spill: the light that also falls on the stones (soft, cool, from the truss above the canvas)
cx, cy = (CANVAS[0] + CANVAS[2]) / 2, (CANVAS[1] + CANVAS[3]) / 2
name = 'projector-canvas-spill'
lo = D.objects.get(name)
if lo is None:
    ld = D.lights.new(name, 'SPOT')
    lo = D.objects.new(name, ld)
    D.collections['lights-canvas'].objects.link(lo)
ld = lo.data
ld.energy, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = 40.0, (0.85, 0.9, 1.0), 1.45, 0.25, 0.05
lo.location = (cx, cy, 4.75)
lo.rotation_euler = (0, 0, 0)
log.append('projector spill light above the canvas centre (40 W, cool, 83 deg cone: the projector grey level on the stones)')

# timeline: one loop of the clip at 60 fps
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, FRAMES
sc.frame_set(1800)
bpy.ops.wm.save_mainfile(compress=True, relative_remap=True)
for line in log:
    print('PROJ', line)
