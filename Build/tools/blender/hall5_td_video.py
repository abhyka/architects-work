"""The TouchDesigner recording of the main canvas on the three Hall 5 canvases (16 Dec 2026, Halim).

Blender/projection/hall5_td_7x4.mp4: 48 s loop, 60 fps, from final_design.toe (canvas only, touches), cropped top and bottom
to the canvases' 7 x 4 shape and flipped left-right, because the canvases' texture coordinates run mirrored. FRAME_START puts the moment with all four stones held at frame 2402,
the Hall 5 slide camera's frame.

  Blender -b Blender/venue_walkthrough.blend -P Build/tools/blender/hall5_td_video.py -- --save
Also run by render_client_mockups.py (without saving).
"""
import bpy, os, sys
FRAMES, FRAME_START = 2880, 723
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for nd in bpy.data.materials['projection-v10-hall5'].node_tree.nodes:
    if nd.type == 'TEX_IMAGE':
        nd.image = bpy.data.images.load(os.path.join(ROOT, 'Blender/projection/hall5_td_7x4.mp4'), check_existing=True)
        u = nd.image_user
        u.frame_duration, u.frame_start, u.frame_offset, u.use_cyclic, u.use_auto_refresh = FRAMES, FRAME_START, 0, True, True
        print('HALL5', nd.image.filepath, nd.image.source, nd.image.frame_duration)
if '--save' in sys.argv:
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(); print('SAVED', bpy.data.filepath)
