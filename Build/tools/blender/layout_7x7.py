"""Layout of 15 Dec 2026 (Halim): projection 7 x 7 m in all, keystones by the placement rules, flower beds instead of
plant walls, near-black ground, clear gaps between the Hall 5 canvases.

Run headless (from the thesis folder), after corridor_look.py:
  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/layout_7x7.py -- [--frames dir] [--save]
--frames: show canvas_<state>.png / zone_<state>.png (captured from the web study) instead of the clips (test renders).
Re-running is safe: everything added lives in the 'layout-7x7' collection, which is emptied first.

Model axes: x = depth (the back of the canvas -9.36, visitors come from +x), y = across (-5.83 .. 1.17).
"""
import bpy, bmesh, math, random, sys
from mathutils import Matrix, Vector as V

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
	return type(default)(argv[argv.index(name) + 1]) if name in argv else default
SAVE, FRAMES, STATE = '--save' in argv, arg('--frames', ''), arg('--state', 'idle')
D, s = bpy.data, bpy.context.scene

X0, Y0, W = -9.36, -5.83, 7.0            # back edge, left edge, width
CANVAS_D, SEAM, ZONE_D = 4.0, 0.02, 2.98  # canvas + seam + zone = 7.00 m
FULL, TOP = 0.45, 0.82                    # stone shape: see below (TOP: one scale above this height, the lid stays flat)
STONE_D = 0.40                            # keystone diameter (documented)
# the client document's placement drawing (keystone_placement.png): m from the left / back edge of the 7 x 4 m canvas
STONES = {1: (1.50, 0.90), 2: (5.30, 1.45), 3: (1.60, 2.95), 4: (5.55, 3.45)}
GROUND = {'Hall4_Floor_PolishedConcrete': .012, 'Hall5_Floor_AsphaltConcrete': .012, 'Corridor_Carpet_Anthracite': .010}
HALL5_GAP = 0.20

col = D.collections.get('layout-7x7')
if col:
	for o in list(col.objects): D.objects.remove(o, do_unlink=True)
else:
	col = D.collections.new('layout-7x7'); s.collection.children.link(col)

def mat(name, rgb, rough=.8, spec=.3, metal=0.):
	m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True
	b = m.node_tree.nodes['Principled BSDF']
	b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
	b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Metallic'].default_value = metal
	return m

def world_box(objs):
	c = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]      # vertices: bound boxes of turned stones are too big
	return [min(v[i] for v in c) for i in range(3)], [max(v[i] for v in c) for i in range(3)]

# --- placement rules, checked before anything moves
for a, (ax, ay) in STONES.items():
	r = STONE_D / 2
	assert min(ax, W - ax, ay, CANVAS_D - ay) - r >= .30 - 1e-6, f'K{a} closer than 30 cm to the canvas edge'
	assert abs(ax - W / 2) - r >= .80 - 1e-6, f'K{a} stands in the open corridor'
	for b, (bx, by) in STONES.items():
		if b > a:
			gap = math.hypot(ax - bx, ay - by) - STONE_D
			assert gap >= 1.60 - 1e-6, f'K{a}-K{b} only {gap:.2f} m apart'
			print(f'RULES K{a}-K{b} {gap:.2f} m edge to edge')

# --- projection: the canvas stays, the zone ends 7.00 m from the back edge (UVs stay 0..1)
zone = D.objects['projection-zone']; zx0 = X0 + CANVAS_D + SEAM; zx1 = X0 + CANVAS_D + SEAM + ZONE_D
xs = [v.co.x for v in zone.data.vertices]; lo, hi = min(xs), max(xs)
for v in zone.data.vertices: v.co.x = zx0 if v.co.x < (lo + hi) / 2 else zx1
zone.data.update(); bpy.context.view_layer.update()
lo, hi = world_box([D.objects['projection-canvas'], zone])
print(f'PROJECTION {hi[1] - lo[1]:.2f} x {hi[0] - lo[0]:.2f} m, x {lo[0]:.2f} .. {hi[0]:.2f}')

# --- keystones: 40 cm wide (the height stays), touch surface toward the visitors (+x), at the drawing's positions
for k, (px, py) in STONES.items():
	root = D.objects[f'keystone-0{k}']
	parts = [D.objects[f'keystone-0{k}-{n}'] for n in ('body', 'base', 'sensor-lid')]
	for o in parts:
		if o.data.users > 1: o.data = o.data.copy()
	lid = parts[2]; n = V((0, 0, 0)); R = lid.matrix_world.to_3x3().inverted().transposed()
	for p in lid.data.polygons:                              # only the faces looking up: the lid's underside cancels them
		w = (R @ p.normal).normalized()
		if w.z > .5: n += w * p.area
	root.rotation_euler.z -= math.atan2(n.y, n.x); bpy.context.view_layer.update()
	lo, hi = world_box(parts[:1]); c = V(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
	# the egg was 1.2 m wide: scaled evenly it becomes a thin blade with a tiny top. Narrow it less toward the foot
	# and the top (FULL < 1), so it stays a soft egg, 40 cm at its widest, with room for the >= 20 cm touch surface
	H = hi[2] - lo[2]; N = 24; rad = [0.0] * N; mw = parts[0].matrix_world
	for v in parts[0].data.vertices:
		w = mw @ v.co; i = min(N - 1, int((w.z - lo[2]) / H * N)); rad[i] = max(rad[i], math.hypot(w.x - c.x, w.y - c.y))
	rad = [x or max(rad) for x in rad]; RM = max(rad)
	q = [max(sum(rad[max(0, i - 2):i + 3]) / len(rad[max(0, i - 2):i + 3]) / RM, .3) for i in range(N)]
	def scale_at(z):
		u = min(max((z - lo[2]) / H, 0), TOP) * N - .5; i = min(max(int(u), 0), N - 2); a = min(max(u - i, 0), 1)
		return STONE_D / 2 / RM * (q[i] * (1 - a) + q[i + 1] * a) ** (FULL - 1)
	for o in parts:
		m, mi = o.matrix_world.copy(), o.matrix_world.inverted()
		for v in o.data.vertices:
			w = m @ v.co; f = scale_at(w.z); v.co = mi @ V((c.x + (w.x - c.x) * f, c.y + (w.y - c.y) * f, w.z))
		o.data.update()
	lw = world_box([lid]); print(f'LID K{k} {lw[1][0] - lw[0][0]:.2f} x {lw[1][1] - lw[0][1]:.2f} m')
	target = V((X0 + py, Y0 + px, 0))
	root.location.x += target.x - c.x; root.location.y += target.y - c.y
	pin = D.objects.get(f'stone-pin-K{k}')
	if pin: pin.location.x, pin.location.y = target.x + 1.6, target.y
	bpy.context.view_layer.update(); lo, hi = world_box(parts)
	print(f'STONE K{k} lid normal {n.normalized().x:.2f} {n.normalized().y:.2f} {n.normalized().z:.2f} (before turning) x {lo[0]:.2f}..{hi[0]:.2f} y {lo[1]:.2f}..{hi[1]:.2f} height {hi[2]:.2f}')

# --- ground: near black
for n, g in GROUND.items():
	b = D.materials[n].node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (g, g, g * 1.04, 1)
	if 'Floor' in n:                                        # less polish, or the expo light lifts it to grey again
		for l in list(b.inputs['Roughness'].links): D.materials[n].node_tree.links.remove(l)
		b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .15

# --- the globes light the floor with their own emission; the point light inside each one added nothing (51.7 dB)
for o in [o for o in D.objects if o.type == 'LIGHT' and 'globe' in o.name]: D.objects.remove(o, do_unlink=True)

# --- the plant walls go (hidden, not deleted); their four spots too
for o in D.objects:
	if o.name.startswith('green-wall-') or (o.type == 'LIGHT' and o.name.startswith('plants-')):
		o.hide_render = True; o.hide_viewport = True

# --- flowers: low beds instead of the plant walls
rnd = random.Random(7)
def clump(name, blades, flowers):
	bm = bmesh.new()
	for _ in range(blades):                                 # arching leaf: three quads, narrowing to the tip
		a, l, h = rnd.uniform(0, 6.283), rnd.uniform(.06, .17), rnd.uniform(.10, .24)
		d, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)); base = d * rnd.uniform(0, .05)
		pts = [(0, 0, .007), (.35, .75, .012), (.75, 1, .009), (1, .85, .001)]
		rows = [[bm.verts.new(base + d * l * t + V((0, 0, h * z)) + side * w * q) for q in (-1, 1)] for t, z, w in pts]
		for i in range(3): bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
	for _ in range(flowers):                                # stem + five petals
		a, r, h = rnd.uniform(0, 6.283), rnd.uniform(0, .10), rnd.uniform(.22, .33)
		top = V((math.cos(a) * r, math.sin(a) * r, h)); b = top * .3; b.z = 0
		q = [bm.verts.new(b + V((-.002, 0, 0))), bm.verts.new(b + V((.002, 0, 0))), bm.verts.new(top + V((.002, 0, 0))), bm.verts.new(top + V((-.002, 0, 0)))]
		bm.faces.new(q); size = rnd.uniform(.014, .024); tilt = Matrix.Rotation(rnd.uniform(-.5, .5), 4, 'X') @ Matrix.Rotation(rnd.uniform(-.5, .5), 4, 'Y')
		for i in range(5):
			e = i * 6.283 / 5; p = lambda rr, ee, z: bm.verts.new(top + tilt @ V((math.cos(ee) * rr, math.sin(ee) * rr, z)))
			bm.faces.new((p(0, 0, 0), p(size * .8, e - .45, .004), p(size, e, .006), p(size * .8, e + .45, .004))).material_index = 1
	for f in bm.faces:                                      # the web bake reads the normal side: everything looks up
		f.normal_update()
		if f.normal.z < 0: f.normal_flip()
	me = D.meshes.new(name); bm.to_mesh(me); bm.free()
	me.materials.append(mat('Flower_Leaf', (.035, .085, .03), .6)); me.materials.append(mat('Flower_Petal_White', (.8, .8, .76), .7))
	return me
clumps = [clump(f'flower-clump-{i}', 26, f) for i, f in enumerate((9, 6, 0, 12))]
soil, edge = mat('Flower_Soil', (.012, .010, .008), 1., .1), mat('Flower_Bed_Edge', (.01, .01, .011), .7)
def box(name, x0, x1, y0, y1, z0, z1, m):
	bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
	me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
	o = D.objects.new(name, me); col.objects.link(o); return o
# across the corridor, on the line of the old plant walls at the back edge of the canvas (Halim, 15 Dec); each side has
# a 1.6 m opening (the same width as the open corridor), so people and wheelchairs can walk through
BW, OPEN = .60, 1.60
BX = -9.61 - BW / 2                                        # the walls' centre line
for side, ya, yb in (('south', -13.98, Y0 - .25), ('north', Y0 + W + .25, 9.02)):
	mid = (ya + yb) / 2
	for part, y0, y1 in (('a', ya, mid - OPEN / 2), ('b', mid + OPEN / 2, yb)):
		n = f'{side}-{part}'; L = y1 - y0
		box(f'flower-bed-{n}', BX, BX + BW, y0, y1, 0, .08, edge)
		box(f'flower-soil-{n}', BX + .02, BX + BW - .02, y0 + .02, y1 - .02, .075, .085, soil)
		nl, nw = round(L * 6.6), 4
		for i in range(nl):
			for j in range(nw):
				o = D.objects.new(f'flower-{n}-{i:02d}-{j}', rnd.choice(clumps)); col.objects.link(o)
				o.location = (BX + .07 + (j + rnd.uniform(.2, .8)) * (BW - .14) / nw, y0 + .1 + (i + rnd.uniform(.2, .8)) * (L - .2) / nl, .08)
				o.rotation_euler.z = rnd.uniform(0, 6.283); o.scale = [rnd.uniform(.75, 1.15)] * 3
		l = D.objects.new(f'flower-light-{n}', D.lights.new(f'flower-light-{n}', 'AREA')); col.objects.link(l)
		l.location = (BX + BW / 2, (y0 + y1) / 2, 4.75); d = l.data; d.shape = 'RECTANGLE'; d.size, d.size_y = .3, L - .2
		d.spread = math.radians(25); d.energy = arg('--bed-light', 1.8) * L; d.color = (1, .9, .78)   # one long soft light per bed
		print(f'BED {n} {L:.2f} m, y {y0:.2f} .. {y1:.2f}')

# --- Hall 5: 20 cm between the canvases (still 7 m in all) and a slim light frame around each, so they read as three
cv = D.objects['hall5-canvases']; HX, HY, HZ0, HZ1 = 73.27, -6.04, 1.0, 5.0
pw = (W - 2 * HALL5_GAP) / 3; uvl = cv.data.uv_layers[0]
alu = mat('Hall5_Frame_Edge', (.16, .16, .165), .45, .5, .6)
for i, p in enumerate(sorted(cv.data.polygons, key=lambda p: p.center.y)):
	ya = HY + i * (pw + HALL5_GAP); ys = [cv.data.vertices[v].co.y for v in p.vertices]; mid = (min(ys) + max(ys)) / 2
	for li in p.loop_indices:
		v = cv.data.vertices[cv.data.loops[li].vertex_index]; v.co.y = ya if v.co.y < mid else ya + pw
		uvl.data[li].uv.x = (v.co.y - HY) / W
	fr = D.objects[f'hall5-canvas-frame-{i + 1}']; ys = [v.co.y for v in fr.data.vertices]; mid = (min(ys) + max(ys)) / 2
	for v in fr.data.vertices: v.co.y = ya if v.co.y < mid else ya + pw
	fr.data.update(); t = .03
	for n, a in (('l', (ya - t, ya, HZ0, HZ1 + t)), ('r', (ya + pw, ya + pw + t, HZ0, HZ1 + t)), ('t', (ya, ya + pw, HZ1, HZ1 + t))):
		box(f'hall5-frame-edge-{i + 1}{n}', HX - .03, HX + .06, *a, alu)
cv.data.update()

if FRAMES:
	for m, f in (('projection-v10-canvas', 'canvas'), ('projection-v10-hall5', 'canvas'), ('projection-v10-zone', 'zone')):
		im = D.images.load(f'{FRAMES}/{f}_{STATE}.png', check_existing=True)
		for n in D.materials[m].node_tree.nodes:
			if n.type == 'TEX_IMAGE': n.image = im
print('LAYOUT done', len(col.objects), 'objects', flush=True)
if SAVE:
	assert not FRAMES, 'test frames are not saved into the model'
	bpy.ops.wm.save_mainfile(); print('LAYOUT saved', D.filepath)
