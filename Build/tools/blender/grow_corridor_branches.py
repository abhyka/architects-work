"""Corridor LED branches in the look of the installation's mycelium (14 Dec 2026).

The model's two corridor branches (`led-branch-hall4`, `led-branch-hall5`) were placeholder tree branches.
This replaces them with simple branches in the network's line style: one smooth stem of a few fine threads from
the main entrance toward each hall (thinning toward the hall), with side branches that lean toward the hall,
alternate up and down, split once or twice and taper to single threads at the tips. Same object names, same material (`LED_Strip_White_Pulse`, the TD signal)
and the same `led_uv` (u = metres from the entrance end, v = 0.5), so the walkthrough pulse, the TD export
and the web bake keep working.

  Blender --background Blender/venue_walkthrough.blend \
      --python Build/tools/blender/grow_corridor_branches.py -- [--seed N] [--save]

Without --save it only builds (for a test render from the same run); --save writes the .blend in place
(Blender keeps the previous version as .blend1).
"""
import bpy, bmesh, sys, math, random

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SEED = int(argv[argv.index('--seed') + 1]) if '--seed' in argv else 7
SAVE = '--save' in argv

WALL_Y = -0.125               # corridor wall the old branches were on (faces -y)
Z_LO, Z_HI = 0.95, 3.65        # usable wall height
BRANCHES = {                   # name: (entrance end x, far end x)
	'led-branch-hall4': (42.7, 25.9),
	'led-branch-hall5': (45.7, 62.5),
}
R_MAIN, R_SIDE, R_HAIR = 0.0018, 0.0014, 0.0011     # tube radii (m)
MAT = 'LED_Strip_White_Pulse'


class Noise:
	"""Smooth 1-D value noise (sum of a few random sines)."""
	def __init__(self, rng, n=3, f0=0.6):
		self.w = [(rng.uniform(0.5, 1.0) / (k + 1), f0 * (1.7 ** k) * rng.uniform(0.8, 1.25), rng.uniform(0, 6.283)) for k in range(n)]
		self.s = sum(a for a, _, _ in self.w)

	def __call__(self, t):
		return sum(a * math.sin(f * t + p) for a, f, p in self.w) / self.s


def clampz(z, m=0.0):
	return min(Z_HI + m, max(Z_LO - m, z))


def curve(p, ang, length, rng, bend=0.0, wiggle=0.15, step=0.025):
	"""A smooth 2-D path (x along the corridor, z up) from p, starting at angle ang."""
	n = max(4, int(length / step))
	nz = Noise(rng, 3, 1.0)
	sw, sp = rng.uniform(0.2, 0.4) * rng.choice((-1, 1)), rng.uniform(0, 6.283)
	x, z = p
	pts = [(x, z)]
	for i in range(1, n + 1):
		t = i / n
		a = ang + bend * t * t + sw * math.sin(1.6 * math.pi * t + sp) * (0.4 + t) + wiggle * nz(t * 3)
		x += math.cos(a) * length / n
		z += math.sin(a) * length / n
		pts.append((x, clampz(z, 0.1)))
	return pts


def threads(path, n, width, radius, rng):
	"""n fine threads running side by side along a path (the network's look: a branch is a few hyphae)."""
	out = []
	for _ in range(n):
		off = rng.uniform(-1, 1) * width
		nz = Noise(rng, 2, rng.uniform(1.5, 3.0))
		dep = rng.uniform(0.01, 0.04)
		pts = []
		for i, (x, z) in enumerate(path):
			t = i / (len(path) - 1)
			o = (off + 0.03 * nz(i * 0.04)) * (1 - 0.8 * t)      # threads drift apart and back, closing in toward the tip
			pts.append(((x, z + o), dep))
		out.append((pts, radius * rng.uniform(0.8, 1.2)))
	return out


def branch(p, ang, length, rng, depth, fibres, n):
	"""A side branch that may split once or twice; tapers in thread count toward the tips."""
	path = curve(p, ang, length, rng, bend=rng.uniform(-0.8, 0.8))
	fibres += threads(path, n, 0.004 * n, R_SIDE if depth == 0 else R_HAIR, rng)
	if depth >= 2 or length < 0.35:
		return
	for _ in range(rng.choice((1, 2))):
		k = int(len(path) * rng.uniform(0.4, 0.75))
		a = ang + rng.choice((-1, 1)) * rng.uniform(0.4, 1.0)
		branch(path[k], a, length * rng.uniform(0.45, 0.7), rng, depth + 1, fibres, max(1, n - 1))


def grow(x_start, x_end, rng):
	"""All threads of one branch, as [(points [((x, z), depth)], radius)]."""
	sgn = 1 if x_end > x_start else -1
	length = abs(x_end - x_start)
	fwd = 0.0 if sgn > 0 else math.pi
	# the stem: one long, gently waving line from the entrance toward the hall
	hn = Noise(rng, 2, 0.25)
	stem, n = [], int(length / 0.03)
	for i in range(n + 1):
		s = i / n * length
		stem.append((x_start + sgn * s, 2.35 + 0.5 * hn(s) + 0.28 * math.sin(s * 1.1 + 0.8)))
	fibres = []
	# thicker near the entrance, thinner toward the hall: threads stop one by one
	for k in range(5):
		end = len(stem) if k < 2 else int(len(stem) * rng.uniform(0.45, 0.9))
		fibres += threads(stem[:end], 1, 0.012, R_MAIN, rng)
	# side branches, alternating up and down, leaning forward toward the hall
	s, up = rng.uniform(0.6, 1.0), rng.random() < 0.5
	while s < length - 0.5:
		i = int(s / length * n)
		x, z = stem[i]
		f = s / length
		up = not up
		lean = math.radians(rng.uniform(25, 50))
		a = fwd + (lean if up else -lean) * (1 if sgn > 0 else -1)
		L = rng.uniform(1.0, 2.0) * (1.0 - 0.4 * f)
		branch((x, z), a, L, rng, 0, fibres, 3 if f < 0.5 else 2)
		s += rng.uniform(0.7, 1.3)
	return fibres


def build(name, x_start, x_end, rng):
	old = bpy.data.objects.get(name)
	colls = list(old.users_collection) if old else [bpy.context.scene.collection]
	if old:
		bpy.data.objects.remove(old, do_unlink=True)
	cu = bpy.data.curves.new(name + '-curve', 'CURVE')
	cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 1; cu.use_fill_caps = True
	for pts, r in grow(x_start, x_end, rng):
		if len(pts) < 2: continue
		sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
		for i, (pz, depth) in enumerate(pts):
			x, z = pz if isinstance(pz[0], float) else pz
			sp.points[i].co = (x, WALL_Y - depth, z, 1.0)
			t = i / (len(pts) - 1)
			sp.points[i].radius = r * (1.0 - 0.6 * t)
	tmp = bpy.data.objects.new(name + '-tmp', cu)
	bpy.context.scene.collection.objects.link(tmp)
	dg = bpy.context.evaluated_depsgraph_get()
	me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
	bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(cu)
	me.name = name
	me.materials.append(bpy.data.materials[MAT])
	while me.uv_layers:                       # the curve's own UV map would come first in the FBX; TD reads led_uv
		me.uv_layers.remove(me.uv_layers[0])
	uv = me.uv_layers.new(name='led_uv')
	for poly in me.polygons:
		for li in poly.loop_indices:
			x = me.vertices[me.loops[li].vertex_index].co.x
			uv.data[li].uv = (abs(x - x_start), 0.5)
	ob = bpy.data.objects.new(name, me)
	for c in colls: c.objects.link(ob)
	print('BRANCH', name, 'verts', len(me.vertices), 'faces', len(me.polygons))
	return ob


rng = random.Random(SEED)
for name, (xs, xe) in BRANCHES.items():
	build(name, xs, xe, rng)
if SAVE:
	bpy.ops.wm.save_mainfile()
	print('SAVED', bpy.data.filepath)
