"""Set up the TouchDesigner venue walkthrough in Blender (13 Dec 2026).

Opens the venue .blend, adds `cam-walkthrough` (Track To an empty `walk-target`),
keys it from config/venue_walkthrough.tsv (= TD venue/table_walk: one row per move,
name, seconds, camera tx ty tz, look-at lx ly lz in TD coordinates), swaps the
corridor LED pulse for TD's signal (one wave every 6 s from the entrance outward),
loops the projection movies, sets the render to 1920x1080 / 60 fps, and saves a
COPY of the file (the original .blend is not touched).

Run from the thesis folder:
  Blender --background Blender/venue_trimmed.blend \
      --python Build/tools/blender/walkthrough_blender.py -- <out.blend> [render_dir]

TD -> Blender coordinates: (x, y, z) -> (x, -z, y)  (TD is Y up, TD z = minus Blender y).
"""
import bpy, sys, os, math

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else bpy.data.filepath.replace('.blend', '_walkthrough.blend')
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(os.path.dirname(HERE))
TSV = os.path.join(BUILD, 'config', 'venue_walkthrough.tsv')
RENDER_DIR = argv[1] if len(argv) > 1 else os.path.join(BUILD, 'media', 'renders', 'venue_walkthrough_blender', 'frames') + '/'
FPS = 60
FOV_H = 65.0                       # TD cam_walk FOV (horizontal)

# TD pulse ramp (venue/table_led_pulse), u = metres / 18, offset = -0.55 + 1.55 * clock
B = 0.013                          # TD uses 0.035 x peak 5 (+ bloom); Blender has no bloom, so a brighter head (15) over the same dim base (~0.2)
PULSE = [(0.0, B), (0.33, B), (0.44, 0.3), (0.485, 0.8), (0.497, 1.0), (0.502, 1.0), (0.512, B), (1.0, B)]
PERIOD = 6.0
LED_PEAK = 15.0                    # emission at the wave head; 25 with TD's base made the whole branch clip to white (13 Dec check frames)


def td2bl(x, y, z):
	return (x, -z, y)


def read_rows():
	rows = [l.rstrip('\n').split('\t') for l in open(TSV) if l.strip()]
	head = rows[0]
	out = []
	for r in rows[1:]:
		d = dict(zip(head, r))
		out.append((d['name'], float(d['length']),
			td2bl(*(float(d[k]) for k in ('tx', 'ty', 'tz'))),
			td2bl(*(float(d[k]) for k in ('lx', 'ly', 'lz')))))
	return out


def smoothstep_keys(obj, path, keys):
	"""keys = [(frame, (x,y,z))]; TD's Timer 'ease in-out to value' = smoothstep per segment,
	which is exactly a Bezier with flat handles at 1/3 and 2/3 of each segment."""
	obj.animation_data_create()
	for f, val in keys:
		setattr(obj, path, val)
		obj.keyframe_insert(path, frame=f)
	act = obj.animation_data.action
	fcs = [fc for fc in _fcurves(act) if fc.data_path == path]
	for fc in fcs:
		kp = fc.keyframe_points
		for i, k in enumerate(kp):
			k.interpolation = 'BEZIER'
			k.handle_left_type = k.handle_right_type = 'FREE'
			prev_dx = (k.co[0] - kp[i - 1].co[0]) / 3 if i > 0 else 1
			next_dx = (kp[i + 1].co[0] - k.co[0]) / 3 if i < len(kp) - 1 else 1
			k.handle_left = (k.co[0] - prev_dx, k.co[1])
			k.handle_right = (k.co[0] + next_dx, k.co[1])


def _fcurves(act):
	if hasattr(act, 'fcurves') and act.fcurves:
		return list(act.fcurves)
	out = []                                       # Blender 4.4+ layered actions
	for layer in getattr(act, 'layers', []):
		for strip in layer.strips:
			for bag in strip.channelbags:
				out += list(bag.fcurves)
	return out


def setup_camera(rows, total_frames):
	s = bpy.context.scene
	coll = bpy.data.collections.get('cameras') or s.collection
	for n in ('cam-walkthrough', 'walk-target'):
		if n in bpy.data.objects:
			bpy.data.objects.remove(bpy.data.objects[n])
	tgt = bpy.data.objects.new('walk-target', None)
	tgt.empty_display_size = 0.3
	cd = bpy.data.cameras.new('cam-walkthrough')
	cd.sensor_fit = 'HORIZONTAL'
	cd.angle = math.radians(FOV_H)
	cd.clip_start, cd.clip_end = 0.1, 300
	cam = bpy.data.objects.new('cam-walkthrough', cd)
	coll.objects.link(tgt); coll.objects.link(cam)
	c = cam.constraints.new('TRACK_TO')
	c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
	t = 0.0
	ck, tk = [(1, rows[0][2])], [(1, rows[0][3])]
	for name, length, pos, look in rows:
		t += length
		f = 1 + round(t * FPS)
		ck.append((f, pos)); tk.append((f, look))
	smoothstep_keys(cam, 'location', ck)
	smoothstep_keys(tgt, 'location', tk)
	s.camera = cam
	return round(t * FPS)


def setup_led():
	m = bpy.data.materials['LED_Strip_White_Pulse']
	nt = m.node_tree; N = nt.nodes; L = nt.links
	sep = N['Separate XYZ']; ramp = N['Color Ramp']; gain = N['Math.013']
	for n in [n for n in N if n.name.startswith('walk_')]:
		N.remove(n)

	def math(op, a=None, b=None, name=None, x=0, y=0):
		n = N.new('ShaderNodeMath'); n.operation = op; n.name = n.label = 'walk_' + name
		n.location = (x, y)
		for i, v in enumerate((a, b)):
			if v is None: continue
			if isinstance(v, (int, float)): n.inputs[i].default_value = v
			else: L.new(v, n.inputs[i])
		return n

	# time in seconds, keyed linearly (frame 1 = 0 s), extrapolated
	tv = N.new('ShaderNodeValue'); tv.name = tv.label = 'walk_time'; tv.location = (-900, -600)
	tv.outputs[0].default_value = 0.0
	tv.outputs[0].keyframe_insert('default_value', frame=1)
	tv.outputs[0].default_value = 1.0
	tv.outputs[0].keyframe_insert('default_value', frame=1 + FPS)
	for fc in _fcurves(nt.animation_data.action):
		if 'walk_time' in fc.data_path:
			fc.extrapolation = 'LINEAR'
			for k in fc.keyframe_points: k.interpolation = 'LINEAR'
	clock = math('FRACT', math('DIVIDE', tv.outputs[0], PERIOD, 'period', -700, -600).outputs[0], None, 'clock', -550, -600)
	offset = math('MULTIPLY_ADD', clock.outputs[0], 1.55, 'offset', -400, -600); offset.inputs[2].default_value = -0.55
	u = math('DIVIDE', sep.outputs['X'], 18.0, 'u', -400, -450)
	pos = math('SUBTRACT', u.outputs[0], offset.outputs[0], 'pos', -250, -500)
	L.new(pos.outputs[0], ramp.inputs['Fac'])
	cr = ramp.color_ramp; cr.interpolation = 'LINEAR'
	while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
	cr.elements[0].position = PULSE[0][0]; cr.elements[0].color = (PULSE[0][1],) * 3 + (1,)
	for p, v in PULSE[1:]:
		e = cr.elements.new(p); e.color = (v, v, v, 1)
	gain.operation = 'MULTIPLY_ADD'; gain.inputs[1].default_value = LED_PEAK; gain.inputs[2].default_value = 0.0


def loop_projections(total):
	for o in bpy.context.scene.objects:
		mat = o.active_material
		if not (o.name.startswith('projection') and mat and mat.use_nodes): continue
		for n in mat.node_tree.nodes:
			if n.type == 'TEX_IMAGE' and n.image and n.image.source == 'MOVIE':
				iu = n.image_user
				iu.frame_duration = n.image.frame_duration
				iu.frame_start = 1; iu.frame_offset = 0
				iu.use_cyclic = True; iu.use_auto_refresh = True


def setup_render(frames):
	s = bpy.context.scene; r = s.render
	r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
	r.fps = FPS; s.frame_start, s.frame_end = 1, frames
	r.filepath = RENDER_DIR
	r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
	r.use_overwrite = False; r.use_placeholder = True    # several Blender runs can share the job / resume


rows = read_rows()
frames = setup_camera(rows, None)
setup_led()
loop_projections(frames)
setup_render(frames)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=False, relative_remap=True)
print('WALKTHROUGH saved', OUT, 'frames', frames, 'rows', len(rows))
