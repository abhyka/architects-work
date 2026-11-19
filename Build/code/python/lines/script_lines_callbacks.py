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

Cooks every frame (cheap numpy) so it always matches the latest growth step.
"""

import numpy as np


def onSetupParameters(scriptOp):
    return


def onGetCookLevel(scriptOp):
    return CookLevel.ALWAYS


def onCook(scriptOp):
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
            out = np.stack([
                0.5 * (x0 + x1),
                0.5 * (y0 + y1),
                np.degrees(np.arctan2(dy, dx)),
                length + w,
                w,
                p.Tipbright + (p.Trunkbright - p.Tipbright) * shape,
            ]).astype(np.float32)
    scriptOp.copyNumpyArray(out)
    return
