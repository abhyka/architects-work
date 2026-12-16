"""Bake the venue's lighting for the Three.js viewer (14 Dec 2026, Halim: "bake the light in
high quality, put projection videos and use ThreeJS navigation").

Stages (each opens the previous stage's file):
  prep   venue_walkthrough.blend -> web/venue_bake_prep.blend
         realize geometry-nodes instances (leaves, trusses), apply transforms, classify objects:
           lm    big, simple surfaces -> lightmap texture (second UV 'lightmap', packed in atlases)
           vc    dense meshes (leaves, trusses, keystones) -> light baked into vertex colours
           emit  things that glow (globes, LEDs, lamps, exit sign, opal stones) -> not baked
           video projection surfaces -> not baked, video texture in the viewer
  bake   web/venue_bake_prep.blend -> web/venue_bake.blend + web/assets/lm_*.exr
         Cycles 'Diffuse' bake with the surface colour (direct + indirect + colour, 15 Dec 2026): the
         viewer shows the baked result as it is, so Blender's node-built colours (wall noise, bump,
         leaves, stand colours) arrive exactly; reflections are added in the viewer.  --samples N (default 64)
  export web/venue_bake.blend -> web/assets/venue.glb (Draco), objects carry extras:
         bake = lm|vc|emit|video, lm = atlas name; vertex colours = irradiance / VC_SCALE

Run from the thesis folder:
  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/bake_venue_web.py -- prep
  (venue_walkthrough.blend: it has all three projection surfaces; venue_trimmed.blend no longer has
   the zone one since 13 Dec 17:41)
  Blender -b Blender/web/venue_bake_prep.blend -P Build/tools/blender/bake_venue_web.py -- bake --samples 512
  Blender -b Blender/web/venue_bake.blend -P Build/tools/blender/bake_venue_web.py -- denoise
  Blender -b Blender/web/venue_bake.blend -P Build/tools/blender/bake_venue_web.py -- export
"""
import bpy, sys, os, json, math, time

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['prep']
STAGE = argv[0]
def arg(name, default):
	return type(default)(argv[argv.index(name) + 1]) if name in argv else default

HERE = os.path.dirname(os.path.abspath(__file__))
THESIS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WEB = os.path.join(THESIS, 'Blender', 'web')
ASSETS = os.path.join(THESIS, 'Build', 'viewer', 'venue', 'assets')
os.makedirs(WEB, exist_ok=True); os.makedirs(ASSETS, exist_ok=True)

EMIT_MATS = {'Globe_Opal_White', 'Hall_ExitSign_Green', 'HallLight_RoundLED_Cool', 'HallLight_Tube_Warm',
	'LED_Strip_White_Pulse'}                 # Stone_Prism_Opal (hanging stones) is lit glass: baked
VIDEO_MATS = {'projection-v10-hall5'}   # Hall 5: the three canvases (hall5-canvases, 15 Dec) carry the projection video
DENSITY_SCALE = {'keystone-': 10.0}   # name prefix -> lightmap density factor (keystone relief comes from its normal map)
VC_DENSITY = 30.0          # faces per m2 above which an object gets vertex colours instead of a lightmap
VC_FACES = 20000           # or more faces than this
TEXELS_PER_M = arg('--density', 40.0)   # lightmap resolution (40 px/m = 2.5 cm)
ATLAS = arg('--atlas', 4096)
ATLAS_FILL = 0.55          # share of an atlas that islands really cover after packing
PROJ_GLOW = 0.01           # bake only: average linear brightness of the v10 videos
VC_SCALE = 8.0             # vertex colours store the baked diffuse light / VC_SCALE (glTF colours are 0..1)

s = bpy.context.scene
vl = bpy.context.view_layer
if bpy.context.mode != 'OBJECT':
	bpy.ops.object.mode_set(mode='OBJECT')


def mats_of(o):
	return [sl.material.name for sl in o.material_slots if sl.material]


def kind_of(o):
	m = set(mats_of(o))
	if o.name.startswith('projection') or m & VIDEO_MATS:
		return 'video'
	if m and m <= EMIT_MATS:
		return 'emit'
	return o.get('bake_kind', '')


def select(objs, active=None):
	for o in vl.objects:
		o.select_set(False)
	for o in objs:
		o.select_set(True)
	vl.objects.active = active or (objs[0] if objs else None)


def renderable_meshes():
	out = []
	for o in s.objects:
		if o.type not in ('MESH', 'CURVE', 'FONT', 'SURFACE') or o.hide_render:
			continue
		if not any(not c.hide_render for c in o.users_collection) and o.users_collection:
			continue
		out.append(o)
	return out


def mesh_area(o):
	return sum(p.area for p in o.data.polygons)


# ======================================================================== fill light
# 14 Dec (Halim: "light up the area behind the stands a little"): soft area lights under the roof over the
# strips between the stands and the hall walls; bake only (the source .blend is not changed). The installation
# (canvas + zone, x -10 .. 0) gets none, so the projections keep their contrast.
# (x0, x1, z0, z1) in TD / glTF coordinates (Blender: x, y = -z), all at FILL_Y.
FILL = [
	(-23.5, -20.5, -11.5, 16.5),     # Hall 4, behind the stand at the back
	(-20.0, 24.5, -11.8, -9.3),      # Hall 4, behind the north stands (side wall)
	(-20.0, 24.5, 13.9, 16.8),       # Hall 4, behind the south stands
	(82.6, 85.8, -22.8, 19.8),       # Hall 5, behind the stand
	(63.5, 82.4, -22.8, -19.8),      # Hall 5, north end
	(63.5, 82.4, 16.8, 19.8),        # Hall 5, south end
]
FILL_Y = 7.5
# Expo wash (15 Dec, Halim: "the expo area looks pitch black"): a soft overhead light over the open hall floor,
# with a 2 m margin around the installation (canvas + zone) and the space in front of the Hall 5 canvases
# kept out, so the projections keep their contrast.
WASH = [
	(-20.0, -11.4, -9.3, 13.9),      # Hall 4, west of the installation
	(1.9, 24.5, -9.3, 13.9),         # Hall 4, east (toward the corridor)
	(-11.4, 1.9, -9.3, -3.2),        # Hall 4, north of the installation
	(-11.4, 1.9, 7.8, 13.9),         # Hall 4, south of it
	(63.5, 82.6, -19.8, -3.0),       # Hall 5, north of the canvases
	(63.5, 82.6, 9.0, 16.8),         # Hall 5, south
	(74.5, 82.6, -3.0, 9.0),         # Hall 5, behind the canvases
	(37.6, 50.6, 6.2, 31.6),         # entrance hall (16 Dec 2026, Halim: "it is pitch black")
]
WASH_W_PER_M2 = arg('--wash', 6.0)      # 0 = no wash
WASH_DIM = {0: 0.3, 2: 0.3, 3: 0.3, 7: 1.8}   # around the Hall 4 installation: dimmer, so the projection leads (15 Dec 2026)
FILL_W_PER_M2 = arg('--fill', 5.0)     # 0 = no fill light


def add_fill():
	for i, (x0, x1, z0, z1) in enumerate(FILL if FILL_W_PER_M2 > 0 else []):
		ld = bpy.data.lights.new('web-fill-%d' % i, 'AREA')
		ld.shape = 'RECTANGLE'; ld.size = x1 - x0; ld.size_y = z1 - z0
		ld.energy = FILL_W_PER_M2 * ld.size * ld.size_y
		ld.color = (1.0, 0.94, 0.86)                      # a little warm, like the hall tubes
		o = bpy.data.objects.new(ld.name, ld)
		o.location = ((x0 + x1) / 2, -(z0 + z1) / 2, FILL_Y)   # area lights point down (-Z) by default
		s.collection.objects.link(o)
	print('FILL', len(FILL), 'area lights,', FILL_W_PER_M2, 'W/m2', flush=True)
	for i, (x0, x1, z0, z1) in enumerate(WASH if WASH_W_PER_M2 > 0 else []):
		ld = bpy.data.lights.new('web-wash-%d' % i, 'AREA')
		ld.shape = 'RECTANGLE'; ld.size = x1 - x0; ld.size_y = z1 - z0
		ld.energy = WASH_W_PER_M2 * ld.size * ld.size_y * WASH_DIM.get(i, 1.0)
		ld.color = (1.0, 0.88, 0.74)
		o = bpy.data.objects.new(ld.name, ld)
		o.location = ((x0 + x1) / 2, -(z0 + z1) / 2, FILL_Y)
		s.collection.objects.link(o)
	print('WASH', len(WASH), 'area lights,', WASH_W_PER_M2, 'W/m2', flush=True)


SOFT_BLEND = arg('--soft-blend', 0.75)   # web bake only: spot edges at least this soft (stand spots were .35)
SOFT_SIZE = arg('--soft-size', 0.30)     # and light sources at least this big (m), for soft shadows (were 5 cm)


# the building's rooms (trim_venue.py KEEP): x0, y0, x1, y1
ROOMS = [(-24.0, -17.0, 24.85, 12.0), (24.85, -5.39, 63.22, 0.17), (36.86, -32.34, 51.28, -5.39), (63.22, -20.0, 86.0, 23.0)]
FACE_INWARD = ['hall-walls']     # room shells whose faces must look into the building (the bake reads the normal side)


def face_inward():
	"""hall-walls was modelled with most faces pointing out of the building, so the bake measured the dark
	outside (0.007) while Cycles renders the inside grey. Flip every face that looks out: a ray along its normal
	hits nothing, one against it hits the building."""
	import bmesh
	dg = bpy.context.evaluated_depsgraph_get()
	for name in FACE_INWARD:
		o = bpy.data.objects.get(name)
		if not o: continue
		mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed()
		bm = bmesh.new(); bm.from_mesh(o.data); flip = []
		for f in bm.faces:
			c = mw @ f.calc_center_median(); n = (nm @ f.normal).normalized()
			# by the rooms first: a ray from the entrance hall's outer wall hits Hall 5, so it looked 'inside' (16 Dec)
			fwd, back = (any(x0 < q.x < x1 and y0 < q.y < y1 for x0, y0, x1, y1 in ROOMS) for q in (c + n * 0.3, c - n * 0.3))
			if fwd == back:
				fwd = s.ray_cast(dg, c + n * 0.01, n, distance=300)[0]
				back = s.ray_cast(dg, c - n * 0.01, -n, distance=300)[0]
			if not fwd and back: flip.append(f); print('INWARD face', f.index, [round(v, 1) for v in c], flush=True)
		if flip:
			bmesh.ops.reverse_faces(bm, faces=flip)
			bm.to_mesh(o.data); o.data.update()
		bm.free()
		print('INWARD', name, 'flipped', len(flip), 'faces', flush=True)


def flip_inside_out(objs):
	"""Closed shapes whose normals point inward (mirrored or badly modelled, e.g. the white stand walls): the bake
	measures the normal side, so they came out black. A closed part with a negative volume is inside out: flip it."""
	import bmesh
	for o in objs:
		if kind_of(o) == 'emit' or o.name.startswith('led-branch'): continue   # they glow, nothing is baked on them: leave as modelled
		bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
		seen = set(); flip = []; parts = 0
		for f0 in bm.faces:
			if f0.index in seen: continue
			part = []; stack = [f0]; seen.add(f0.index); closed = True
			while stack:
				f = stack.pop(); part.append(f)
				for e in f.edges:
					if len(e.link_faces) != 2: closed = False
					for g in e.link_faces:
						if g.index not in seen: seen.add(g.index); stack.append(g)
			if not closed: continue
			c = part[0].verts[0].co.copy(); vol = 0.0
			for f in part:
				v = f.verts
				for i in range(1, len(v) - 1): vol += (v[0].co - c).dot((v[i].co - c).cross(v[i + 1].co - c)) / 6
			if vol < -1e-7: flip += part; parts += 1
		if flip:
			bmesh.ops.reverse_faces(bm, faces=flip); bm.to_mesh(o.data); o.data.update()
			print('FLIPPED', o.name, parts, 'parts', len(flip), 'faces', mats_of(o), flush=True)
		bm.free()


def soften_lights():
	"""The hall's spots have hard edges and tiny sources (fine in a still, harsh in a walk-around). Soften them
	for the viewer's bake only; the Blender files keep their own lights."""
	n = 0
	for o in s.objects:
		if o.type != 'LIGHT' or o.hide_render or o.data.type != 'SPOT':
			continue
		L = o.data
		if L.spot_blend < SOFT_BLEND or L.shadow_soft_size < SOFT_SIZE:
			L.spot_blend = max(L.spot_blend, SOFT_BLEND); L.shadow_soft_size = max(L.shadow_soft_size, SOFT_SIZE); n += 1
	print('SOFT', n, 'spots softened to blend', SOFT_BLEND, 'size', SOFT_SIZE, flush=True)


# ======================================================================== prep
def prep():
	t0 = time.time()
	for n in ('walk-haze',):                         # the quality pass's haze box would fog the bake
		if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
	add_fill()
	soften_lights()
	face_inward()
	objs = renderable_meshes()
	for o in objs:
		o.hide_set(False); o.hide_viewport = False; o.hide_select = False
	# lights and the keystone spots may hang on these objects: keep world positions
	# geometry-nodes instances (leaves on the plant walls, truss parts) survive Convert:
	# realize them with one extra modifier at the end of each stack
	g = bpy.data.node_groups.get('bake_realize') or bpy.data.node_groups.new('bake_realize', 'GeometryNodeTree')
	if not g.nodes:
		g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
		g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
		gi = g.nodes.new('NodeGroupInput'); go = g.nodes.new('NodeGroupOutput')
		r = g.nodes.new('GeometryNodeRealizeInstances')
		g.links.new(gi.outputs[0], r.inputs[0]); g.links.new(r.outputs[0], go.inputs[0])
	for o in objs:
		if o.type == 'MESH' and any(m.type == 'NODES' for m in o.modifiers) and 'bake_realize' not in o.modifiers:
			o.modifiers.new('bake_realize', 'NODES').node_group = g
	select(objs)
	bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
	bpy.ops.object.make_single_user(object=True, obdata=True, material=False)
	bpy.ops.object.convert(target='MESH')        # applies modifiers, realizes instances
	for bed in ('south-a', 'south-b', 'north-a', 'north-b'):       # ~80 flower clumps per bed -> one object (draw calls)
		cl = [o for o in renderable_meshes() if o.name.startswith('flower-%s-' % bed)]
		if cl:
			select(cl); bpy.ops.object.join(); vl.objects.active.name = 'flowers-' + bed
	objs = [o for o in renderable_meshes() if o.type == 'MESH']
	select(objs)
	bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
	flip_inside_out(objs)

	report = []
	for o in objs:
		k = kind_of(o)
		a = mesh_area(o); f = len(o.data.polygons)
		if not k:
			k = 'vc' if (f > VC_FACES or (a > 0 and f / a > VC_DENSITY)) else 'lm'
		if k == 'vc' and any(o.name.startswith(p) for p in DENSITY_SCALE):
			k = 'lm'
		o['bake_kind'] = k
		report.append((o.name, k, f, round(a, 1), mats_of(o)))

	# lightmap UVs: unwrap each object on its own, scale it to TEXELS_PER_M, then shelf-pack the
	# objects' rectangles into ATLAS-sized atlases (multi-object UV packing does not run in background)
	import numpy as np
	lms = [o for o in objs if o['bake_kind'] in ('lm', 'video')]    # projection surfaces: baked light + video on top
	pad = 6.0 / ATLAS
	rects = []
	for o in lms:
		me = o.data
		if not me.uv_layers:
			me.uv_layers.new(name='UVMap')                     # keep the lightmap the second UV everywhere
		if 'lightmap' not in me.uv_layers:
			me.uv_layers.new(name='lightmap')
		me.uv_layers['lightmap'].active = True
		select([o])
		bpy.ops.object.mode_set(mode='EDIT')
		bpy.ops.mesh.select_all(action='SELECT')
		bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01, area_weight=0.0,
			correct_aspect=True, scale_to_bounds=False)
		bpy.ops.object.mode_set(mode='OBJECT')
		uv = me.uv_layers['lightmap']
		co = np.zeros(len(uv.data) * 2); uv.data.foreach_get('uv', co); co = co.reshape(-1, 2)
		uv_area = 0.0
		for p in me.polygons:
			q = co[p.loop_start:p.loop_start + p.loop_total]
			uv_area += 0.5 * abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1)))
		lo, hi = co.min(0), co.max(0)
		ds = next((v for p, v in DENSITY_SCALE.items() if o.name.startswith(p)), 1.0)
		k = ds * TEXELS_PER_M * math.sqrt(mesh_area(o) / max(uv_area, 1e-9)) / ATLAS
		w, h = (hi - lo) * k
		fit = min(1.0, (1 - 2 * pad) / max(w, h, 1e-9))           # an object never exceeds one atlas
		k *= fit; w *= fit; h *= fit
		rects.append({'o': o, 'co': co, 'lo': lo, 'k': k, 'w': w, 'h': h, 'fit': fit})
	rects.sort(key=lambda r: -r['h'])
	atlases = []                                                # [{'shelves': [[y, h, x]], 'objs': []}]
	for r in rects:
		placed = False
		for ai, at in enumerate(atlases):
			for sh in at['shelves']:
				if r['h'] <= sh[1] + 1e-9 and sh[2] + r['w'] + pad <= 1:
					r['x'], r['y'], r['atlas'] = sh[2] + pad, sh[0], ai; sh[2] += r['w'] + pad; placed = True; break
			if not placed:
				top = at['shelves'][-1][0] + at['shelves'][-1][1] if at['shelves'] else 0
				if top + r['h'] + 2 * pad <= 1:
					at['shelves'].append([top + pad, r['h'], pad + r['w']]); r['x'], r['y'], r['atlas'] = pad, top + pad, ai; placed = True
			if placed:
				at['objs'].append(r['o']); break
		if not placed:
			atlases.append({'shelves': [[pad, r['h'], pad + r['w']]], 'objs': [r['o']]}); r['x'], r['y'], r['atlas'] = pad, pad, len(atlases) - 1
	for r in rects:
		o = r['o']; name = 'lm_%02d' % r['atlas']
		co = (r['co'] - r['lo']) * r['k'] + np.array([r['x'], r['y']])
		o.data.uv_layers['lightmap'].data.foreach_set('uv', co.ravel())
		o.data.uv_layers[0].active = True
		o['bake_lm'] = name
		o['bake_px_per_m'] = round(TEXELS_PER_M * r['fit'], 1)
	for ai, at in enumerate(atlases):
		at['name'] = 'lm_%02d' % ai
		at['area'] = sum(mesh_area(o) for o in at['objs'])
		used = sum(r['w'] * r['h'] for r in rects if r['atlas'] == ai)
		print('ATLAS', at['name'], len(at['objs']), 'objects', round(at['area']), 'm2, %.0f %% used' % (100 * used))
	for r in rects:
		if r['fit'] < 1:
			print('LOWRES', r['o'].name, '%.0f px/m' % (TEXELS_PER_M * r['fit']))

	for r in sorted(report, key=lambda r: -r[2])[:30]:
		print('OBJ', r)
	from collections import Counter
	print('KINDS', Counter(r[1] for r in report), 'faces', Counter({k: sum(r[2] for r in report if r[1] == k) for k in ('lm', 'vc', 'emit', 'video')}))
	json.dump({'atlases': [{'name': a['name'], 'area': a['area'], 'objects': [o.name for o in a['objs']]} for a in atlases],
		'objects': report}, open(os.path.join(WEB, 'bake_report.json'), 'w'), indent=1)
	bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WEB, 'venue_bake_prep.blend'), relative_remap=True)
	print('PREP done %.0f s' % (time.time() - t0))


# ======================================================================== bake
def bake():
	t0 = time.time()
	import glob                                        # atlases of an earlier bake (the viewer would load them)
	for f in glob.glob(os.path.join(ASSETS, 'lm_[0-9][0-9]*.exr')): os.remove(f)
	samples = arg('--samples', 64)
	s.render.engine = 'CYCLES'
	s.cycles.device = 'GPU'
	s.cycles.samples = samples
	s.cycles.use_denoising = False
	s.render.bake.margin = 8
	s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
	# projection videos as light-emitting textures make Cycles ~4x slower: a flat dim glow instead
	for m in bpy.data.materials:
		if not (m.use_nodes and m.node_tree): continue
		for n in list(m.node_tree.nodes):
			if n.type == 'TEX_IMAGE' and n.image and n.image.source == 'MOVIE':
				for l in list(n.outputs[0].links):
					sock = l.to_socket; m.node_tree.links.remove(l)
					if hasattr(sock, 'default_value') and len(sock.default_value) == 4:
						sock.default_value = (PROJ_GLOW, PROJ_GLOW, PROJ_GLOW, 1)
	s.render.bake.use_selected_to_active = False      # on in Halim's file: would bake everything onto one object
	s.render.bake.use_clear = True
	objs = [o for o in s.objects if o.type == 'MESH' and o.get('bake_kind')]
	for o in objs:
		o.hide_set(False); o.hide_select = False

	# --- lightmaps, one atlas at a time
	names = sorted({o['bake_lm'] for o in objs if o.get('bake_lm')})
	for name in names:
		group = [o for o in objs if o.get('bake_lm') == name]
		img = bpy.data.images.get(name) or bpy.data.images.new(name, ATLAS, ATLAS, alpha=False, float_buffer=True)
		if img.size[0] != ATLAS: img.scale(ATLAS, ATLAS)
		copies, restore = {}, []
		for o in group:
			o.data.uv_layers['lightmap'].active = True
			for sl in o.material_slots:
				m = sl.material
				if m is None: continue
				if m.name not in copies:
					c = m.copy(); c.name = m.name + '__' + name
					if not c.use_nodes: c.use_nodes = True
					n = c.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; n.name = 'bake_target'
					c.node_tree.nodes.active = n
					copies[m.name] = c
				restore.append((sl, m)); sl.material = copies[m.name]
		select(group)
		print('BAKE', name, len(group), 'objects ...', flush=True)
		t = time.time()
		bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'}, target='IMAGE_TEXTURES', use_clear=True, margin=8, use_selected_to_active=False)
		print('BAKE', name, 'done %.0f s' % (time.time() - t), flush=True)
		for sl, m in restore: sl.material = m
		for c in copies.values(): bpy.data.materials.remove(c)
		for o in group: o.data.uv_layers[0].active = True
		st = s.render.image_settings
		st.file_format = 'OPEN_EXR'; st.color_depth = '16'; st.exr_codec = 'ZIP'; st.color_mode = 'RGB'
		img.save_render(os.path.join(ASSETS, name + '.exr'), scene=s)
		img.filepath_raw = os.path.join(ASSETS, name + '.exr')

	# --- vertex colours
	vcs = [o for o in objs if o['bake_kind'] == 'vc']
	for o in vcs:
		me = o.data
		a = me.color_attributes.get('bake') or me.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT')
		me.color_attributes.active_color = a
		me.color_attributes.render_color_index = me.color_attributes.find('bake')
	select(vcs)
	print('BAKE vertex colours', len(vcs), 'objects ...', flush=True)
	t = time.time()
	bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'}, target='VERTEX_COLORS', use_selected_to_active=False)
	print('BAKE vertex colours done %.0f s' % (time.time() - t), flush=True)
	import array
	for o in vcs:
		a = o.data.color_attributes['bake']
		buf = array.array('f', [0.0]) * (len(a.data) * 4)
		a.data.foreach_get('color', buf)
		for i in range(0, len(buf), 4):
			buf[i] /= VC_SCALE; buf[i + 1] /= VC_SCALE; buf[i + 2] /= VC_SCALE; buf[i + 3] = 1.0
		a.data.foreach_set('color', buf)
	bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WEB, 'venue_bake.blend'), relative_remap=True)
	print('BAKE all done %.0f s' % (time.time() - t0))


# ======================================================================== export
def export():
	objs = [o for o in s.objects if o.type == 'MESH' and o.get('bake_kind')]
	for o in s.objects:
		o.select_set(False)
	for o in objs:
		o.hide_set(False); o.hide_select = False; o.select_set(True)
		o['bake'] = o['bake_kind']
		if o.get('bake_lm'): o['lm'] = o['bake_lm']
	# movie textures can't go into glTF: the viewer puts the videos on these surfaces
	for o in objs:
		if o['bake_kind'] == 'video':
			for sl in o.material_slots:
				if sl.material and any(n.type == 'TEX_IMAGE' and n.image and n.image.source == 'MOVIE' for n in sl.material.node_tree.nodes):
					m = bpy.data.materials.get('video_surface') or bpy.data.materials.new('video_surface')
					m.diffuse_color = (0.02, 0.02, 0.02, 1)      # Blender's projection base colour
					sl.material = m
	import shutil                                     # the videos sit next to the glb
	shutil.copy2(os.path.join(THESIS, 'Build', 'config', 'venue_materials.json'), os.path.join(ASSETS, 'materials.json'))  # colour stand-ins for node-built materials
	for f in ('v10_canvas_7x4.mp4', 'v10_zone_7x5.mp4', 'hall5_touches_7x4.mp4'):
		src = os.path.join(THESIS, 'Blender', 'projection', f)
		if os.path.exists(src): shutil.copy2(src, os.path.join(ASSETS, f))
	out = os.path.join(ASSETS, 'venue.glb')
	bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_extras=True,
		export_apply=True, export_texcoords=True, export_normals=True, export_vertex_color='ACTIVE',
		export_all_vertex_colors=False, export_lights=False, export_cameras=False,
		export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
		export_image_format='WEBP', export_image_quality=90, export_yup=True)
	print('EXPORT', out, '%.1f MB' % (os.path.getsize(out) / 1e6))


# ======================================================================== denoise
def denoise():
	"""Open Image Denoise over each baked atlas (compositor in an empty scene); the raw bake is kept
	as lm_XX_raw.exr. UV islands carry an 8 px margin, so the filter doesn't bleed across seams."""
	import glob, shutil
	ds = bpy.data.scenes.get('denoise') or bpy.data.scenes.new('denoise')
	if not ds.camera:
		cam = bpy.data.objects.new('denoise_cam', bpy.data.cameras.new('denoise_cam'))
		ds.collection.objects.link(cam); ds.camera = cam
	ds.render.engine = 'BLENDER_WORKBENCH'
	ds.render.resolution_percentage = 100
	ds.render.use_compositing = True
	st = ds.render.image_settings
	st.file_format = 'OPEN_EXR'; st.color_depth = '16'; st.exr_codec = 'ZIP'; st.color_mode = 'RGB'
	ng = bpy.data.node_groups.new('denoise', 'CompositorNodeTree')
	ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
	img_n = ng.nodes.new('CompositorNodeImage')
	dn = ng.nodes.new('CompositorNodeDenoise')
	for name, val in (('HDR', True), ('Prefilter', 'Accurate'), ('Quality', 'High')):
		if name in dn.inputs:
			try: dn.inputs[name].default_value = val
			except Exception: pass
	out = ng.nodes.new('NodeGroupOutput')
	ng.links.new(img_n.outputs['Image'], dn.inputs['Image'])
	ng.links.new(dn.outputs[0], out.inputs[0])
	ds.compositing_node_group = ng
	bpy.context.window.scene = ds
	for f in sorted(glob.glob(os.path.join(ASSETS, arg('--only', 'lm_[0-9][0-9]') + '.exr'))):
		raw = f.replace('.exr', '_raw.exr')
		shutil.copy2(f, raw)
		im = bpy.data.images.load(raw, check_existing=False)
		img_n.image = im
		ds.render.resolution_x, ds.render.resolution_y = im.size
		ds.render.filepath = f
		t = time.time()
		bpy.ops.render.render(write_still=True, scene=ds.name)
		print('DENOISE', os.path.basename(f), '%dx%d' % tuple(im.size), '%.0f s' % (time.time() - t), flush=True)


# ======================================================================== rebake
def rebake():
	"""Bake objects again into their finished atlases (venue_bake.blend): rebake --object hall-walls (or several names
	with commas) --samples N, then denoise (--only lm_XX) and export. Everything else in the atlases stays.
	--outward: first turn the keystones as keystones_outward.py did in the model."""
	face_inward()
	if '--outward' in sys.argv:
		from mathutils import Matrix
		src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keystones_outward.py')).read()
		lib = {}; exec(src[:src.index('S = [')], lib)                  # its centre() and facing()
		bodies = [bpy.data.objects[f'keystone-0{k}-body'] for k in (1, 2, 3, 4)]
		mids = [lib['centre'](b)[0] for b in bodies]; mid = (mids[0] + mids[1] + mids[2] + mids[3]) / 4
		for b, c in zip(bodies, mids):
			a = math.atan2(c.y - mid.y, c.x - mid.x) - math.radians(lib['facing'](b))
			for part in ('body', 'base', 'sensor-lid'):                # no parents in the bake file: each part by itself
				o = bpy.data.objects[b.name.replace('body', part)]
				o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation(-c) @ o.matrix_world
			bpy.context.view_layer.update(); print('OUTWARD', b.name, 'faces %.0f deg' % lib['facing'](b), flush=True)
	s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'; s.cycles.samples = arg('--samples', 64); s.cycles.use_denoising = False
	s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
	objs = [bpy.data.objects[n] for n in arg('--object', 'hall-walls').split(',')]
	for name in sorted({o['bake_lm'] for o in objs}):
		group = [o for o in objs if o['bake_lm'] == name]; f = os.path.join(ASSETS, name + '.exr')
		img = bpy.data.images.load(f.replace('.exr', '_raw.exr'), check_existing=False); old = []
		for o in group:
			o.hide_set(False); o.hide_select = False; o.data.uv_layers['lightmap'].active = True
			for sl in o.material_slots:
				old.append((sl, sl.material)); c = sl.material.copy()
				n = c.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; c.node_tree.nodes.active = n; sl.material = c
		select(group); t = time.time()
		bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'}, target='IMAGE_TEXTURES', use_clear=False, margin=4, use_selected_to_active=False)
		for sl, m in old: sl.material = m
		for o in group: o.data.uv_layers[0].active = True
		st = s.render.image_settings; st.file_format = 'OPEN_EXR'; st.color_depth = '16'; st.exr_codec = 'ZIP'; st.color_mode = 'RGB'
		img.save_render(f, scene=s); bpy.data.images.remove(img)
		print('REBAKE', name, [o.name for o in group], 'done %.0f s' % (time.time() - t), flush=True)
	bpy.ops.wm.save_mainfile()


if STAGE == 'prep':
	prep()
elif STAGE == 'rebake':
	rebake()
elif STAGE == 'bake':
	bake()
elif STAGE == 'export':
	export()
elif STAGE == 'denoise':
	denoise()
