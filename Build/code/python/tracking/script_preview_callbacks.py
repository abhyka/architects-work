"""script_preview_callbacks.py - /tracking/script_preview_callbacks (Script TOP)

TOP-DOWN PREVIEW of the floor, to see tracking work at a glance (debug only; it only
cooks while something looks at it). Drawn to scale from the config, in floor metres:

  back wall at the TOP, corridor at the BOTTOM (y = depth grows downward)
  main canvas  - dark blue tint      tracked area - dark grey tint      1 m grid dots
  keystones    - small squares (white and bigger while touched, from op.Touch)
  hanging stones - rings
  people       - white dot (0.5 m, about a body from above), a line showing where they
                 are heading (velocity x 1 s), and a fading trail of the last few seconds

Pixels per metre: PX_PER_M. Everything else comes from op.Config and op.Tracking.
"""

import numpy as np

PX_PER_M = 60
TRAIL_SECONDS = 3.0

_trails = {}          # person id -> list of (x, y)
_bg_cache = None      # (venue key, (image, mx, my, W, H)) - redrawn only when the venue changes


def onSetupParameters(scriptOp):
    return


def _background(cfg):
    """The fixed part of the map (zones, grid, keystones, hanging stones), drawn once and
    cached until the venue changes. Returns (image, mx, my, W, H)."""
    global _bg_cache
    tabs = [cfg.op(n) for n in ('null_out_venue', 'null_out_surfaces', 'null_out_keystones',
                                'null_out_hanging', 'null_out_tracked')]
    key = tuple(t.text for t in tabs)
    if _bg_cache is not None and _bg_cache[0] == key:
        return _bg_cache[1]
    venue, surf, keys, hang, tr = tabs
    try:
        W_m = float(venue['space_width', 1].val)
        D_m = float(venue['space_depth', 1].val)
    except Exception:
        W_m, D_m = 7.0, 10.0
    W, H = int(W_m * PX_PER_M), int(D_m * PX_PER_M)
    img = np.zeros((H, W, 4), np.float32)
    img[..., :3] = 0.04
    img[..., 3] = 1.0
    yy, xx = np.mgrid[0:H, 0:W]
    mx = (xx + 0.5) / PX_PER_M                       # metres across
    my = (yy + 0.5) / PX_PER_M                       # metres deep (top row = back wall)

    def rect(x, y, w, h, col, edge):
        inside = (mx >= x) & (mx <= x + w) & (my >= y) & (my <= y + h)
        img[inside, :3] = col
        b = 1.5 / PX_PER_M
        border = inside & ((mx < x + b) | (mx > x + w - b) | (my < y + b) | (my > y + h - b))
        img[border, :3] = edge

    names = [r[0].val for r in surf.rows()[1:]]
    for r in surf.rows()[1:]:
        x, y, w, h = (float(r[i].val) for i in range(2, 6))
        if r[0].val == 'tracked_area':
            rect(x, y, w, h, (0.09, 0.09, 0.10), (0.35, 0.35, 0.38))
        else:
            rect(x, y, w, h, (0.05, 0.07, 0.14), (0.20, 0.35, 0.75))
    if tr.numRows > 1 and 'tracked_area' not in names:
        x, y, w, h = (float(tr[1, i].val) for i in range(4))
        rect(x, y, w, h, (0.09, 0.09, 0.10), (0.35, 0.35, 0.38))

    grid = (np.abs(mx - np.round(mx)) < 1.0 / PX_PER_M) & (np.abs(my - np.round(my)) < 1.0 / PX_PER_M)
    img[grid, :3] = np.maximum(img[grid, :3], 0.30)
    for r in hang.rows()[1:]:
        d = np.hypot(mx - float(r[1].val), my - float(r[2].val))
        img[np.abs(d - 0.20) <= 0.025, :3] = (0.45, 0.55, 0.80)
    for r in keys.rows()[1:]:
        x, y = float(r[1].val), float(r[2].val)
        img[(np.abs(mx - x) <= 0.18) & (np.abs(my - y) <= 0.18), :3] = (0.30, 0.55, 1.00)

    _bg_cache = (key, (img, mx, my, W, H))
    return _bg_cache[1]


def onCook(scriptOp):
    base, mx, my, W, H = _background(op.Config)
    img = base.copy()                                # per frame: only the people are drawn

    def disc(x, y, rad, col):
        # only touch the small square of pixels around the dot
        reach = rad + 2.0 / PX_PER_M
        c0, c1 = max(int((x - reach) * PX_PER_M), 0), min(int((x + reach) * PX_PER_M) + 1, W)
        r0, r1 = max(int((y - reach) * PX_PER_M), 0), min(int((y + reach) * PX_PER_M) + 1, H)
        if c0 >= c1 or r0 >= r1:
            return
        m = np.hypot(mx[r0:r1, c0:c1] - x, my[r0:r1, c0:c1] - y) <= rad
        img[r0:r1, c0:c1, :3][m] = col

    # touched keystones (F3) light up white, a bit bigger than the blue square
    touch = op.Touch.op('null_out_touch') if op.Touch is not None else None
    if touch is not None and touch.numRows > 1:
        on = {r[0].val for r in touch.rows()[1:] if r[1].val == '1'}
        for r in op.Config.op('null_out_keystones').rows()[1:]:
            if r[0].val in on:
                x, y = float(r[1].val), float(r[2].val)
                c0, c1 = max(int((x - 0.26) * PX_PER_M), 0), min(int((x + 0.26) * PX_PER_M) + 1, W)
                r0, r1 = max(int((y - 0.26) * PX_PER_M), 0), min(int((y + 0.26) * PX_PER_M) + 1, H)
                img[r0:r1, c0:c1, :3] = (1.0, 1.0, 1.0)

    # people: trail, heading line, body
    rows = op.Tracking.op('null_out_people').rows()[1:]
    now_ids = set()
    for r in rows:
        pid = r[0].val
        now_ids.add(pid)
        t = _trails.setdefault(pid, [])
        t.append((float(r[1].val), float(r[2].val)))
        del t[:-int(TRAIL_SECONDS * 60)]
    for pid in list(_trails):
        if pid not in now_ids:
            del _trails[pid]
    for t in _trails.values():
        n = len(t)
        for i in range(0, n, 6):
            a = 0.15 + 0.35 * i / max(n, 1)
            disc(t[i][0], t[i][1], 0.03, (a, a, a))
    for r in rows:
        x, y, vx, vy = (float(r[i].val) for i in range(1, 5))
        for s in np.linspace(0.0, 1.0, 12):            # heading: where they'll be in ~1 s
            disc(x + vx * s, y + vy * s, 0.035, (0.55, 0.75, 1.0))
        disc(x, y, 0.25, (0.95, 0.95, 0.95))

    # TD row 0 = bottom. flipud() only makes a reversed VIEW; copyNumpyArray reads raw
    # memory and needs one plain contiguous block, or TouchDesigner can crash.
    scriptOp.copyNumpyArray(np.ascontiguousarray(np.flipud(img), dtype=np.float32))
    return
