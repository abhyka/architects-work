"""script_field_callbacks.py - /lines/script_field0..2 (Script TOPs)

Flow-field textures for the dust look, one per depth layer: script_field0 = the main
(interactive) network incl. the tracked area below the canvas, script_field1 / 2 = the
back layers (op.Growth LayerSegs, canvas only).
Cooked from script_lines whenever the growth exported a new skeleton.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        ext = op.Growth.ext.GrowthExt
        layer = int(scriptOp.name[-1])
        if layer == 0:
            segs = ext.segs
        else:
            ls = ext.LayerSegs
            segs = ls[layer - 1] if len(ls) >= layer else None
    except Exception:
        segs = None                     # growth is re-initializing
    g = op.Growth.par
    res = int(parent.Lines.par.Fieldres.eval())
    w, h = float(g.Canvasw.eval()), float(g.Canvash.eval())
    # the main layer also covers the tracked area below the canvas (visitor branches start
    # at people's feet); back layers only the canvas
    y0 = -float(op.Growth.ext.GrowthExt.TrackedDepth) if layer == 0 else 0.0
    rows = max(1, int(round(res * (h - y0) / w)))
    img = op('dustfield').module.build(segs, w, h - y0, y0, res, rows)
    scriptOp.copyNumpyArray(img)
    return
