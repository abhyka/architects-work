"""chopexec_stones.py - /config/container_stones/chopexec_stones (CHOP Execute DAT on panel_stones)

KEYSTONE EDITOR (9 Dec 2026, Halim: "make keystone positioning interactive"): drag the keystones
on a to-scale top view of the main canvas. The picture is TD nodes (Circle + Text TOPs per stone
over a background, composited); only the dragging needs code, here:

  press    picks the stone under the mouse (within PICK m)
  drag     moves it, kept MARGIN m inside the canvas and MINSEP m away from the other stones
  release  writes the new positions into the venue JSON (config/venue_poc.json), reloads
           op.Config and bakes a new v10 network around them (~4 s, TD pauses meanwhile)

table_stones (id, x, y, sel) holds the positions while editing, in floor metres (x across,
y from the back wall). Load() refills it from op.Config (done when the editor opens).
"""

import json
import math
import os

PICK = .45      # m: how close to a stone a click has to be
MARGIN = .3     # m: stones stay this far inside the canvas edge
MINSEP = .6     # m: and this far from each other (their bands need room)


def _canvas():
    s = op.Config.Surface('main_canvas')
    return float(s['w']), float(s['h'])


def _table():
    return op('table_stones')


def Load():
    t = _table()
    t.clear()
    t.appendRow(['id', 'x', 'y', 'sel'])
    for r in op.Config.op('null_out_keystones').rows()[1:]:
        t.appendRow([r[0].val, r[1].val, r[2].val, 0])


def _mouse(chop):
    cw, cd = _canvas()
    return chop['u'].eval() * cw, (1 - chop['v'].eval()) * cd   # panel v = 0 at the bottom = the visitors' side


def _press(chop):
    x, y = _mouse(chop)
    t = _table()
    best, bd = None, PICK
    for i in range(1, t.numRows):
        d = math.hypot(float(t[i, 'x']) - x, float(t[i, 'y']) - y)
        if d < bd:
            best, bd = i, d
    parent.Stones.store('sel', best)
    parent.Stones.store('moved', False)
    if best is not None:
        t[best, 'sel'] = 1


def _drag(chop):
    i = parent.Stones.fetch('sel', None)
    if i is None:
        return
    cw, cd = _canvas()
    x, y = _mouse(chop)
    x = min(cw - MARGIN, max(MARGIN, x))
    y = min(cd - MARGIN, max(MARGIN, y))
    t = _table()
    for j in range(1, t.numRows):
        if j != i and math.hypot(float(t[j, 'x']) - x, float(t[j, 'y']) - y) < MINSEP:
            return                                   # too close to another stone: stay at the last good spot
    t[i, 'x'] = round(x, 2)
    t[i, 'y'] = round(y, 2)
    parent.Stones.store('moved', True)


def _release():
    i = parent.Stones.fetch('sel', None)
    parent.Stones.store('sel', None)
    t = _table()
    for j in range(1, t.numRows):
        t[j, 'sel'] = 0
    if i is None or not parent.Stones.fetch('moved', False):
        return
    Save()


def Save(bake=True):
    """Write table_stones into the venue JSON, reload op.Config, bake a new network."""
    path = os.path.join(project.folder, 'config', op.Config.op('ConfigExt').module.VENUE)
    with open(path) as f:
        v = json.load(f)
    t = _table()
    pos = {t[j, 'id'].val: (float(t[j, 'x']), float(t[j, 'y'])) for j in range(1, t.numRows)}
    for k in v['keystones']:
        if k['id'] in pos:
            k['x'], k['y'] = pos[k['id']]
    with open(path, 'w') as f:
        json.dump(v, f, indent=2, ensure_ascii=False)
        f.write('\n')
    op.Config.Reload()
    if bake:
        run("op.RenderV10.ext.V10Ext.Bake()", delayFrames=2)   # after this release event has finished


def onOffToOn(channel, sampleIndex, val, prev):
    if channel.name == 'lselect':
        _press(channel.owner)
    return


def onValueChange(channel, sampleIndex, val, prev):
    if channel.name in ('u', 'v') and channel.owner['lselect'].eval() > .5:
        _drag(channel.owner)
    return


def onOnToOff(channel, sampleIndex, val, prev):
    if channel.name == 'lselect':
        _release()
    return


def whileOn(channel, sampleIndex, val, prev):
    return


def whileOff(channel, sampleIndex, val, prev):
    return
