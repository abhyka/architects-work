"""ConfigExt.py - /config/ConfigExt (extension on the config COMP, global shortcut op.Config)

Step 0: one place that knows the venue. Loads config/<file>.json for the chosen
Version and fills the tables every feature reads (see docs/contracts.md):

  null_out_venue      key, value                       (flat facts: sizes, hall, led_* ...)
  null_out_surfaces   name, kind, x, y, w, h, output_w, output_h, projectors, layers
                      (floor versions: main_canvas = loop + network, tracked_area = feet)
  null_out_keystones  id, x, y, height, size, label     (static keystone positions; size = radius, m)
  null_out_hanging    id, x, y, drop
  null_out_tracked    x, y, w, h                         (the tracked / interaction area)

Custom parameters: Version (poc / barebones / baseline / bestcase / hall5), Reload.
Promoted: Reload(), Data (the whole JSON as a dict), Get(key, default),
Surface(name) -> dict for one surface (falls back to the first one).
All positions in metres; see docs/contracts.md for the coordinate system.
"""

import json
import os

FILES = {
    'poc': 'venue_poc.json',
    'barebones': 'venue_barebones.json',
    'baseline': 'venue_baseline.json',
    'bestcase': 'venue_bestcase.json',
    'hall5': 'hall5.json',
}


class ConfigExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self._data = {}
        self.Reload()

    # ------------------------------------------------------------ promoted

    @property
    def Data(self):
        return self._data

    def Get(self, key, default=None):
        return self._data.get(key, default)

    def Surface(self, name):
        """One surface as a dict (x, y, w, h in metres, output_w/h in pixels...).
        Falls back to the first surface (e.g. Barebones has only 'canvas'), then to a
        7 x 7 m, 1280 x 1280 default. Reads the table, so expressions using it recook
        when the venue changes."""
        t = self.ownerComp.op('null_out_surfaces')
        rows = [r for r in t.rows()[1:]] if t.numRows > 1 else []
        hit = next((r for r in rows if r[0].val == name), rows[0] if rows else None)
        if hit is None:
            return {'name': name, 'x': 0.0, 'y': 0.0, 'w': 7.0, 'h': 7.0, 'output_w': 1280, 'output_h': 1280}
        head = [c.val for c in t.row(0)]
        out = {}
        for k, cell in zip(head, hit):
            v = cell.val
            try:
                out[k] = int(v) if k in ('output_w', 'output_h', 'projectors') else float(v)
            except ValueError:
                out[k] = v
        return out

    def Reload(self):
        version = self.ownerComp.par.Version.eval()
        path = os.path.join(project.folder, 'config', FILES.get(version, 'venue_baseline.json'))
        try:
            with open(path) as f:
                self._data = json.load(f)
        except Exception as e:
            self._data = {}
            debug('Config: could not load %s: %s' % (path, e))
            return
        self._fill()

    # ------------------------------------------------------------ internal

    def _table(self, name, header, rows):
        t = self.ownerComp.op(name)
        t.clear()
        t.appendRow(header)
        for r in rows:
            # rows are either dicts from the JSON (pick the header's fields) or ready lists
            t.appendRow([r.get(h, '') for h in header] if isinstance(r, dict) else r)

    def _fill(self):
        d = self._data
        space = d.get('space') or {}
        leds = d.get('leds') or {}
        venue = [
            ['version', d.get('version', '')],
            ['hall', d.get('hall', '')],
            ['units', d.get('units', 'metres')],
            ['space_width', space.get('width', 0)],
            ['space_depth', space.get('depth', 0)],
            ['rig_height', d.get('rig_height', '')],
            ['coordinates', d.get('coordinates', '')],
        ]
        # every LED setting as led_<name> (booleans as 0/1), so new fields need no code change
        for k, v in leds.items():
            venue.append(['led_' + k, int(v) if isinstance(v, bool) else v])
        self._table('table_venue', ['key', 'value'], venue)
        self._table('table_surfaces', ['name', 'kind', 'x', 'y', 'w', 'h', 'output_w', 'output_h', 'projectors', 'layers'],
                    d.get('surfaces') or [])
        ks = [dict(k, size=k.get('size', 0.25)) for k in (d.get('keystones') or [])]   # default radius 0.25 m
        self._table('table_keystones', ['id', 'x', 'y', 'height', 'size', 'label'], ks)
        self._table('table_hanging', ['id', 'x', 'y', 'drop'], d.get('hanging_stones') or [])
        ta = d.get('tracked_area')
        self._table('table_tracked', ['x', 'y', 'w', 'h'], [ta] if ta else [])
