"""OutputExt.py - /output/OutputExt (extension on the output COMP, op.Output)

Puts everything together. Per surface (docs/contracts.md "Layers per surface"):
  null_out_main_canvas    loop (F6) -> network (F4) on top     projector image
  null_out_tracked_area   feet (F2) on black                   projector image
And one combined TEST VIEW (null_out_test, 1280 x 1280) for demos and recordings:
every surface to scale where it sits on the floor (from op.Config), centred in the floor
area, and a panel with the live state, counts and connections. (The LED corridor strip
was removed with the leds COMP, 3 Dec 2026; LEDs are out of the PoC.)

Promoted: Rect(name, i) - pixel rect component for the test-view shader uniforms
(name = main / tracked; i = 0 x, 1 y, 2 w, 3 h; top-left origin),
PanelText() - the panel's text.
"""

SIZE = 1280                   # test view resolution (Non-Commercial max)
MARGIN = 24
FLOOR_W = 784                 # floor area on the left; the panel uses the rest


class OutputExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp

    # ------------------------------------------------------------ layout

    def _surfaces(self):
        t = op.Config.op('null_out_surfaces')
        out = {}
        for i in range(1, t.numRows):
            out[t[i, 'name'].val] = tuple(float(t[i, c].val) for c in ('x', 'y', 'w', 'h'))
        return out

    def _layout(self):
        surf = self._surfaces()
        main = op.Config.Surface('main_canvas')
        main = (main['x'], main['y'], main['w'], main['h'])
        tracked = surf.get('tracked_area')
        rects = [main] + ([tracked] if tracked else [])
        x0 = min(r[0] for r in rects); y0 = min(r[1] for r in rects)
        x1 = max(r[0] + r[2] for r in rects); y1 = max(r[1] + r[3] for r in rects)
        panel = bool(self.ownerComp.par.Panel.eval())
        # Panel off: no info text, the floor uses the whole view
        floor_w = FLOOR_W if panel else SIZE - 2 * MARGIN
        floor_h = SIZE - 2 * MARGIN
        s = min(floor_w / max(x1 - x0, 1e-3), floor_h / max(y1 - y0, 1e-3))     # pixels per metre
        ox = MARGIN + (floor_w - (x1 - x0) * s) / 2
        oy = MARGIN + (floor_h - (y1 - y0) * s) / 2

        def px(r):
            return (ox + (r[0] - x0) * s, oy + (r[1] - y0) * s, r[2] * s, r[3] * s)

        return {'main': px(main), 'tracked': px(tracked) if tracked else (0, 0, 0, 0)}

    def Rect(self, name, i):
        return float(self._layout()[name][i])

    # ------------------------------------------------------------ model projector (jury, 10 Dec 2026)

    def ModelPx(self, which):
        """Pixel size of one part of the joined model image (canvas on top of the zone, same
        pixels per metre). which: 'cw' canvas width, 'ch' canvas height, 'zh' zone height.
        The scale is the largest that fits the projector (Model Resolution) in the chosen
        orientation and stays within 1280 px (TouchDesigner Non-Commercial)."""
        p = self.ownerComp.par
        main = op.Config.Surface('main_canvas')
        surf = self._surfaces()
        W = float(main['w']); D1 = float(main['h'])
        D2 = surf['tracked_area'][3] if 'tracked_area' in surf else 0.0
        D = D1 + D2
        pw, ph = float(p.Modelresw), float(p.Modelresh)
        if p.Modelrotate:                       # depth runs across the projector
            s = min(pw / D, ph / W)
        else:
            s = min(pw / W, ph / D)
        s = min(s, 1280 / max(W, D))
        return int(round({'cw': W, 'ch': D1, 'zh': D2}[which] * s))

    # ------------------------------------------------------------ panel

    def PanelText(self):
        if not self.ownerComp.par.Panel.eval():
            return ''
        return self._panelText()

    def _panelText(self):
        def table(path):
            t = op(path)
            return [[c.val for c in r] for r in t.rows()[1:]] if t is not None else []

        st = dict(table('/project1/state/null_out_state'))
        touch = table('/project1/touch/null_out_touch')
        conns = table('/project1/network/null_out_connections')
        venue = dict(table('/project1/config/null_out_venue'))
        lines = [
            'ORGANIC CONNECTIONS',
            'test view  -  %s  -  %s' % (venue.get('version', '?'), venue.get('hall', '')),
            '',
            'STATE   %s' % st.get('state', '?').upper(),
            '        %s s   (was %s)' % (st.get('since', '0'), st.get('previous', '?')),
            '',
            'people        %s' % st.get('people', '0'),
            'touched       %s' % st.get('touched', '0'),
            'connections   %s' % st.get('connections', '0'),
            '',
            'keystones',
        ]
        if touch:
            lines += ['  %s  %s' % (r[0], ('TOUCHED  %.1f s' % float(r[2])) if r[1] == '1' else '-') for r in touch]
        else:
            lines.append('  (none in this version)')
        lines += ['', 'connections']
        if conns:
            lines += ['  %s-%s  %-5s  %.2f' % (r[0], r[1], r[2], float(r[3])) for r in conns[:8]]
        else:
            lines.append('  -')
        return '\n'.join(lines)
