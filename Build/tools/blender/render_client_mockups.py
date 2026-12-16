"""Client-document mockups from the Blender venue, rendered in Cycles (15 Dec 2026, layout 7 x 7).

Renders named shots (camera and look-at in TD coordinates) of Blender/venue_walkthrough.blend as it is saved, with the
web bake's overhead expo light and stills of the v10 study on the floor (media/stills/v10/blender_states/7x7_*.jpg,
captured from the browser study with the model's stone positions). The stones never light up, only the network does.
The .blend is not saved. Then run tools/docs/mockup_glow.sh to add the glow and copy into docs/client/img.

  Blender --background Blender/venue_walkthrough.blend \
      --python Build/tools/blender/render_client_mockups.py -- <out_dir> <shot,shot,...|all> [samples] [percent]
"""
import bpy, sys, math, os
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; SHOTS = argv[1].split(','); SAMPLES = int(argv[2]) if len(argv) > 2 else 32
BUILD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PCT = int(argv[3]) if len(argv) > 3 else 100
td = lambda x, y, z: (x, -z, y)
sys.argv = ['x', '--', '--base', os.environ.get('LED_BASE', '0')]
exec(open(BUILD + '/tools/blender/led_branch_glow.py').read(), {'__name__': 'led'})   # LED look on the corridor branches
T = 40.0
S = {  # name: (cam TD xyz, look TD xyz, time s, hfov)
 'hall4_zone_edge': ((1.5, 1.7, 2.3), (-7.0, 0.6, 2.3), T, 65),
 'hall4_zone_side': ((-2.5, 1.6, -2.2), (-7.5, 0.4, 3.2), T, 65),
 'hall4_stones': ((-4.6, 1.3, 5.2), (-8.2, 0.5, 2.6), T, 65),
 'hall4_hanging': ((-4.6, 1.6, 2.3), (-8.0, 4.2, 2.3), T, 65),
 'hall4_behind': ((-11.6, 2.2, 2.3), (-3.0, 0.2, 2.3), T, 65),
 'hall4_overview': ((3.0, 4.2, 2.3), (-7.0, 0.0, 2.3), T, 65),
 'corridor_from_hall4': ((24.0, 1.7, 2.8), (44.0, 2.0, 0.6), 3.0, 65),
 'corridor_to_hall4': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 3.0, 65),
 'corridor_to_hall5': ((42.9, 1.7, 4.6), (56.0, 2.0, 0.2), 3.0, 65),
 'entrance_hall': ((44.2, 1.7, 29.0), (44.2, 1.9, 0.0), 3.0, 70),
 'entrance_door': ((44.2, 1.7, 1.2), (44.2, 1.6, 30.0), 3.0, 75),
 'hall5_entrance': ((64.5, 1.7, 4.6), (73.27, 2.6, 2.54), T, 75),
 'hall5_screen': ((67.0, 1.7, 2.54), (73.27, 2.9, 2.54), T, 82),
 'hall5_overview': ((70.5, 2.0, 11.5), (66.5, 3.4, 2.54), T, 90),
 'hero': ((-2.0, 1.9, 2.1), (-7.2, 0.4, 2.0), T, 70),
 'zone_visitors': ((0.9, 2.5, 3.2), (-6.5, 0.3, 2.3), T, 66),
 'visual_idle': ((1.2, 3.2, 2.33), (-6.3, 0.0, 2.33), T, 62),
 'visual_touch_one': ((1.2, 3.2, 2.33), (-6.3, 0.0, 2.33), T, 62),
 'visual_touch_two': ((1.2, 3.2, 2.33), (-6.3, 0.0, 2.33), T, 62),
 'visual_tracking': ((1.2, 3.2, 2.33), (-6.3, 0.0, 2.33), T, 62),
 # jury presentation, slide 4 (16 Dec 2026): 2:1 pictures, 2400 x 1200 (RES=2400x1200)
 'jury_hall4': ((0.0, 4.1, 2.33), (-6.55, 0.0, 2.33), T, 57),
 'jury_hall4_no_flowers': ((0.0, 4.1, 2.33), (-6.55, 0.0, 2.33), T, 57),
 'jury_hall4_side': ((-2.0, 2.6, -1.0), (-7.4, 1.5, 2.7), T, 78),
 'jury_corridor': ((44.6, 1.7, 4.3), (55.0, 2.0, 0.5), 3.4, 74),
 'jury_corridor_front': ((44.2, 1.8, 5.9), (44.2, 1.95, 0.0), 2.7, 120),
 'jury_hall5': ((61.8, 1.7, 2.54), (73.27, 2.35, 2.54), T, 58),
 'pulse_1': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 1.9, 65),
 'pulse_2': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 3.2, 65),
 'pulse_3': ((45.5, 1.7, 4.6), (33.0, 2.0, 0.2), 4.5, 65),
}
s = bpy.context.scene
cam = bpy.data.objects['cam-walkthrough']; tgt = bpy.data.objects['walk-target']
for o in (cam, tgt): o.animation_data_clear()
s.camera = cam; cam.data.sensor_fit = 'HORIZONTAL'
s.render.use_compositing = False
s.render.resolution_percentage = PCT
if 'RES' in os.environ: s.render.resolution_x, s.render.resolution_y = map(int, os.environ['RES'].split('x'))
s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.cycles.use_adaptive_sampling = True
s.cycles.max_bounces = 6
for o in s.objects:
    if o.type == 'VOLUME' or 'haze' in o.name: o.hide_render = True
D = bpy.data; arg = lambda n, d: d                       # the web bake's overhead expo light (FILL / WASH + add_fill)
src = open(BUILD + '/tools/blender/bake_venue_web.py').read()
exec(src[src.index('FILL = ['):src.index('SOFT_BLEND =')]); add_fill()
s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 92
STATES = os.path.join(BUILD, 'media/stills/v10/blender_states') + '/'


def still(mat_name, img):
    """Show a still frame on a projection surface instead of its idle movie."""
    for nd in bpy.data.materials[mat_name].node_tree.nodes:
        if nd.type == 'TEX_IMAGE':
            nd.image = bpy.data.images.load(img, check_existing=True)


def floor(state):
    still('projection-v10-canvas', STATES + f'7x7_canvas_{state}.jpg'); still('projection-v10-zone', STATES + f'7x7_zone_{state}.jpg')


PEOPLE = {'__name__': 'people'}
exec(open(BUILD + '/tools/blender/add_people.py').read(), PEOPLE)


def show(*names):
    """Only these visitors are in the picture."""
    for o in bpy.data.collections['people'].objects:
        o.hide_render = not o.name.startswith(names) if names else True


# visitors: one hand on K1 and K4 (the stones held in 7x7_canvas_two_stones), and three in the zone, at the visitor
# lights of 7x7_zone_visitors (study x, z -> model: depth -9.36 + (z + 1.25) * 1.6, across -5.83 + (x + 2) * 1.75)
PEOPLE['holding']('visitor-k1', 1, (1, -0.35), 'sand', 0.72)
PEOPLE['holding']('visitor-k4', 4, (1, 0.5), 'navy', 0.72)
PEOPLE['person']('visitor-zone-1', (-3.84, -4.52), (-1, 0.1), 'walk', 'grey')
PEOPLE['person']('visitor-zone-2', (-2.96, -1.98), (-1, 0.1), 'stand', 'olive')
PEOPLE['person']('visitor-zone-3', (-4.32, -0.06), (-1, -0.2), 'walk', 'sand')
PEOPLE['fill']((2.2, -2.3, 2.6), (-3, -2.3, 0.9), power=45.0)
STATE = {'hero': 'two_stones', 'zone_visitors': 'visitors', 'visual_touch_one': 'one_stone', 'visual_touch_two': 'two_stones', 'visual_tracking': 'visitors'}
WHO = {'hero': ('visitor-k1', 'visitor-k4', 'people-fill'), 'visual_touch_one': ('visitor-k1', 'people-fill'), 'visual_touch_two': ('visitor-k1', 'visitor-k4', 'people-fill'),
       'zone_visitors': ('visitor-zone', 'people-fill'), 'visual_tracking': ('visitor-zone', 'people-fill')}
for n in ('jury_hall4', 'jury_hall4_no_flowers', 'jury_hall4_side'): STATE[n] = 'two_stones'      # no visitors in the jury pictures (Halim)
GAIN = 1.8                                               # the idle network is faint in a still seen from far away; in motion it reads
for m in ('projection-v10-canvas', 'projection-v10-zone'):
    for nd in bpy.data.materials[m].node_tree.nodes:
        if 'Emission Strength' in nd.inputs: nd.inputs['Emission Strength'].default_value *= GAIN
        elif nd.type == 'EMISSION': nd.inputs['Strength'].default_value *= GAIN
exec(open(BUILD + '/tools/blender/hall5_td_video.py').read(), {'__file__': BUILD + '/tools/blender/hall5_td_video.py'})     # Hall 5 plays the TD recording
BEDS = [o for o in s.objects if not o.hide_render and ('flower' in o.name.lower() or any('flower' in c.name.lower() for c in o.users_collection))]
print('BEDS', [o.name for o in BEDS])
if SHOTS == ['all']: SHOTS = [n for n in S]
for n in [n for n in SHOTS if n != 'none']:     # 'none' = only set the scene up (jury_cameras.py)
    floor(STATE.get(n, 'idle')); show(*WHO.get(n, ()))
    for o in BEDS: o.hide_render = n.endswith('no_flowers')
    c, l, t, fov = S[n]
    cam.location = td(*c); tgt.location = td(*l); cam.data.angle = math.radians(fov)
    s.frame_set(1 + round(t * 60))
    s.render.filepath = os.path.join(OUT, n + '.jpg')
    import time; t0=time.time(); bpy.ops.render.render(write_still=True); print('TIME', n, round(time.time()-t0,1))
    print('SHOT', n)
