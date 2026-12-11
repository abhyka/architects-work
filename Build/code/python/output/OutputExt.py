"""OutputExt.py - /output/OutputExt (extension on the output COMP, op.Output)

Puts everything together. Per surface (docs/contracts.md "Layers per surface"):
  null_out_main_canvas    loop (render_v10) with the edge fade        canvas image
  null_out_tracked_area   render_v10 zone with its vignette           zone image
  null_out_joined         canvas on top of the zone, same scale (the jury's single projector)
The test view (null_out_test, floor to scale + a live info panel from the state and
network COMPs) was removed 11 Dec 2026 with those COMPs.

Promoted: JoinedPx(which) - pixel sizes of the joined image and where its seam is.
"""


class OutputExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp

    def _surfaces(self):
        t = op.Config.op('null_out_surfaces')
        out = {}
        for i in range(1, t.numRows):
            out[t[i, 'name'].val] = tuple(float(t[i, c].val) for c in ('x', 'y', 'w', 'h'))
        return out

    # ------------------------------------------------------------ joined image (jury, 10 / 11 Dec 2026)

    def JoinedPx(self, which):
        """Pixel size of one part of null_out_joined (canvas on top of the zone, same pixels
        per metre, the long side 1280 px = TouchDesigner Non-Commercial's limit).
        which: 'cw' canvas width, 'ch' canvas height, 'zh' zone height, 'seam' the seam's
        height as a fraction of the joined image measured from the bottom (= zone share).
        The projector component fits, rotates and pins this image to the projector."""
        main = op.Config.Surface('main_canvas')
        surf = self._surfaces()
        W = float(main['w']); D1 = float(main['h'])
        D2 = surf['tracked_area'][3] if 'tracked_area' in surf else 0.0
        if which == 'seam':
            return D2 / max(D1 + D2, 1e-6)
        s = 1280 / max(W, D1 + D2)
        return int(round({'cw': W, 'ch': D1, 'zh': D2}[which] * s))
