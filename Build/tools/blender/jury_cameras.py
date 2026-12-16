"""A Blender file to frame the jury slide pictures by hand (16 Dec 2026): one camera per picture, set up as the render
script renders (light, network stills, LED signal, 2:1). Run after render_client_mockups.py with the shot 'none':

  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/render_client_mockups.py -P Build/tools/blender/jury_cameras.py -- /tmp none
writes Blender/venue_jury_cameras.blend. Each camera has a timeline marker: the frame with the right moment of the LED signal.
"""
import bpy, os, math
from mathutils import Vector as V
s = bpy.context.scene; BUILD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(BUILD + '/tools/blender/render_client_mockups.py').read(); ns = {'T': 40.0}
exec(src[src.index('S = {'):src.index('}\n', src.index('S = {')) + 2], ns); S = ns['S']
td = lambda p: V((p[0], -p[2], p[1]))
OUT = os.path.join(os.path.dirname(BUILD), 'Blender', 'venue_jury_cameras.blend')
for o in bpy.data.collections['people'].objects: o.hide_render = True; o.hide_set(True)
for nd_mat, img in (('canvas', 'two_stones'), ('zone', 'two_stones')):
    for nd in bpy.data.materials['projection-v10-' + nd_mat].node_tree.nodes:
        if nd.type == 'TEX_IMAGE': nd.image = bpy.data.images.load(BUILD + f'/media/stills/v10/blender_states/7x7_{nd_mat}_{img}.jpg', check_existing=True)
col = bpy.data.collections.new('slide-cameras'); s.collection.children.link(col)
for m in list(s.timeline_markers): s.timeline_markers.remove(m)
for name, shot, frame in (('SLIDE-hall4', 'jury_hall4', 2401), ('SLIDE-corridor', 'jury_corridor_front', 163), ('SLIDE-hall5', 'jury_hall5', 2402)):
    c, l, t, fov = S[shot]; cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); col.objects.link(cam)
    cam.location = td(c); cam.rotation_euler = (td(l) - td(c)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(fov); cam.data.clip_start = .05; cam.data.clip_end = 300
    cam.data.show_passepartout = True; cam.data.passepartout_alpha = .9
    s.timeline_markers.new(name, frame=frame).camera = cam
    print('CAM', name, shot, [round(x, 2) for x in cam.location], 'frame', frame, 'lens %.1f' % cam.data.lens)
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 2400, 1200, 100
s.frame_start, s.frame_end = 1, max(s.frame_end, 2402); s.camera = bpy.data.objects['SLIDE-hall4']; s.frame_set(2401)
s.render.filepath = '//slide_render.jpg'
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True, copy=True); print('WROTE', OUT)
