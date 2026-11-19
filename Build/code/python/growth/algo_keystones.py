"""algo_keystones.py - /growth/algo_keystones

EXPERIMENT: four keystones as food sources, connected by a feathery network
(reference: dense, hierarchical mycelium - thick veins, fern-like fronds along them,
fine wandering rootlets at the edges).

Still space colonization (see algo_colonize), but with the food placed on purpose:
  - KEYSTONES: four food sources (canvas-relative positions). Each is a root that
    grows outward, with a dense halo of food around it.
  - CORRIDORS: curved bands of food between neighbouring keystones. Branches from
    both ends grow along them toward each other and FUSE where they meet - that is
    the connection between two keystones.
  - FRONDS: food scattered to both sides of each corridor, so the veins sprout short
    side branches all along their length (the fern-like look).
  - ROOTLETS: sparse food over the whole canvas for fine wandering hairs.
Finer than algo_colonize (2 cm pieces, short reach). Only recently grown nodes compete
for food, so the cost stays low with thousands of nodes.
The network stays (no die-back) - this experiment is about the connections.
"""

import math

import numpy as np

from network import Network, nearest_within


class Algo(Network):

    SEG_LEN = 0.02           # length of one grown piece, m
    SPEED = 0.25             # growth front speed, m/s
    INFLUENCE = 0.16         # how far food can call a node, m
    KILL = 0.045             # node this close eats the food, m (the vein clears a band; side food makes fronds)
    JITTER = 0.12            # random wobble per step, rad
    MOMENTUM = 0.35          # keep some of the current direction (smooth curves)
    ACTIVE = 2.5             # only nodes younger than this (s) compete for food
    FUSE_R = 0.14            # nodes of two different keystones this close fuse (drawn as a bridge)
    MAX_JOINS = 3            # joins per keystone pair
    THICK_REF = 500.0        # descendants for full thickness: only real trunks get thick
    ROOTS = 1                # roots per keystone (more roots = parallel bundles)

    # keystones in canvas-relative coordinates (0..1 across, 0..1 up)
    KEYSTONES = [(0.13, 0.32), (0.38, 0.76), (0.63, 0.24), (0.88, 0.68)]
    LINKS = [(0, 1), (1, 2), (2, 3), (0, 2), (1, 3)]
    CORRIDOR_DENSITY = 260   # food per metre of corridor
    CORRIDOR_SIGMA = 0.03    # sideways spread of the corridor itself, m (narrow = one vein, not a bundle)
    CORRIDOR_BEND = 0.22     # how much a corridor curves (share of its length)
    FROND_SPACING = 0.07     # a frond every ~this many metres along each vein
    FROND_FILL = 0.85        # chance a frond is there on each side
    FROND_LEN = (0.12, 0.32) # frond length, m
    SUBFROND_P = 0.35        # chance per frond food point to also sprout a tiny sub-frond pair
    SUBFROND_LEN = (0.03, 0.07)  # sub-frond length, m
    FROND_LEAN = (0.35, 0.9) # frond angle away from square-off, rad (~20..50 deg)
    FROND_STEP = 0.025       # food spacing along a frond, m
    HALO_N = 260             # food around each keystone
    HALO_R = 0.45
    ROOTLET_N = 1200         # sparse food over the whole canvas (fine wandering hairs)

    def __init__(self, width, height, max_nodes, seed):
        super().__init__(width, height, max_nodes, seed)
        self.comp = np.full(len(self.pos), -1, np.int32)      # which keystone each node grew from
        self._iter_acc = 0.0
        self.connected = set()                                # keystone pairs that have met
        self._joins = {}                                      # pair -> number of joins
        self._fused_nodes = set()
        self.ks = [(x * self.width, y * self.height) for x, y in self.KEYSTONES]
        self.food = self._lay_food()
        for k, (x, y) in enumerate(self.ks):
            for a in range(self.ROOTS):
                ang = a / max(self.ROOTS, 1) * math.tau
                rr = 0.0 if self.ROOTS == 1 else 0.03
                i = self.add_node((x + rr * math.cos(ang), y + rr * math.sin(ang)))
                self.comp[i] = k

    # --------------------------------------------------------------------- food

    def _lay_food(self):
        r = self.rng
        pts = []
        for a, b in self.LINKS:
            (ax, ay), (bx, by) = self.ks[a], self.ks[b]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            nx, ny = -dy / L, dx / L
            bend = r.uniform(-1.0, 1.0) * self.CORRIDOR_BEND * L
            n = int(L * self.CORRIDOR_DENSITY)
            for _ in range(n):
                t = r.random()
                off = bend * 4.0 * t * (1.0 - t) + r.gauss(0.0, self.CORRIDOR_SIGMA)
                pts.append((ax + dx * t + nx * off, ay + dy * t + ny * off))
            # fronds: short lines of food leaning out from the vein on both sides, every
            # FROND_SPACING. A side branch grows out along one, eats it and stops -> pinnate,
            # fern-like veins instead of parallel bundles.
            t = r.uniform(0.0, self.FROND_SPACING / L)
            while t < 1.0:
                # where the vein is here, and which way it runs (bend included)
                off0 = bend * 4.0 * t * (1.0 - t)
                slope = bend * 4.0 * (1.0 - 2.0 * t) / L
                vx, vy = dx / L + nx * slope, dy / L + ny * slope
                vl = math.hypot(vx, vy); vx, vy = vx / vl, vy / vl
                cx, cy = ax + dx * t + nx * off0, ay + dy * t + ny * off0
                for side in (-1.0, 1.0):
                    if r.random() > self.FROND_FILL:
                        continue
                    # lean toward one end or the other, so fronds from both keystones look natural
                    lean = r.uniform(*self.FROND_LEAN) * (1.0 if r.random() < 0.5 else -1.0)
                    ang = math.atan2(ny * side, nx * side) + lean
                    ux, uy = math.cos(ang), math.sin(ang)
                    length = r.uniform(*self.FROND_LEN)
                    k = 0.05
                    while k <= length:
                        j = r.gauss(0.0, 0.01)
                        fx, fy = cx + ux * k - uy * j, cy + uy * k + ux * j
                        pts.append((fx, fy))
                        if r.random() < self.SUBFROND_P:          # feathery second level
                            for s2 in (-1.0, 1.0):
                                a2 = ang + s2 * r.uniform(0.6, 1.1)
                                l2 = r.uniform(*self.SUBFROND_LEN)
                                pts.append((fx + math.cos(a2) * l2, fy + math.sin(a2) * l2))
                        k += self.FROND_STEP
                t += self.FROND_SPACING * r.uniform(0.6, 1.4) / L
        for (x, y) in self.ks:
            for _ in range(self.HALO_N):
                ang = r.uniform(0.0, math.tau)
                rad = self.HALO_R * math.sqrt(r.random())
                pts.append((x + math.cos(ang) * rad, y + math.sin(ang) * rad * 0.8))
        for _ in range(self.ROOTLET_N):
            pts.append((r.uniform(0.05, self.width - 0.05), r.uniform(0.05, self.height - 0.05)))
        pts = np.array(pts, np.float32)
        pts[:, 0] = np.clip(pts[:, 0], 0.02, self.width - 0.02)
        pts[:, 1] = np.clip(pts[:, 1], 0.02, self.height - 0.02)
        return pts

    # --------------------------------------------------------------------- grow

    def step(self, dt):
        self.time += dt
        self.grow(dt)                     # no die-back in this experiment

    def grow(self, dt):
        self._iter_acc += dt * self.SPEED / self.SEG_LEN
        n = 0
        while self._iter_acc >= 1.0 and n < 4:
            self._iter_acc -= 1.0
            n += 1
            self.iterate()
        if self._iter_acc > 1.0:
            self._iter_acc = 0.0

    def iterate(self):
        if len(self.food) == 0:
            self.tips = {}
            return
        ids = self.alive_ids()
        ids = ids[self.time - self.birth[ids] < self.ACTIVE]
        if len(ids) == 0:
            self.tips = {}
            return
        nodes = self.pos[ids]

        # nearest active node for every food point (grid search, see _nearest)
        nearest, nd2 = nearest_within(self.food, nodes, self.INFLUENCE)
        eaten = nd2 < self.KILL ** 2
        callers = (~eaten) & (nd2 < self.INFLUENCE ** 2)

        pull = np.zeros((len(ids), 2), np.float32)
        if callers.any():
            f = np.nonzero(callers)[0]  # nearest[f] is valid for callers
            v = self.food[f] - nodes[nearest[f]]
            v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
            np.add.at(pull, nearest[f], v)
        self.food = self.food[~eaten]

        r = self.rng
        grown = []
        for k in np.nonzero(np.any(pull != 0, axis=1))[0]:
            v = pull[k]
            ln = float(np.hypot(v[0], v[1]))
            if ln < 1e-4:
                continue
            v = v / ln
            par = self.parent[ids[k]]
            if par >= 0:
                prev = nodes[k] - self.pos[par]
                pl = float(np.hypot(prev[0], prev[1]))
                if pl > 1e-6:
                    v = (1.0 - self.MOMENTUM) * v + self.MOMENTUM * prev / pl
            a = math.atan2(v[1], v[0]) + r.uniform(-self.JITTER, self.JITTER)
            p = nodes[k] + self.SEG_LEN * np.array((math.cos(a), math.sin(a)), np.float32)
            if not self.inside(p, 0.01):
                continue
            if any(True for _ in self.near(p, self.SEG_LEN * 0.45)):
                continue
            new = self.add_node(p, int(ids[k]))
            if new < 0:
                continue
            self.comp[new] = self.comp[ids[k]]
            grown.append(new)
            # meeting another keystone's network? fuse: that's a connection.
            # A few joins per pair is enough (more draws fans of bridge lines).
            for j in self.near(p, self.FUSE_R):
                if self.comp[j] >= 0 and self.comp[j] != self.comp[new] and j not in self._fused_nodes:
                    pair = tuple(sorted((int(self.comp[j]), int(self.comp[new]))))
                    if self._joins.get(pair, 0) >= self.MAX_JOINS:
                        break
                    self.fuse(new, j)
                    self._fused_nodes.update((new, int(j)))
                    self._joins[pair] = self._joins.get(pair, 0) + 1
                    self.connected.add(pair)
                    break
        self.tips = {i: {'n': i} for i in grown}

    def export(self, max_segments):
        """Network segments plus a small ring around each keystone (drawn at full strength)."""
        out = super().export(max_segments)
        n = int(getattr(self, 'n_segments', 0))
        ring = []
        for (x, y) in self.ks:
            for a in range(16):
                a0, a1 = a / 16.0 * math.tau, (a + 1) / 16.0 * math.tau
                ring.append((x + 0.05 * math.cos(a0), y + 0.05 * math.sin(a0),
                             x + 0.05 * math.cos(a1), y + 0.05 * math.sin(a1)))
        k = min(len(ring), max_segments - n)
        if k > 0:
            out[0, n:n + k] = np.array(ring[:k], np.float32)
            out[1, n:n + k, :2] = 0.6
            self.n_segments = n + k
        return out

    def stats(self):
        s = super().stats()
        s['food'] = int(len(self.food))
        s['connected'] = sorted(self.connected)
        return s
