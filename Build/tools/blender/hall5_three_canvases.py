"""Hall 5 as in the client document (14 Dec 2026): three canvases, 7 m wide and 4 m high together, on a 1 m
plinth (7 x 5 m in all), one projector at 5 m above the entrance from the corridor, angled toward them.

Replaces the model's earlier Hall 5 screen wall (four 7 x 2 m screens in a planted grid): those objects are
hidden, not deleted. The canvases show the same projection movie (`projection-v10-hall5`, a 7 x 4 canvas
render), split over the three panels.

  Blender --background Blender/venue_walkthrough.blend \
      --python Build/tools/blender/hall5_three_canvases.py -- [--save]
"""
import bpy, bmesh, sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SAVE = '--save' in argv

X = 73.27                          # canvas face (faces -x, toward the corridor entrance)
Y0, W = -6.04, 7.0                 # left edge (seen from the entrance: right), total width
Z0, H = 1.0, 4.0                   # plinth height, canvas height
GAP = 0.04                         # between the panels
PROJ = (63.9, Y0 + W / 2, 5.0)     # projector above the entrance from the corridor
OLD = ['hall5-screens-displays', 'projection-hall5-screen', 'hall5-grid-frame', 'hall5-plants-broad',
       'hall5-plants-bush', 'hall5-plants-ferns', 'hall5-vines']
COLL = 'hall5-screens'


def mat(name, rgb, rough=0.6, metal=0.0):
	m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
	m.use_nodes = True
	b = m.node_tree.nodes.get('Principled BSDF')
	b.inputs['Base Color'].default_value = (*rgb, 1)
	b.inputs['Roughness'].default_value = rough
	b.inputs['Metallic'].default_value = metal
	return m


def box(name, x0, x1, y0, y1, z0, z1, m):
	me = bpy.data.meshes.new(name)
	bm = bmesh.new()
	bmesh.ops.create_cube(bm, size=1.0)
	for v in bm.verts:
		v.co.x = x0 if v.co.x < 0 else x1
		v.co.y = y0 if v.co.y < 0 else y1
		v.co.z = z0 if v.co.z < 0 else z1
	bm.to_mesh(me); bm.free()
	me.materials.append(m)
	return put(name, me)


def put(name, me):
	old = bpy.data.objects.get(name)
	if old:
		bpy.data.objects.remove(old, do_unlink=True)
	ob = bpy.data.objects.new(name, me)
	bpy.data.collections[COLL].objects.link(ob)
	return ob


for n in OLD:
	o = bpy.data.objects.get(n)
	if o:
		o.hide_render = True; o.hide_set(True); o.hide_viewport = True

black = mat('Hall5_Plinth_Black', (0.012, 0.012, 0.013), 0.85)
alu = mat('Hall5_Frame_Alu', (0.05, 0.05, 0.055), 0.4, 0.8)
proj = bpy.data.materials.get('projection-v10-hall5') or bpy.data.materials['Hall5_Screen_Video']   # the projection
# material exists once project_venue.py has run (walkthrough file); the trimmed source has the screen video one

box('hall5-plinth', X - 0.35, X + 0.6, Y0 - 0.1, Y0 + W + 0.1, 0.0, Z0, black)

pw = (W - 2 * GAP) / 3
me = bpy.data.meshes.new('hall5-canvases')
bm = bmesh.new()
uvl = bm.loops.layers.uv.new('UVMap')
for i in range(3):
	ya = Y0 + i * (pw + GAP); yb = ya + pw
	vs = [bm.verts.new((X, ya, Z0)), bm.verts.new((X, yb, Z0)), bm.verts.new((X, yb, Z0 + H)), bm.verts.new((X, ya, Z0 + H))]
	f = bm.faces.new(vs)
	for lp in f.loops:
		lp[uvl].uv = ((lp.vert.co.y - Y0) / W, (lp.vert.co.z - Z0) / H)
	f.normal_update()
	if f.normal.x > 0:
		f.normal_flip()
bm.to_mesh(me); bm.free()
me.materials.append(proj)
put('hall5-canvases', me)
for i in range(3):                  # aluminium frame behind each fabric panel
	ya = Y0 + i * (pw + GAP)
	box(f'hall5-canvas-frame-{i + 1}', X + 0.005, X + 0.06, ya, ya + pw, Z0, Z0 + H, alu)

# projector + a short mount, above the corridor entrance
px, py, pz = PROJ
box('hall5-projector', px - 0.25, px + 0.25, py - 0.22, py + 0.22, pz - 0.14, pz + 0.1, black)
box('hall5-projector-mount', px - 0.03, px + 0.03, py - 0.03, py + 0.03, pz + 0.1, pz + 0.9, alu)
print('HALL5 three canvases built')

if SAVE:
	bpy.ops.wm.save_mainfile()
	print('SAVED', bpy.data.filepath)
