"""Client-document mockups from the Blender venue (15 Dec 2026), rendered in Cycles.

Builds Hall 5's three canvases (hall5_three_canvases.py) in memory (the corridor keeps the model's
original branches: the curving ones from grow_corridor_branches.py were rolled back on 15 Dec), then renders each named shot (camera and look-at in TD coordinates).
The .blend is not saved. Then run tools/docs/mockup_glow.sh to add the glow and copy into docs/client/img/renders.

  ENGINE=CYCLES Blender --background Blender/venue_walkthrough.blend \
      --python Build/tools/blender/render_client_mockups.py -- <out_dir> <shot,shot,...> [samples]
"""
import bpy, sys, math, os
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; SHOTS = argv[1].split(',') ; SAMPLES = int(argv[2]) if len(argv) > 2 else 32
BUILD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.argv = ['x', '--']
td = lambda x, y, z: (x, -z, y)
exec(open(BUILD + '/tools/blender/hall5_three_canvases.py').read(), {'__name__': 'hall5'})
sys.argv = ['x', '--', '--base', os.environ.get('LED_BASE', '4')]
exec(open(BUILD + '/tools/blender/led_branch_glow.py').read(), {'__name__': 'led'})   # LED look on the corridor branches
T = 40.0
S = {  # name: (cam TD xyz, look TD xyz, time s, hfov)
 'hall4_zone_edge': ((1.5, 1.7, 2.3), (-7.0, 0.6, 2.3), T, 65),
 'hall4_zone_side': ((-2.5, 1.6, -2.2), (-7.5, 0.4, 3.2), T, 65),
 'hall4_stones': ((-4.6, 1.3, 5.2), (-8.2, 0.5, 2.6), T, 65),
 'hall4_hanging': ((-4.6, 1.6, 2.3), (-8.0, 4.2, 2.3), T, 65),
 'hall4_behind': ((-11.6, 2.2, 2.3), (-3.0, 0.2, 2.3), T, 65),
 'hall4_overview': ((3.0, 4.2, 2.3), (-7.0, 0.0, 2.3), T, 65),
 'corridor_from_hall4': ((24.0, 1.7, 2.8), (44.0, 2.0, 0.6), 2.2, 65),
 'corridor_to_hall4': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 2.2, 65),
 'corridor_to_hall5': ((42.9, 1.7, 4.6), (56.0, 2.0, 0.2), 2.2, 65),
 'hall5_entrance': ((64.5, 1.7, 4.6), (73.27, 2.6, 2.54), T, 75),
 'hall5_screen': ((67.0, 1.7, 2.54), (73.27, 2.9, 2.54), T, 82),
 'hall5_overview': ((70.5, 2.0, 11.5), (66.5, 3.4, 2.54), T, 90),
 'hero': ((-3.7, 1.6, 0.9), (-8.4, 0.8, 3.0), T, 62),
 'zone_visitors': ((0.9, 1.7, 2.3), (-5.5, 0.6, 2.4), T, 80),
 'pulse_1': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 0.86, 65),
 'pulse_2': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 1.91, 65),
 'pulse_3': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 2.99, 65),
}
s = bpy.context.scene
cam = bpy.data.objects['cam-walkthrough']; tgt = bpy.data.objects['walk-target']
for o in (cam, tgt): o.animation_data_clear()
s.camera = cam; cam.data.sensor_fit = 'HORIZONTAL'
ENGINE = os.environ.get('ENGINE', 'EEVEE')
s.render.use_compositing = False
if ENGINE == 'CYCLES':
    s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.cycles.use_adaptive_sampling = True
    s.cycles.max_bounces = 6; s.cycles.volume_bounces = 0
else:
    s.eevee.taa_render_samples = SAMPLES
s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 92
# brighter idle glow for stills (TD adds bloom; the walkthrough base was 0.013 x 15)
cr = bpy.data.materials['LED_Strip_White_Pulse'].node_tree.nodes['Color Ramp'].color_ramp
for e in cr.elements:
    if e.color[0] < 0.05: e.color = (0.06, 0.06, 0.06, 1)
# interactive states on the floor: stills from the TD recordings (canvas warped by warp_canvas_still.py;
# zone = 41 s of media/renders/v10_cleanup_60s/zone.mov)
STATES = os.path.join(BUILD, 'media/stills/v10/blender_states') + '/'


def still(mat_name, png):
    """Show a still frame on a projection surface instead of its idle movie."""
    for nd in bpy.data.materials[mat_name].node_tree.nodes:
        if nd.type == 'TEX_IMAGE':
            nd.image = bpy.data.images.load(png, check_existing=True)


def hold(stones):
    """The held stones' tops glow, as in the live viewer."""
    for i in stones:
        lid = bpy.data.objects[f'keystone-0{i}-sensor-lid']
        m = lid.active_material.copy(); m.name = f'sensor_lid_held_{i}'
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Emission Color'].default_value = (0.8, 0.93, 1.0, 1)
        b.inputs['Emission Strength'].default_value = 6.0
        lid.material_slots[0].material = m


PEOPLE = {'__name__': 'people'}
exec(open(BUILD + '/tools/blender/add_people.py').read(), PEOPLE)


def holders():
    """Two visitors, each with a hand on a held stone (1 and 2), standing behind them."""
    if 'visitor-k1' not in bpy.data.objects:
        PEOPLE['holding']('visitor-k1', 1, (-0.5, -1), 'sand')
        PEOPLE['holding']('visitor-k2', 2, (-1, 0.4), 'navy')


def walkers():
    """Visitors in the zone, at the visitor lights of the zone still, heading for the stones."""
    PEOPLE['person']('visitor-zone-1', (-2.2, 0.0), (-1, -0.15), 'walk', 'grey')
    PEOPLE['person']('visitor-zone-2', (-3.96, -4.19), (-1, 0.2), 'walk', 'sand')
    PEOPLE['person']('visitor-zone-3', (-2.0, -4.2), (-1, 0.35), 'stand', 'olive')
    PEOPLE['fill']((2.2, -2.3, 2.6), (-3, -2.3, 0.9), power=45.0)


STATE_SHOTS = {
 'hero': (lambda: (still('projection-v10-canvas', STATES + 'canvas_two_stones_held.jpg'), hold((1, 2)), holders())),
 'zone_visitors': (lambda: (still('projection-v10-zone', STATES + 'zone_visitors.jpg'), walkers())),
}
for n in SHOTS:
    if n in STATE_SHOTS: STATE_SHOTS[n]()
    c, l, t, fov = S[n]
    cam.location = td(*c); tgt.location = td(*l); cam.data.angle = math.radians(fov)
    s.frame_set(1 + round(t * 60))
    s.render.filepath = os.path.join(OUT, n + '.jpg')
    import time; t0=time.time(); bpy.ops.render.render(write_still=True); print('TIME', n, round(time.time()-t0,1))
    print('SHOT', n)
