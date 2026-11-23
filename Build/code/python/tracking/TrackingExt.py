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

Every source gives "observations" (a source key + x, y in metres). This extension turns
them into people: a stable id per key, smoothed position (Smoothing, s), velocity from
the smoothed movement, and a short grace period (Lost Grace, s) so a person who drops
out for a moment keeps their id instead of popping.

Promoted: Tick() (called every frame), People (list of dicts), Reset().
"""

import math
import random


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
        else:
            obs = self._stub(dt, area)
        self._update(obs, dt)
        self._write()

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
