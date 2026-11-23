"""algo_reactive.py - /growth/algo_reactive

REACTIVE growth: the idle network of algo_colonize (dense core + explorers reaching for
the edges, always alive) PLUS growth that follows the keystone connections of F4.

GrowthExt hands over the connections every frame (set_links), already in growth metres:
  key (a, b, kind), A, B (stone positions), kind = pair | reach | visit, strength 0..1.
  visit = a VISITOR branch: from the canvas edge in front of a tracked person toward the
  core; grows like a reach and FUSES into the idle network when it gets there.

Each connection is a CORRIDOR: a gently bent path from stone A to stone B.
  - A root node is planted on the stone(s) it grows from (pair: both, reach: A only).
  - Food is laid along the corridor ONLY UP TO the current strength:
      reach: from A up to strength x length
      pair : from A and from B, each up to strength / 2 (they meet in the middle at 1)
    so the branches grow exactly as far as the connection data says.
  - Corridor food only calls nodes of its own corridor (and idle food only idle nodes),
    so the idle core can't eat a connection, and a connection can't wander into the core.
  - A pair whose two fronts meet FUSES (drawn as a joint). Each side tends to eat the other's
    last food near the middle, so at full strength the two closest nodes are joined if they
    are within JOIN_GAP.
  - FRONDS (feathery look): behind the growing front, short lines of food lean forward off
    both sides of the corridor (like the barbs of a feather), some with tiny sub-fronds, so
    side branches sprout all along it. Frond food belongs to its corridor and carries the
    corridor fraction of its base, so release / retraction treat it like the rest.
    frond_density (0 = none) and frond_len scale them (growth COMP, Frond Density / Length).
  - When strength drops (release), food past it is removed and nodes past it are pulled
    back leaf by leaf from the tips (Retract Rate), i.e. the growth reverses. When the
    connection is gone, its branch retracts all the way into the stone.
  - Corridors grow faster than the idle network: branch_speed x (extra corridor-only
    iterations), so touches and visitors answer quickly while the core stays calm.
Coordinates: growth metres, origin bottom-left of the canvas, y up (see network.py).
The growth area reaches BELOW the canvas down to ymin (< 0 = into the tracked area in front
of it), so visitor branches can start at people's feet; the idle network stays on the canvas.
"""

import math
import random
import zlib

import numpy as np

from algo_colonize import Algo as Colonize


class Algo(Colonize):

    CORRIDOR_SPACING = 0.08      # metres between food points along a corridor
    CORRIDOR_SCATTER = (0.015, 0.09)   # sideways scatter: near the stone .. at the far end
    CORRIDOR_BEND = 0.10         # how much a corridor curves (share of its length)
    CORRIDOR_LIFE = 60.0         # corridor food lives long; it is removed on release instead
    FUSE_R = 0.10                # a pair's two fronts this close fuse
    PAIR_OVERLAP = 0.04          # pair halves reach this share of the length past the middle
    JOIN_GAP = 0.30              # full-strength pair: join the two closest nodes if within this, m
    RETRACT = 300.0              # corridor leaves pulled back per second on release
    MARGIN = 0.03                # corridor-fraction slack before a node counts as "too far"
    FROND_SPACING = 0.07         # a frond every ~this many metres along a corridor (x 1 / density)
    FROND_FILL = 0.8             # chance a frond is there on each side
    FROND_LEN = (0.08, 0.26)     # frond length, m (x frond_len)
    FROND_LEAN = (0.45, 0.95)    # lean forward from square-off, rad (~25..55 deg): feather barbs
    FROND_STEP = 0.035           # food spacing along a frond, m
    FROND_START = 0.08           # first frond food this far from the trunk (beyond its KILL reach)
    FROND_LAG = 0.25             # fronds are laid this far behind the front, m (the trunk leads)
    SUBFROND_P = 0.3             # chance per frond food point of a tiny sub-frond pair
    CORR_INFLUENCE = 0.2         # corridor food calls nodes only this close, m (idle: INFLUENCE)
    CORR_ACTIVE = 4.0            # ...and only young nodes (s, sim time) or branch tips: keeps it cheap
    SUBFROND_LEN = (0.03, 0.07)

    CORRIDOR_BUDGET = 3000       # extra nodes for corridors (fronds), on top of Max Nodes for the idle network

    def __init__(self, width, height, max_nodes, seed):
        # Max Nodes stays the IDLE network's budget (same idle look as colonize); corridors
        # get their own CORRIDOR_BUDGET on top, so feathery connections don't starve the core
        self.idle_max = int(max_nodes)
        max_nodes = self.idle_max + self.CORRIDOR_BUDGET
        cap = int(max_nodes) + 512
        self.tag = np.full(cap, -1, np.int32)        # corridor index per node (-1 = idle network)
        self.side = np.zeros(cap, np.int8)           # 0 grew from A, 1 grew from B
        self.food_tag = np.zeros(0, np.int32)
        self.food_t = np.zeros(0, np.float32)        # corridor fraction 0 (A) .. 1 (B) of each food point
        self.corr = {}                               # idx -> corridor dict
        self.by_key = {}                             # (a, b, kind) -> idx
        self._next_corr = 0
        self._corr_retract_acc = 0.0
        self._corr_iter_acc = 0.0
        self.ymin = 0.0                              # growth area bottom (GrowthExt: -tracked depth)
        self.branch_speed = 1.0                      # corridor growth speed x the idle speed
        super().__init__(width, height, max_nodes, seed)

    # ------------------------------------------------------------------ input

    def set_links(self, links):
        """links: list of dicts key, A, B, kind, strength (growth metres)."""
        seen = set()
        for l in links:
            key = tuple(l['key'])
            idx = self.by_key.get(key)
            if idx is None:
                idx = self._new_corridor(key, l)
            c = self.corr[idx]
            c['A'], c['B'] = np.array(l['A'], np.float32), np.array(l['B'], np.float32)
            c['strength'] = float(l['strength'])
            c['active'] = True
            seen.add(idx)
        for idx, c in self.corr.items():
            if idx not in seen:
                c['active'] = False
                c['strength'] = -1.0                 # gone: retract everything, root included

    def _new_corridor(self, key, l):
        idx = self._next_corr
        self._next_corr += 1
        rnd = random.Random(zlib.crc32('|'.join(key).encode()))   # same pair -> same curve every time
        self.corr[idx] = {'key': key, 'kind': l['kind'], 'A': np.array(l['A'], np.float32),
                          'B': np.array(l['B'], np.float32), 'strength': 0.0, 'active': True,
                          'bend': rnd.uniform(-1.0, 1.0) * self.CORRIDOR_BEND,
                          'laid': [0.0, 1.0], 'frond': [0.0, 1.0], 'rooted': [False, False], 'joined': False,
                          'seed': rnd.randrange(1 << 30)}
        self.by_key[key] = idx
        return idx

    # ------------------------------------------------------------------ corridors

    def caps(self, c):
        """How far each side may reach, as corridor fractions: (A side up to, B side down to)."""
        s = c['strength']
        if c['kind'] == 'pair':
            # each half reaches a little past the middle (PAIR_OVERLAP at full strength), so the
            # two fronts really meet and fuse instead of stopping a food point short
            h = s * (0.5 + self.PAIR_OVERLAP)
            return h, 1.0 - h
        return s, 2.0                                # reach: only from A; B side never grows

    def path(self, c, t):
        """Point(s) on the corridor at fraction t (numpy ok)."""
        A, B = c['A'], c['B']
        AB = B - A
        L = float(np.hypot(AB[0], AB[1])) or 1e-6
        n = np.array((-AB[1], AB[0]), np.float32) / L
        t = np.asarray(t, np.float32)
        off = c['bend'] * L * 4.0 * t * (1.0 - t)
        return A[None, :] + AB[None, :] * t[:, None] + n[None, :] * off[:, None]

    def frac(self, c, pts):
        """Corridor fraction of points (projection on the straight A-B line)."""
        A, B = c['A'], c['B']
        AB = B - A
        return ((pts - A[None, :]) @ AB) / max(float(AB @ AB), 1e-9)

    def update_corridors(self):
        for idx, c in list(self.corr.items()):
            capA, capB = self.caps(c)
            L = float(np.hypot(*(c['B'] - c['A']))) or 1e-6
            step = self.CORRIDOR_SPACING / L
            if c['strength'] > 0.0:
                # plant roots on the stone(s) this connection grows from
                for s, P in ((0, c['A']), (1, c['B'])):
                    if s == 1 and c['kind'] != 'pair':
                        continue
                    if not c['rooted'][s]:
                        i = self.add_node((float(P[0]), float(P[1])))
                        if i >= 0:
                            self.tag[i], self.side[i] = idx, s
                            c['rooted'][s] = True
                # lay new food from where we got to, up to the cap
                ts = []
                while c['laid'][0] + step <= capA:
                    c['laid'][0] += step
                    ts.append((c['laid'][0], 0))
                if c['kind'] == 'pair':
                    while c['laid'][1] - step >= capB:
                        c['laid'][1] -= step
                        ts.append((c['laid'][1], 1))
                if ts:
                    t = np.array([x[0] for x in ts], np.float32)
                    pts = self.path(c, t)
                    # scatter grows away from the stone it grows from
                    dist = np.where(np.array([x[1] for x in ts]) == 0, t, 1.0 - t)
                    w = self.CORRIDOR_SCATTER[0] + (self.CORRIDOR_SCATTER[1] - self.CORRIDOR_SCATTER[0]) * dist
                    AB = c['B'] - c['A']
                    nrm = np.array((-AB[1], AB[0]), np.float32) / L
                    jit = np.array([self.rng.uniform(-1.0, 1.0) for _ in ts], np.float32) * w
                    pts = pts + nrm[None, :] * jit[:, None]
                    self.add_food(pts, self.CORRIDOR_LIFE, tag=idx, t=t)
                self._lay_fronds(idx, c, capA, capB, L)
            # a pair at full strength whose fronts stopped just short of each other (each side
            # eats the other's last food near the middle) gets its closest two nodes joined
            if c['kind'] == 'pair' and c['active'] and not c['joined'] and c['strength'] >= 0.98:
                self._close_gap(idx, c)
            # release: forget laid food beyond the caps
            c['laid'][0] = min(c['laid'][0], max(capA, 0.0))
            c['laid'][1] = max(c['laid'][1], min(capB, 1.0))
            c['frond'][0] = min(c['frond'][0], max(capA, 0.0))
            c['frond'][1] = max(c['frond'][1], min(capB, 1.0))
            if len(self.food):
                mine = self.food_tag == idx
                beyond = mine & ((self.food_t > capA + 1e-4) & (self.food_t < capB - 1e-4))
                if beyond.any():
                    keep = ~beyond
                    self.food, self.food_die = self.food[keep], self.food_die[keep]
                    self.food_tag, self.food_t = self.food_tag[keep], self.food_t[keep]
            # a gone corridor with no nodes left is finished
            if not c['active']:
                ids = self.alive_ids()
                if not (self.tag[ids] == idx).any():
                    del self.corr[idx]
                    del self.by_key[c['key']]
                    if len(self.food):
                        keep = self.food_tag != idx
                        self.food, self.food_die = self.food[keep], self.food_die[keep]
                        self.food_tag, self.food_t = self.food_tag[keep], self.food_t[keep]

    def _lay_fronds(self, idx, c, capA, capB, L):
        """Feather barbs behind the front(s), each side of the corridor."""
        dens = float(getattr(self, 'frond_density', 1.0))
        if dens <= 0.0:
            return
        lag = self.FROND_LAG / L
        base_step = self.FROND_SPACING / (L * dens)
        r = self.rng
        pts, ts = [], []
        for s in (0, 1):
            if s == 1 and c['kind'] != 'pair':
                continue
            while True:
                step = base_step * r.uniform(0.6, 1.4)
                if s == 0:
                    nxt = c['frond'][0] + step
                    if nxt > capA - lag:
                        break
                    c['frond'][0] = nxt
                else:
                    nxt = c['frond'][1] - step
                    if nxt < capB + lag:
                        break
                    c['frond'][1] = nxt
                self._frond_at(c, nxt, s, pts, ts)
        if pts:
            self.add_food(pts, self.CORRIDOR_LIFE, tag=idx, t=np.array(ts, np.float32))

    def _frond_at(self, c, t, s, pts, ts):
        r = self.rng
        P = self.path(c, [t])[0]
        Q = self.path(c, [min(t + 0.01, 1.0)])[0] - self.path(c, [max(t - 0.01, 0.0)])[0]
        ql = float(np.hypot(Q[0], Q[1])) or 1e-6
        fwd = Q / ql if s == 0 else -Q / ql                  # the way this side grows
        perp = np.array((-fwd[1], fwd[0]), np.float32)
        scale = float(getattr(self, 'frond_len', 1.0))
        for sign in (-1.0, 1.0):
            if r.random() > self.FROND_FILL:
                continue
            lean = r.uniform(*self.FROND_LEAN)
            u = perp * sign * math.cos(lean) + fwd * math.sin(lean)   # leaning forward: a barb
            length = r.uniform(*self.FROND_LEN) * scale
            k = self.FROND_START
            while k <= self.FROND_START + length:
                j = r.gauss(0.0, 0.008)
                f = P + u * k + np.array((-u[1], u[0]), np.float32) * j
                pts.append((float(f[0]), float(f[1])))
                ts.append(t)
                if r.random() < self.SUBFROND_P:
                    for s2 in (-1.0, 1.0):
                        a2 = math.atan2(u[1], u[0]) + s2 * r.uniform(0.6, 1.1)
                        l2 = r.uniform(*self.SUBFROND_LEN) * scale
                        pts.append((float(f[0] + math.cos(a2) * l2), float(f[1] + math.sin(a2) * l2)))
                        ts.append(t)
                k += self.FROND_STEP

    def retract_corridors(self, dt):
        """Pull back corridor nodes that are past their connection's strength, tips first."""
        self._corr_retract_acc += self.RETRACT * dt
        n = int(self._corr_retract_acc)
        if n <= 0:
            return
        self._corr_retract_acc -= n
        ids = self.alive_ids()
        ids = ids[self.tag[ids] >= 0]
        if len(ids) == 0:
            return
        too_far = np.zeros(len(ids), bool)
        for idx, c in self.corr.items():
            m = self.tag[ids] == idx
            if not m.any():
                continue
            if c['strength'] < 0.0:                      # connection gone: everything goes
                too_far[m] = True
                continue
            capA, capB = self.caps(c)
            t = self.frac(c, self.pos[ids[m]])
            sd = self.side[ids[m]]
            far = np.where(sd == 0, t > capA + self.MARGIN, t < capB - self.MARGIN)
            if c['strength'] <= 0.0:
                far[:] = True
            too_far[np.nonzero(m)[0][far]] = True
        far_ids = ids[too_far]
        # peel from the tips inward: removing a leaf can expose its parent as the next leaf,
        # so keep peeling (several passes) until this step's budget n is used
        for _ in range(16):
            if n <= 0 or len(far_ids) == 0:
                break
            far_ids = far_ids[self.alive[far_ids]]
            cand = far_ids[self.nchild[far_ids] == 0]
            if len(cand) == 0:
                break
            # furthest-out leaves first (youngest = furthest along)
            for i in cand[np.argsort(-self.birth[cand])][:n]:
                i = int(i)
                c = self.corr.get(int(self.tag[i]))
                if self.parent[i] < 0 and c is not None:
                    c['rooted'][int(self.side[i])] = False   # the root itself went: replant on regrowth
                if self.remove_leaf(i):
                    n -= 1
        # a pair that pulled apart may join again later
        for c in self.corr.values():
            if c['kind'] == 'pair' and c['strength'] < 0.98:
                c['joined'] = False

    # ------------------------------------------------------------------ food (tagged)

    def add_food(self, pts, life, tag=-1, t=None):
        pts = np.asarray(pts, np.float32).reshape(-1, 2)
        pts[:, 0] = np.clip(pts[:, 0], 0.05, self.width - 0.05)
        pts[:, 1] = np.clip(pts[:, 1], self.ymin + 0.05, self.height - 0.05)
        n = len(pts)
        tt = np.zeros(n, np.float32) if t is None else np.asarray(t, np.float32)
        self.food = np.concatenate([self.food, pts])
        self.food_die = np.concatenate([self.food_die, np.full(n, self.time + life)])
        self.food_tag = np.concatenate([self.food_tag, np.full(n, tag, np.int32)])
        self.food_t = np.concatenate([self.food_t, tt])
        # over budget: drop the oldest IDLE food first, never corridor food
        extra = len(self.food) - self.MAX_FOOD
        if extra > 0:
            idle = np.nonzero(self.food_tag < 0)[0][:extra]
            keep = np.ones(len(self.food), bool)
            keep[idle] = False
            self.food, self.food_die = self.food[keep], self.food_die[keep]
            self.food_tag, self.food_t = self.food_tag[keep], self.food_t[keep]

    # ------------------------------------------------------------------ lifecycle

    def step(self, dt):
        self.time += dt
        self.update_corridors()
        self.grow(dt)
        self.die_back(dt)
        self.retract_corridors(dt)

    def grow(self, dt):
        # idle food: core + explorer trails (as algo_colonize)
        self._core_acc += dt * self.CORE_FOOD_RATE
        n = int(self._core_acc)
        if n:
            self._core_acc -= n
            if self.core_node_count() < self.idle_max * self.CORE_SHARE:
                self.add_food([self.core_point() for _ in range(n)], self.CORE_FOOD_LIFE)
        self._explore_acc += dt * self.explore
        while self._explore_acc >= 1.0:
            self._explore_acc -= 1.0
            self.lay_trail()
        keep = self.food_die > self.time
        self.food, self.food_die = self.food[keep], self.food_die[keep]
        self.food_tag, self.food_t = self.food_tag[keep], self.food_t[keep]
        if (self.tag[self.alive_ids()] < 0).sum() == 0:          # never let the idle network vanish
            for _ in range(self.START_ROOTS):
                self.new_root()
        self._iter_acc += dt * self.SPEED / self.SEG_LEN
        while self._iter_acc >= 1.0:
            self._iter_acc -= 1.0
            self.iterate()
        # corridors grow faster: extra iterations that only move corridor fronts
        if self.corr:
            self._corr_iter_acc += dt * self.SPEED * max(self.branch_speed - 1.0, 0.0) / self.SEG_LEN
            n = 0
            while self._corr_iter_acc >= 1.0 and n < 24:
                self._corr_iter_acc -= 1.0
                n += 1
                self.iterate(corridors_only=True)
            if n >= 24:
                self._corr_iter_acc = 0.0
        else:
            self._corr_iter_acc = 0.0
        self.tips = {k: {'n': i} for k, i in enumerate(getattr(self, '_last_grown', []))}

    def lay_trail(self):
        # algo_colonize.lay_trail calls add_food(pts, life): untagged = idle food
        super().lay_trail()

    def die_back(self, dt):
        """Idle die-back (lifespan, idle budget) only for the idle network; corridors retract
        by strength instead. Corridor nodes are hidden from it for the call."""
        corridor = (self.tag >= 0) & self.alive
        n_corr = int(corridor.sum())
        max_saved = self.max_nodes
        self.alive[corridor] = False
        self.count -= n_corr
        self.max_nodes = self.idle_max
        try:
            super().die_back(dt)
        finally:
            self.alive[corridor] = True
            self.count += n_corr
            self.max_nodes = max_saved

    def core_node_count(self):
        """Idle nodes inside the core oval (corridors passing through don't count)."""
        ids = self.alive_ids()
        ids = ids[self.tag[ids] < 0]
        if len(ids) == 0:
            return 0
        p = self.pos[ids]
        return int((np.hypot((p[:, 0] - self.cx) / self.hx, (p[:, 1] - self.cy) / self.hy) < self.core_r).sum())

    def remove_leaf(self, i):
        ok = super().remove_leaf(i)
        if ok:
            self.tag[i] = -1
            self.side[i] = 0
        return ok

    # ------------------------------------------------------------------ growth

    def inside(self, p, margin=0.0):
        """The canvas plus the strip below it (down to ymin) where visitor branches start."""
        return margin <= p[0] <= self.width - margin and self.ymin + margin <= p[1] <= self.height - margin

    def iterate(self, corridors_only=False):
        if not corridors_only:
            self._last_grown = []
        ids = self.alive_ids()
        if corridors_only:
            ids = ids[self.tag[ids] >= 0]            # extra passes only move corridor fronts
        if len(ids) == 0 or len(self.food) == 0:
            return
        nodes = self.pos[ids]
        ntag = self.tag[ids]
        pull = np.zeros((len(ids), 2), np.float32)
        eaten = np.zeros(len(self.food), bool)
        # each group of food only calls nodes of the same group (idle = -1, corridor = idx)
        young_or_tip = (self.time - self.birth[ids] < self.CORR_ACTIVE) | (self.nchild[ids] == 0)
        for g in np.unique(self.food_tag):
            if corridors_only and g < 0:
                continue
            fi = np.nonzero(self.food_tag == g)[0]
            if g < 0:
                ni = np.nonzero(ntag == g)[0]
                infl = self.INFLUENCE
            else:
                ni = np.nonzero((ntag == g) & young_or_tip)[0]
                infl = self.CORR_INFLUENCE
            if len(ni) == 0:
                continue
            diff = nodes[ni][None, :, :] - self.food[fi][:, None, :]
            d2 = np.einsum('fnk,fnk->fn', diff, diff)
            near = np.argmin(d2, axis=1)
            nd2 = d2[np.arange(len(fi)), near]
            e = nd2 < self.KILL * self.KILL
            eaten[fi[e]] = True
            call = (~e) & (nd2 < infl * infl)
            if call.any():
                f = fi[call]
                k = ni[near[call]]
                v = self.food[f] - nodes[k]
                v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
                np.add.at(pull, k, v)
        keep = ~eaten
        self.food, self.food_die = self.food[keep], self.food_die[keep]
        self.food_tag, self.food_t = self.food_tag[keep], self.food_t[keep]

        r = self.rng
        for k in np.nonzero(np.any(pull != 0, axis=1))[0]:
            v = pull[k]
            ln = float(np.hypot(v[0], v[1]))
            if ln < 1e-4:
                continue
            v = v / ln
            i = int(ids[k])
            par = self.parent[i]
            if par >= 0:
                prev = nodes[k] - self.pos[par]
                pl = float(np.hypot(prev[0], prev[1]))
                if pl > 1e-6:
                    v = (1.0 - self.MOMENTUM) * v + self.MOMENTUM * prev / pl
            a = math.atan2(v[1], v[0]) + r.uniform(-self.JITTER, self.JITTER)
            p = nodes[k] + self.SEG_LEN * np.array((math.cos(a), math.sin(a)), np.float32)
            if not self.inside(p, 0.02):
                continue
            g = int(self.tag[i])
            # don't stack on a node of the same group (corridors may cross the core freely)
            if any(int(self.tag[j]) == g for j in self.near(p, self.SEG_LEN * 0.5)):
                continue
            new = self.add_node(p, i)
            if new < 0:
                continue
            self.tag[new], self.side[new] = g, self.side[i]
            self._last_grown.append(new)
            if g >= 0:
                self._try_join(new, g)

    def _try_join(self, new, g):
        c = self.corr.get(g)
        if c is None or c['joined']:
            return
        if c['kind'] == 'visit':
            # a visitor branch that reaches the living network joins it
            for j in self.near(self.pos[new], self.FUSE_R):
                if int(self.tag[j]) < 0:
                    self.fuse(new, j)
                    c['joined'] = True
                    return
            return
        if c['kind'] != 'pair':
            return
        for j in self.near(self.pos[new], self.FUSE_R):
            if int(self.tag[j]) == g and self.side[j] != self.side[new]:
                self.fuse(new, j)
                c['joined'] = True
                return

    def _close_gap(self, idx, c):
        ids = self.alive_ids()
        m = ids[self.tag[ids] == idx]
        a, b = m[self.side[m] == 0], m[self.side[m] == 1]
        if len(a) == 0 or len(b) == 0:
            return
        d = np.linalg.norm(self.pos[a][:, None, :] - self.pos[b][None, :, :], axis=2)
        k = int(np.argmin(d))
        i, j = divmod(k, len(b))
        if d[i, j] <= self.JOIN_GAP:
            self.fuse(int(a[i]), int(b[j]))
            c['joined'] = True

    def stats(self):
        s = super().stats()
        ids = self.alive_ids()
        s['corridor_nodes'] = int((self.tag[ids] >= 0).sum())
        s['corridors'] = {'%s-%s %s' % c['key']: (round(c['strength'], 2), c['joined'])
                          for c in self.corr.values()}
        return s
