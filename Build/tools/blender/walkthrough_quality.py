"""Quality pass for the Blender walkthrough (13 Dec 2026, Halim: "let's do 2-3").

Run after walkthrough_blender.py, on Blender/venue_walkthrough.blend; saves in place:
  Blender --background Blender/venue_walkthrough.blend \
      --python Build/tools/blender/walkthrough_quality.py [-- --off]
`--off` undoes it (back to the settings from Halim's venue file).

What it changes:
  - EEVEE: full-resolution, higher-quality raytraced reflections; softer, cleaner shadows
    (more shadow rays and steps); full-resolution fast GI.
  - Haze: one thin volume box over the whole venue, so the spots draw light beams
    (volumetric shadows on, so the beams are cut by objects).
  - Bloom: compositor Glare (Bloom), as TouchDesigner's bloom on LEDs, globes and projections.
  - Motion blur on the camera moves (shutter 0.5 = 180 degrees).
  - AgX look 'Medium High Contrast'.
"""
import bpy, sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OFF = '--off' in argv

HAZE_NAME = 'walk-haze'
HAZE_DENSITY = 0.006                  # per metre; tuned by eye on the check stops
HAZE_ANISO = 0.6                      # forward scattering: beams read best looking toward the light
BOUNDS = ((-24.0, -32.3, 0.0), (86.0, 23.0, 8.0))    # venue meshes (x, y) and up to the trusses
BLOOM = dict(threshold=1.0, strength=0.35, size=0.6)
LOOK = 'AgX - Medium High Contrast'

s = bpy.context.scene
e = s.eevee
ro = e.ray_tracing_options

# ---------------------------------------------------------------- EEVEE quality
if OFF:
	ro.resolution_scale, ro.screen_trace_quality, ro.trace_max_roughness = '2', 0.25, 0.5
	e.shadow_ray_count, e.shadow_step_count = 1, 6
	e.fast_gi_resolution = '2'
	e.use_volumetric_shadows = False
else:
	ro.resolution_scale = '1'           # reflections at full resolution (was half)
	ro.screen_trace_quality = 1.0       # was 0.25
	ro.trace_max_roughness = 0.75       # rougher floors still get traced reflections
	e.shadow_ray_count = 3              # was 1: less blotchy soft shadows
	e.shadow_step_count = 16            # was 6
	e.fast_gi_resolution = '1'          # bounce light at full resolution
	e.use_volumetric_shadows = True     # beams are blocked by objects
	e.volumetric_tile_size = '4'
	e.volumetric_end = 80.0

# ---------------------------------------------------------------- haze
old = bpy.data.objects.get(HAZE_NAME)
if old:
	bpy.data.objects.remove(old)
if not OFF:
	(x0, y0, z0), (x1, y1, z1) = BOUNDS
	me = bpy.data.meshes.new(HAZE_NAME)
	v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
	f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
	me.from_pydata(v, [], f)
	ob = bpy.data.objects.new(HAZE_NAME, me)
	s.collection.objects.link(ob)
	mat = bpy.data.materials.get(HAZE_NAME) or bpy.data.materials.new(HAZE_NAME)
	mat.use_nodes = True
	N = mat.node_tree.nodes; L = mat.node_tree.links
	N.clear()
	vol = N.new('ShaderNodeVolumePrincipled')
	vol.inputs['Density'].default_value = HAZE_DENSITY
	vol.inputs['Anisotropy'].default_value = HAZE_ANISO
	vol.inputs['Color'].default_value = (1, 1, 1, 1)
	out = N.new('ShaderNodeOutputMaterial')
	L.new(vol.outputs['Volume'], out.inputs['Volume'])
	me.materials.append(mat)
	ob.visible_shadow = False

# ---------------------------------------------------------------- bloom (compositor)
if OFF:
	s.compositing_node_group = None
else:
	ng = bpy.data.node_groups.get('walk-post') or bpy.data.node_groups.new('walk-post', 'CompositorNodeTree')
	ng.nodes.clear()
	for it in list(ng.interface.items_tree):
		ng.interface.remove(it)
	ng.interface.new_socket('Image', in_out='INPUT', socket_type='NodeSocketColor')
	ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
	gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
	gl = ng.nodes.new('CompositorNodeGlare')
	gl.inputs['Type'].default_value = 'Bloom'
	gl.inputs['Threshold'].default_value = BLOOM['threshold']
	gl.inputs['Strength'].default_value = BLOOM['strength']
	gl.inputs['Size'].default_value = BLOOM['size']
	ng.links.new(gi.outputs[0], gl.inputs['Image'])
	ng.links.new(gl.outputs[0], go.inputs[0])
	s.compositing_node_group = ng
	s.render.use_compositing = True

# ---------------------------------------------------------------- motion blur, look
s.render.use_motion_blur = not OFF
s.render.motion_blur_shutter = 0.5
s.view_settings.look = 'None' if OFF else LOOK

bpy.ops.wm.save_mainfile()
print('QUALITY', 'off' if OFF else 'on', bpy.data.filepath)
