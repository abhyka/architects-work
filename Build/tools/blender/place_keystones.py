"""place_keystones.py - put the keystones of the venue model where TouchDesigner has them.

Reads config/venue_poc.json (the keystone editor's layout) and scales it from the TouchDesigner canvas
(4 x 2.5 m today) onto the model's 7 x 4 m canvas, so the layout keeps its proportions. keystone-0N = KN.
Run after trim_venue.py, then light_venue.py again (the pin spots follow the stones):
    /Applications/Blender.app/Contents/MacOS/Blender --background Blender/venue_trimmed.blend \
        --python Build/tools/blender/place_keystones.py -- Build/config/venue_poc.json

Mapping (same as the projection, see project_venue.py): config x (across the canvas) -> model y from -5.83
to 1.17; config y (0 = back wall, h = front edge toward the zone) -> model x from -9.36 to -5.36.
"""
import bpy
import json
import sys

CANVAS = (-9.36, -5.83, -5.36, 1.17)          # model x0, y0, x1, y1 (trim_venue.py)
cfg_path = sys.argv[sys.argv.index('--') + 1]
cfg = json.load(open(cfg_path))
cv = next(s for s in cfg['surfaces'] if s['name'] == 'main_canvas')

for k in cfg['keystones']:
    n = int(k['id'].lstrip('K'))
    ob = bpy.data.objects.get('keystone-%02d' % n)
    if ob is None:
        print('PLACE no model stone for', k['id'])
        continue
    u = (k['x'] - cv['x']) / cv['w']           # 0..1 across
    v = (k['y'] - cv['y']) / cv['h']           # 0 back .. 1 front
    ob.location.x = CANVAS[0] + v * (CANVAS[2] - CANVAS[0])
    ob.location.y = CANVAS[1] + u * (CANVAS[3] - CANVAS[1])
    print('PLACE %s -> %s at x %.2f y %.2f' % (k['id'], ob.name, ob.location.x, ob.location.y))

bpy.ops.wm.save_mainfile(compress=True)
