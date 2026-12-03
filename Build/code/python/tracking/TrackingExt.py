"""TrackingExt.py - /tracking/TrackingExt (extension on the tracking COMP, op.Tracking)

F1 overhead tracking. Whatever the source, it writes ONE table (docs/contracts.md):

  null_out_people   id, x, y, vx, vy, age
                    floor metres, velocity in m/s, age = seconds since first seen

Sources (custom par Source):
  stub    - random WALKERS that enter at the corridor edge of the tracked area, wander
            to a few spots inside it and walk back out (spawn / despawn), plus the MOUSE
            as one extra person (Mouse: off / while left button held / always).
  webcam  - camera -> Blob Track TOP (background subtraction against a captured empty
            frame) -> blob pixels mapped onto the tracked area (Flip X / Flip Y / Swap XY
            for however the camera is mounted). Non-Commercial TD tracks max 2 blobs.
  depth   - Kinect depth in METRES (Depth TOP par, e.g. a Render Select on a Freenect TOP
            with Depth Output = Meters) -> null_depth (160 x 120) -> depthblobs: pixels at
            least Height Threshold nearer than the captured empty room (Capture Background,
            saved to config/depth_background.npy) are grouped into blobs (no blob limit);
            blobs closer than Merge Distance are one person, and a blob only counts once
            it has lasted Confirm seconds (no flicker ghosts).
            Mount: overhead = straight down from the rig, centred on the tracked area:
                             each blob's sideways offset = (image pos - centre) x 2 x
                             tan(half field of view) x its measured depth, so a head at
                             3.3 m lands right above the feet (Flip / Swap for how the
                             camera is turned);
                   front   = image across -> x (with the camera's field of view), distance
                             from the camera -> depth into the tracked area: the camera stands
                             at the canvas looking out at the visitors, so Near -> the canvas
                             edge, Far -> the corridor edge (walking toward the camera = toward
                             the canvas; was reversed until 26 Nov). For testing at a desk.
                             Flip X mirrors left/right, Flip Y reverses the depth (Far ->
                             canvas edge); both = the camera turned 180 degrees (3 Dec).

Keyboard (any Source, for testing): keys in Keys (default q w e r) toggle a person standing at
one of evenly spread spots, Keyboard Distance m in front of the canvas edge.

Every source gives "observations" (a source key + x, y in metres). This extension turns
them into people: a stable id per key, smoothed position (Smoothing, s), velocity from
the smoothed movement, and a short grace period (Lost Grace, s) so a person who drops
out for a moment keeps their id instead of popping.

Promoted: Tick() (called every frame), People (list of dicts), Reset().
"""

import math
import os
import random

import numpy as np


class TrackingExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.rng = random.Random(7)
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        self.time = 0.0
        self.people = {}          # source key -> person dict
        self.next_id = 1
        self.walkers = []
        self._spawn_acc = 0.0
        self._dmatch = None
        self.depth_blobs = []
        self.kb_people = set()    # keyboard visitors standing (spot index)
        self.kb_prev = {}         # key channel -> last value (to catch presses)
        self.depth_cells = None
        self._bg_frames = None
        if not hasattr(self, 'depth_bg'):
            self.depth_bg = self._loadDepthBackground()
        self._write()

    @property
    def People(self):
        return [dict(p) for p in self.people.values()]

    def Tick(self):
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        self.time += dt
        area = self._area()
        src = p.Source.eval()
        if src == 'webcam':
            obs = self._webcam(area)
        elif src == 'depth':
            obs = self._depth(area)
        else:
            obs = self._stub(dt, area)
        if p.Keyboard.eval():                     # test visitors, on top of any source
            obs = obs + self._keyboard(area)
        self._update(obs, dt)
        self._write()
        if src == 'depth':
            m = self.ownerComp.op('script_depthmask')
            if m is not None:
                m.cook(force=True)

    # ------------------------------------------------------------ area

    def _area(self):
        """The tracked area from config (x, y, w, h in metres)."""
        t = op.Config.op('null_out_tracked')
        if t is not None and t.numRows > 1:
            r = t.row(1)
            return tuple(float(c.val) for c in r[:4])
        s = op.Config.Surface('main_canvas')
        return (s['x'], s['y'], s['w'], s['h'])

    # ------------------------------------------------------------ stub

    def _stub(self, dt, area):
        p = self.ownerComp.par
        ax, ay, aw, ah = area
        r = self.rng
        want = int(p.Walkers.eval())

        # keep about `want` walkers around: new ones arrive with a little random delay
        alive = [w for w in self.walkers if not w['gone']]
        if len(alive) < want:
            self._spawn_acc += dt * r.uniform(0.3, 1.0)
            if self._spawn_acc >= 1.0:
                self._spawn_acc = 0.0
                x = r.uniform(ax + 0.3, ax + aw - 0.3)
                self.walkers.append({'key': 'w%d' % r.randrange(10 ** 9), 'x': x, 'y': ay + ah,
                                     'target': None, 'stops': r.randint(1, 4), 'wait': 0.0,
                                     'speed': r.uniform(0.5, 1.2), 'leaving': False, 'gone': False})
        if len(alive) > want and alive:
            alive[0]['leaving'] = True

        obs = []
        for w in self.walkers:
            if w['gone']:
                continue
            if w['target'] is None:
                if w['leaving'] or w['stops'] <= 0:
                    w['leaving'] = True
                    w['target'] = (w['x'] + r.uniform(-0.5, 0.5), ay + ah + 0.3)   # out to the corridor
                else:
                    w['target'] = (r.uniform(ax + 0.3, ax + aw - 0.3), r.uniform(ay + 0.3, ay + ah - 0.3))
            if w['wait'] > 0.0:
                w['wait'] -= dt
            else:
                tx, ty = w['target']
                dx, dy = tx - w['x'], ty - w['y']
                d = math.hypot(dx, dy)
                step = w['speed'] * dt
                if d <= step:
                    w['x'], w['y'] = tx, ty
                    w['target'] = None
                    if w['leaving']:
                        w['gone'] = True
                        continue
                    w['stops'] -= 1
                    w['wait'] = r.uniform(0.5, 4.0)          # stand still for a moment
                else:
                    w['x'] += dx / d * step
                    w['y'] += dy / d * step
            if ay <= w['y'] <= ay + ah:                      # only tracked inside the area
                obs.append((w['key'], w['x'], w['y']))
        self.walkers = [w for w in self.walkers if not w['gone']]

        mode = p.Mouse.eval()
        m = self.ownerComp.op('null_mouse')
        if mode != 'off' and m is not None:
            held = m['lbutton'] is not None and m['lbutton'].eval() > 0.5
            if mode == 'always' or held:
                u = (m['tx'].eval() + 1.0) * 0.5            # mouse -1..1 across the screen -> 0..1
                v = (m['ty'].eval() + 1.0) * 0.5
                obs.append(('mouse', ax + u * aw, ay + (1.0 - v) * ah))
        return obs

    # ------------------------------------------------------------ keyboard

    def _keyboard(self, area):
        """Test visitors without a camera, on top of whatever Source is on: each key in Keys
        (keyboardin_people, default q w e r) toggles one person standing at a fixed spot,
        spread across the tracked area, Keyboard Distance m out from the canvas edge (the
        tracked area's y = start side). Only while TouchDesigner has keyboard focus."""
        ax, ay, aw, ah = area
        kb = self.ownerComp.op('keyboardin_people')
        if kb is None:
            return []
        chans = kb.chans()
        n = max(1, len(chans))
        for i, ch in enumerate(chans):
            v = ch.eval() > 0.5
            if v and not self.kb_prev.get(ch.name):
                self.kb_people ^= {i}
            self.kb_prev[ch.name] = v
        d = min(float(self.ownerComp.par.Keyboarddistance.eval()), ah)
        return [('key%d' % i, ax + (i + 0.5) / n * aw, ay + d) for i in sorted(self.kb_people) if i < n]

    # ------------------------------------------------------------ webcam

    def _webcam(self, area):
        """Blobs from info_blobs (pixels) mapped onto the tracked area."""
        p = self.ownerComp.par
        info = self.ownerComp.op('info_blobs')
        bt = self.ownerComp.op('blobtrack_people')
        if info is None or bt is None or info.numRows < 2:
            return []
        head = [c.val.lower() for c in info.row(0)]

        def col(*names):
            for n in names:
                if n in head:
                    return head.index(n)
            return -1
        ci, cx, cy = col('id'), col('u', 'x', 'tx'), col('v', 'y', 'ty')
        if ci < 0 or cx < 0 or cy < 0:
            return []
        W, H = max(bt.width, 1), max(bt.height, 1)
        ax, ay, aw, ah = area
        obs = []
        for r in info.rows()[1:]:
            try:
                u, v = float(r[cx].val), float(r[cy].val)
            except ValueError:
                continue
            if u > 1.5 or v > 1.5:                           # pixels -> 0..1
                u, v = u / W, v / H
            if p.Swapxy.eval():
                u, v = v, u
            if p.Flipx.eval():
                u = 1.0 - u
            if p.Flipy.eval():
                v = 1.0 - v
            obs.append(('b' + r[ci].val, ax + u * aw, ay + v * ah))
        return obs

    # ------------------------------------------------------------ depth (Kinect)

    BG_FRAMES = 30          # frames averaged (median) for the empty-room background

    def _bgPath(self):
        return os.path.join(project.folder, 'config', 'depth_background.npy')

    def _loadDepthBackground(self):
        try:
            return np.load(self._bgPath())
        except Exception:
            return None

    def CaptureDepthBackground(self):
        """Start capturing the empty room (BG_FRAMES frames, then saved to disk)."""
        self._bg_frames = []

    def ClearDepthBackground(self):
        self.depth_bg = None
        self._bg_frames = None
        try:
            os.remove(self._bgPath())
        except OSError:
            pass

    @property
    def DepthStatus(self):
        if self._bg_frames is not None:
            return 'capturing background %d/%d' % (len(self._bg_frames), self.BG_FRAMES)
        return 'background ok' if self.depth_bg is not None else 'no background: capture the empty room'

    def _depthFrame(self):
        """null_depth as metres, row 0 = TOP of the image (TD images are bottom-up)."""
        t = self.ownerComp.op('null_depth')
        if t is None:
            return None
        a = t.numpyArray(delayed=True)
        if a is None:
            return None
        return np.ascontiguousarray(np.flipud(a[..., 0]), dtype=np.float32)

    def _depth(self, area):
        p = self.ownerComp.par
        db = self.ownerComp.op('depthblobs').module
        d = self._depthFrame()
        if d is None:
            return []
        if self._bg_frames is not None:              # capturing the empty room
            self._bg_frames.append(d.copy())
            if len(self._bg_frames) >= self.BG_FRAMES:
                st = np.stack(self._bg_frames)
                st[st <= 0] = np.nan                 # ignore "no reading" when averaging
                with np.errstate(all='ignore'):
                    bg = np.nanmedian(st, axis=0)
                self.depth_bg = np.nan_to_num(bg, nan=0.0).astype(np.float32)
                self._bg_frames = None
                try:
                    np.save(self._bgPath(), self.depth_bg)
                except OSError:
                    pass
            return []
        blobs, fg, cells = db.find(d, self.depth_bg, float(p.Depthmin.eval()), float(p.Depthmax.eval()),
                                   float(p.Heightthresh.eval()), float(p.Minblobsize.eval()))
        self.depth_cells = cells
        ax, ay, aw, ah = area
        pts = []
        for b in blobs:
            u, v = b['u'], b['v']
            if p.Mount.eval() == 'front':
                if p.Dflipx.eval():
                    u = 1.0 - u
                half = math.tan(math.radians(float(p.Fov.eval()) * 0.5))
                lateral = (u - 0.5) * 2.0 * half * b['z']            # metres left/right of the camera axis
                near, far = float(p.Frontnear.eval()), float(p.Frontfar.eval())
                t = min(max((b['z'] - near) / max(far - near, 1e-3), 0.0), 1.0)
                if p.Dflipy.eval():                                  # 3 Dec: camera turned 180
                    t = 1.0 - t                                      # (Flip X + Flip Y): Far = canvas edge
                x, y = ax + aw * 0.5 + lateral, ay + ah * t          # near = canvas edge (26 Nov)
            else:
                # perspective-correct: the blob is at depth z, straight above its feet
                hx = math.tan(math.radians(float(p.Fov.eval()) * 0.5))
                hy = math.tan(math.radians(float(p.Vfov.eval()) * 0.5))
                lx = (u - 0.5) * 2.0 * hx * b['z']                   # metres right of the camera axis
                ly = (v - 0.5) * 2.0 * hy * b['z']                   # metres "down" the image
                if p.Dswapxy.eval():
                    lx, ly = ly, lx
                if p.Dflipx.eval():
                    lx = -lx
                if p.Dflipy.eval():
                    ly = -ly
                x, y = ax + aw * 0.5 + lx, ay + ah * 0.5 + ly
            pts.append((min(max(x, ax), ax + aw), min(max(y, ay), ay + ah)))
        # one person split into several blobs -> merge them (floor distance), then give stable
        # keys; a blob only becomes a person once it has lasted Confirm seconds
        items = db.merge([dict(b, x=x, y=y) for b, (x, y) in zip(blobs, pts)], float(p.Mergedist.eval()))
        if self._dmatch is None:
            self._dmatch = db.Matcher()
        keys = self._dmatch.match([(b['x'], b['y']) for b in items], float(p.Matchdist.eval()),
                                  self.time, float(p.Lostgrace.eval()))
        confirm = float(p.Confirm.eval())
        self.depth_blobs = [dict(b, key=k, confirmed=self._dmatch.confirmed(k, self.time, confirm))
                            for b, k in zip(items, keys)]
        return [(b['key'], b['x'], b['y']) for b in self.depth_blobs if b['confirmed']]

    def OnCookDepthMask(self, scriptOp):
        """script_depthmask: what the depth tracker sees. Grey = person cells, white dots =
        blob centres; red tint while there is no background yet."""
        c = self.depth_cells
        if c is None:
            img = np.zeros((60, 80, 4), np.float32)
        else:
            H, W = c.shape
            img = np.zeros((H, W, 4), np.float32)
            img[..., :3] = c[..., None] * 0.6
            for b in self.depth_blobs:                 # white = person, grey = not confirmed yet
                r, cc = int(b['v'] * H), int(b['u'] * W)
                img[max(r - 1, 0):r + 2, max(cc - 1, 0):cc + 2, :3] = 1.0 if b['confirmed'] else 0.35
            if self.depth_bg is None:
                img[..., 0] += 0.15
        img[..., 3] = 1.0
        scriptOp.copyNumpyArray(np.ascontiguousarray(np.flipud(img), dtype=np.float32))

    # ------------------------------------------------------------ people

    def _update(self, obs, dt):
        p = self.ownerComp.par
        tau = max(float(p.Smoothing.eval()), 1e-3)
        k = 1.0 - math.exp(-dt / tau)
        grace = float(p.Lostgrace.eval())
        seen = set()
        for key, x, y in obs:
            seen.add(key)
            q = self.people.get(key)
            if q is None:
                self.people[key] = {'id': self.next_id, 'x': x, 'y': y, 'vx': 0.0, 'vy': 0.0,
                                    'born': self.time, 'seen': self.time}
                self.next_id += 1
                continue
            nx, ny = q['x'] + (x - q['x']) * k, q['y'] + (y - q['y']) * k
            vx, vy = (nx - q['x']) / dt, (ny - q['y']) / dt
            q['vx'] += (vx - q['vx']) * k
            q['vy'] += (vy - q['vy']) * k
            q['x'], q['y'], q['seen'] = nx, ny, self.time
        for key in [k2 for k2, q in self.people.items() if k2 not in seen and self.time - q['seen'] > grace]:
            del self.people[key]

    def _write(self):
        t = self.ownerComp.op('table_people')
        if t is None:
            return
        t.clear()
        t.appendRow(['id', 'x', 'y', 'vx', 'vy', 'age'])
        for q in sorted(self.people.values(), key=lambda q: q['id']):
            t.appendRow([q['id'], round(q['x'], 3), round(q['y'], 3), round(q['vx'], 3),
                         round(q['vy'], 3), round(self.time - q['born'], 2)])
