"""Stand walk look after an A@W photo of Hall 4 (15 Dec 2026): the walk between the stands toward the installation
(x 0..23, curtains at y +0.7 / -5.57, truss at ~5 m) gets a dark carpet, opal globes every 3 m along both curtains
(the model had them every 6 m) and rows of small spots overhead whose pools land at the foot of the curtains.
The LED tunnel between the halls is left as it is.

Run headless (from the thesis folder):
  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/corridor_look.py -- [--save]
Re-running replaces what an earlier run added (everything lives in the 'corridor-look' collection).
"""
import bpy, bmesh, math, sys, mathutils

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
	return type(default)(argv[argv.index(name) + 1]) if name in argv else default

SAVE = '--save' in argv
WALK_SPOT_W = arg('--walk-spot', 2500.0)   # barely visible pools on the near-black carpet (Halim)
GLOBE_W = arg('--globe', 45.0)          # the walkway globes' own point light (as the model's)
PROJ = arg('--proj', 0.005)            # projection surfaces' base colour (was .02)
CARPET = arg('--carpet', 0.022)          # carpet base colour

V = mathutils.Vector
s = bpy.context.scene

# --- one collection for everything this script adds, emptied on every run
col = bpy.data.collections.get('corridor-look')
if col:
	for o in list(col.objects): bpy.data.objects.remove(o, do_unlink=True)
else:
	col = bpy.data.collections.new('corridor-look'); s.collection.children.link(col)

# --- globes: copies of the model's globe (shared mesh) + its glow light
src = bpy.data.objects['floor-globe-corr-00']; src_glow = bpy.data.objects['floor-globe-corr-00-glow']
def globe(name, x, y):
	g = src.copy(); g.name = name; g.location = (x, y, src.location.z); col.objects.link(g)
	l = src_glow.copy(); l.data = src_glow.data.copy(); l.name = name + '-glow'; l.data.energy = GLOBE_W
	l.location = g.location; col.objects.link(l)

walk_x = [3, 6, 12, 18]                                  # 9, 15, 21 are in the model already
for x in walk_x:
	globe(f'corr-look-globe-w{x:02d}-n', x, 0.15); globe(f'corr-look-globe-w{x:02d}-s', x, -5.0)

# --- spot rows: a narrow downlight per 3 m, 0.8 m inside each curtain (a pool on the floor at the curtain foot)
#     + a visible can with a lit lens, the photo's rows of dots converging overhead
lens = bpy.data.materials.get('HallLight_RoundLED_Warm') or bpy.data.materials.new('HallLight_RoundLED_Warm')
lens.use_nodes = True; lb = lens.node_tree.nodes['Principled BSDF']
lb.inputs['Emission Color'].default_value = (1, 0.86, 0.66, 1); lb.inputs['Emission Strength'].default_value = 40
can_mat = bpy.data.materials['Hall_Steel_Black']
cans = bmesh.new()
def can(x, y, z):
	r = bmesh.ops.create_cone(cans, cap_ends=True, segments=12, radius1=0.07, radius2=0.07, depth=0.12,
	                          matrix=mathutils.Matrix.Translation((x, y, z + 0.07)))
	for f in {f for v in r['verts'] for f in v.link_faces}:
		f.material_index = 1 if f.normal.z < -0.9 else 0            # the face looking down is the lens
def spot(name, x, y, z, watts):
	l = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SPOT')); col.objects.link(l)
	l.location = (x, y, z); l.rotation_euler = (0, 0, 0)          # a spot shines down its -Z: straight down
	d = l.data; d.energy = watts; d.spot_size = math.radians(26); d.spot_blend = 1.0      # no visible edge
	d.shadow_soft_size = 0.3; d.color = (1.0, 0.88, 0.72)
	can(x, y, z)
for x in [1.5 + 3 * k for k in range(8)]:
	spot(f'corr-look-spot-w{x:04.1f}-n', x, 0.1, 4.85, WALK_SPOT_W)
	spot(f'corr-look-spot-w{x:04.1f}-s', x, -4.95, 4.85, WALK_SPOT_W)
for x in [3 + 3 * k for k in range(7)]:                             # lit lamps in between (the photo's dense rows), no pool
	can(x, 0.1, 4.85); can(x, -4.95, 4.85)
me = bpy.data.meshes.new('corr-look-spot-cans'); cans.to_mesh(me); cans.free()
me.materials.append(can_mat); me.materials.append(lens)
o = bpy.data.objects.new('corr-look-spot-cans', me); col.objects.link(o)

# --- dark carpet on the walk floor (just above the hall floor, under the zebra stripes' tops at 1 cm)
carpet = bpy.data.materials.get('Corridor_Carpet_Anthracite') or bpy.data.materials.new('Corridor_Carpet_Anthracite')
carpet.use_nodes = True
b = carpet.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (CARPET, CARPET, CARPET * 1.05, 1); b.inputs['Roughness'].default_value = 1.0
b.inputs['Specular IOR Level'].default_value = 0.2
cb = bmesh.new()
for (x0, x1, y0, y1) in ((0.5, 23.3, -5.57, 0.7),):
	bmesh.ops.create_grid(cb, x_segments=1, y_segments=1, size=0.5,
	                      matrix=mathutils.Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, 0.003)) @
	                             mathutils.Matrix.Diagonal((2 * (x1 - x0) / 2, 2 * (y1 - y0) / 2, 1, 1)))
me = bpy.data.meshes.new('corr-look-carpet'); cb.to_mesh(me); cb.free(); me.materials.append(carpet)
me.uv_layers.new(name='UVMap')
o = bpy.data.objects.new('corr-look-carpet', me); col.objects.link(o)

# --- the stand curtains in their own matte black (the shared velvet turns grey under the expo wash; tunnel untouched)
velvet = bpy.data.materials['Curtain_Velvet_Black']
black = bpy.data.materials.get('Curtain_Black_Stands')
if not black:
	black = velvet.copy(); black.name = 'Curtain_Black_Stands'
	cp = next(n for n in black.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
	cp.inputs['Sheen Weight'].default_value *= 0.3; cp.inputs['Specular IOR Level'].default_value *= 0.3
for o in bpy.data.objects:
	if o.type == 'MESH' and o.name.startswith('Plane.'):
		for sl in o.material_slots:
			if sl.material == velvet: sl.material = black

# --- globes: softer, warmer glow (less blown out), on the model's own walk globes too
nt = bpy.data.materials['Globe_Opal_White'].node_tree
nt.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.85, 0.66, 1)
nt.nodes['Map Range'].inputs['To Min'].default_value = 2.8; nt.nodes['Map Range'].inputs['To Max'].default_value = 0.8     # were 7 / 2
for o in bpy.data.objects:
	if o.type == 'LIGHT' and 'globe' in o.name and o.location.x < 24:
		o.data.energy = GLOBE_W; o.data.color = (1, 0.84, 0.64)

# --- projection surfaces: matte and near black. They were semi-gloss and mirrored the ceiling and the expo light,
#     which lifted the network's black background to a grey-brown
for m in bpy.data.materials:
	if m.name.startswith('projection-v10') and m.use_nodes:
		pb = m.node_tree.nodes['Principled BSDF']
		pb.inputs['Base Color'].default_value = (PROJ, PROJ, PROJ, 1)
		pb.inputs['Roughness'].default_value = 0.95; pb.inputs['Specular IOR Level'].default_value = 0.05

# --- installation area in Hall 4: dimmer, so the projected network leads (the original power is kept on the light,
#     so re-running doesn't dim twice). The expo wash around it is dimmed in bake_venue_web.py.
DIM = {'plants-': 0.35, 'stone-pin-': 0.5, 'stones-north-': 0.5, 'stones-south-': 0.5, 'hanging-stones-spot': 0.5}
for o in bpy.data.objects:
	if o.type != 'LIGHT': continue
	for k, f in DIM.items():
		if o.name.startswith(k):
			if 'full_power' not in o: o['full_power'] = o.data.energy
			o.data.energy = o['full_power'] * f

n_g = sum(1 for o in col.objects if o.type == 'MESH' and 'globe' in o.name)
n_s = sum(1 for o in col.objects if o.type == 'LIGHT' and 'spot' in o.name)
print(f'CORRIDOR {n_g} globes, {n_s} spots, carpet {CARPET}, spot {WALK_SPOT_W} W', flush=True)
if SAVE:
	bpy.ops.wm.save_mainfile(); print('CORRIDOR saved', bpy.data.filepath, flush=True)
