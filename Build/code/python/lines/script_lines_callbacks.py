"""script_lines_callbacks.py - /lines/script_lines_callbacks

Turns the growth network into one row of instance data per branch segment, so
geo_lines can draw every segment as a thin white rectangle on the GPU.

Reads the segment array GrowthExt already exports (see network.py export()):
  row 0: x0, y0, x1, y1 (metres)    row 1: s0, s1 (strength 0 at tips .. 1 on trunks)

Output channels (one sample per segment):
  chan1 tx    chan2 ty     centre of the segment, metres
  chan3 rz    angle in degrees
  chan4 sx    length + width (a little overlap so joints have no gaps)
  chan5 sy    width, metres: Tip Width .. Trunk Width by strength
  chan6 bright  Tip Brightness .. Trunk Brightness by strength
  Seed heads: dots (row 1 kind = 1) are squares of the given diameter at Seed Brightness;
  stems (kind = 2) are 2 x Tip Width at 0.6 x Seed Brightness.

Cooks every frame (cheap numpy) so it always matches the latest growth step.
"""

import numpy as np


def onSetupParameters(scriptOp):
    return


def onGetCookLevel(scriptOp):
    return CookLevel.ALWAYS


_last_field_key = None


def _refresh_fields():
    """Dust look: rebuild the flow-field textures when the growth exported a new skeleton."""
    global _last_field_key
    try:
        ext = op.Growth.ext.GrowthExt
        key = (id(ext.segs), tuple(id(x) for x in ext.LayerSegs))
    except Exception:
        return
    if key == _last_field_key:
        return
    _last_field_key = key
    for i in range(3):
        f = parent.Lines.op('script_field%d' % i)
        if f is not None:
            f.cook(force=True)


_last_venue = None


def _reset_trails_on_venue_change():
    """Feedback TOPs keep their resolution until reset, so after a venue change (other
    surface sizes) the dust trail buffers are reset once."""
    global _last_venue
    key = op.Config.op('null_out_surfaces').text
    if key == _last_venue:
        return
    first = _last_venue is None
    _last_venue = key
    if first:
        return
    for c in parent.Lines.children:
        if c.OPType == 'feedbackTOP' and c.name.startswith('feedback_trail'):
            c.par.resetpulse.pulse()


def onCook(scriptOp):
    _reset_trails_on_venue_change()
    if parent.Lines.par.Style.eval() == 'dust':
        _refresh_fields()
    try:
        segs = op.Growth.ext.GrowthExt.segs
    except Exception:
        segs = None                     # growth is re-initializing: draw nothing this frame
    out = np.zeros((6, 1), np.float32)
    if segs is not None:
        n = int((segs[1, :, 0] >= 0).sum())
        if n > 0:
            p = parent.Lines.par
            x0, y0, x1, y1 = segs[0, :n, 0], segs[0, :n, 1], segs[0, :n, 2], segs[0, :n, 3]
            s = 0.5 * (segs[1, :n, 0] + segs[1, :n, 1])
            shape = np.power(np.clip(s, 0.0, 1.0), float(p.Taper))   # >1 = thin for longer
            w = p.Tipwidth + (p.Trunkwidth - p.Tipwidth) * shape
            dx, dy = x1 - x0, y1 - y0
            length = np.hypot(dx, dy)
            bright = p.Tipbright + (p.Trunkbright - p.Tipbright) * shape
            kind = segs[1, :n, 2]
            stem = (kind > 1.5)                               # seed-head stems
            if stem.any():
                w = np.where(stem, float(p.Tipwidth) * 2.0, w)
                bright = np.where(stem, float(p.Seedbright) * 0.6, bright)
            dot = (kind > 0.5) & (kind < 1.5)                 # seed-head dots
            if dot.any():
                size = segs[1, :n, 3]
                w = np.where(dot, size, w)
                length = np.where(dot, 0.0, length)
                bright = np.where(dot, float(p.Seedbright), bright)
            out = np.stack([
                0.5 * (x0 + x1),
                0.5 * (y0 + y1),
                np.degrees(np.arctan2(dy, dx)),
                length + w,
                w,
                bright,
            ]).astype(np.float32)
    scriptOp.copyNumpyArray(out)
    return
