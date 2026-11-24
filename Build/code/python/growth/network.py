"""network.py - /growth/network

Shared skeleton for every growth algorithm. Plain Python + numpy, no TD calls,
so it can be read and tested on its own.

A network is a set of NODES (points in metres, origin = bottom-left of the canvas).
Every node except a root has one PARENT, so the nodes form trees. Extra FUSED edges
join two nodes from different branches (hyphae that met and grew together).

The algorithm (algo_colonize) subclasses Network and only implements grow(dt).
Network handles:
  - adding / removing nodes, with a spatial grid for "who is near this point?"
  - die-back: old branches retract from their tips (leaves) toward the root;
    slowly in the core, quickly near the edge (canvas-relative, see rnorm)
  - thickness: a node carrying many descendants is thick (like a pipe feeding them)
  - export: every edge as a line segment with a strength at each end, for /lines to draw.
    Two LOOK options (growth COMP, Look page; display only, the network itself is untouched):
      smooth     passes of smoothing along unbranched stretches, so branches read as long
                 sweeping arcs instead of 4 cm zig-zags
      seed_heads share of settled branch tips that get a SEED HEAD: a small fan of stems,
                 each ending in a dot (reference: baby's breath / umbel clusters)
"""

import math
import random

import numpy as np


def nearest_within(food, nodes, radius):
    """For every food point: index of the nearest node within `radius` and the squared
    distance (inf / -1 when none). Grid buckets of size `radius`: each food cell only
    checks nodes in the 3 x 3 cells around it, so cost stays low with thousands of nodes."""
    F = len(food)
    best = np.full(F, np.inf, np.float32)
    arg = np.full(F, -1, np.int64)
    if F == 0 or len(nodes) == 0:
        return arg, best
    nc = np.floor(nodes / radius).astype(np.int64)
    fc = np.floor(food / radius).astype(np.int64)
    buckets = {}
    for i, (cx, cy) in enumerate(map(tuple, nc)):
        buckets.setdefault((cx, cy), []).append(i)
    keys, inv = np.unique(fc[:, 0] * 100003 + fc[:, 1], return_inverse=True)
    order = np.argsort(inv, kind='stable')
    bounds = np.searchsorted(inv[order], np.arange(len(keys) + 1))
    for u in range(len(keys)):
        fidx = order[bounds[u]:bounds[u + 1]]
        cx, cy = fc[fidx[0]]
        cand = []
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                cand.extend(buckets.get((gx, gy), ()))
        if not cand:
            continue
        cand = np.array(cand, np.int64)
        d = food[fidx, None, :] - nodes[None, cand, :]
        d2 = np.einsum('fnk,fnk->fn', d, d)
        j = np.argmin(d2, axis=1)
        best[fidx] = d2[np.arange(len(fidx)), j]
        arg[fidx] = cand[j]
    return arg, best


class Network:

    # ---- tunables shared by all algorithms (metres / seconds) ----
    SEG_LEN = 0.04          # length of one grown piece
    CELL = 0.12             # spatial grid cell size for neighbour lookups
    RETRACT_RATE = 80.0     # leaves removed per second while dying back (all branches together)
    LIFE_CORE = 60.0        # in the core, a still branch end lives this long before dying back
    LIFE_EDGE = 2.5         # near the edge only this long: explorers touch the edge, then pull back
    THICK_REF = 60.0        # descendants needed for full strength 1.0

    def __init__(self, width, height, max_nodes, seed):
        self.width = float(width)
        self.height = float(height)
        self.max_nodes = int(max_nodes)
        self.rng = random.Random(seed)
        self.time = 0.0

        cap = self.max_nodes + 512
        self.pos = np.zeros((cap, 2), np.float32)
        self.parent = np.full(cap, -1, np.int32)
        self.nchild = np.zeros(cap, np.int32)
        self.birth = np.zeros(cap, np.float64)
        self.alive = np.zeros(cap, bool)
        self.free = list(range(cap - 1, -1, -1))   # pop() hands out low indices first
        self.count = 0

        self.fused = set()        # {(a, b)} with a < b
        self.grid = {}            # (cx, cy) -> set of node ids
        self.tips = {}            # tip id -> {'n': node it grows from, ...algorithm state}
        self._next_tip = 0
        self._retract_acc = 0.0

        # Canvas-relative space: an ellipse fitted to the canvas. rnorm() = 0 in the centre,
        # 1 on the edge, in EVERY direction - so on a 7 x 3 m wall the core is a wide oval and
        # "half way to the edge" means the same thing toward the sides and toward the top.
        self.cx, self.cy = self.width * 0.5, self.height * 0.5
        self.hx, self.hy = self.width * 0.5, self.height * 0.5
        # live settings (GrowthExt pushes these from the growth COMP's parameters every tick)
        self.core_r = 0.35      # core size, canvas-relative
        self.edge_r = 0.95      # how close to the edge explorers reach, canvas-relative
        self.explore = 1.5      # new explorer branches per second

    # ------------------------------------------------------------------ nodes

    def add_node(self, p, parent=-1):
        """Add a node at p (x, y) under parent (-1 = new root). Returns id or -1 if full."""
        if not self.free or self.count >= self.max_nodes + 256:
            return -1
        i = self.free.pop()
        self.pos[i] = p
        self.parent[i] = parent
        self.nchild[i] = 0
        self.birth[i] = self.time
        self.alive[i] = True
        self.count += 1
        if parent >= 0:
            self.nchild[parent] += 1
        self.grid.setdefault(self._cell(p), set()).add(i)
        return i

    def remove_leaf(self, i):
        """Remove node i. Only allowed for leaves (no children)."""
        if not self.alive[i] or self.nchild[i] > 0:
            return False
        par = self.parent[i]
        if par >= 0:
            self.nchild[par] -= 1
        self.alive[i] = False
        self.count -= 1
        self.grid.get(self._cell(self.pos[i]), set()).discard(i)
        for k in [k for k, t in self.tips.items() if t['n'] == i]:
            del self.tips[k]
        self.fused = {e for e in self.fused if i not in e}
        self.free.append(i)
        return True

    def add_tip(self, node, **state):
        """Start a growing tip at node. Several tips may share a node (a fork)."""
        state['n'] = node
        self.tips[self._next_tip] = state
        self._next_tip += 1
        return self._next_tip - 1

    def tip_nodes(self):
        return {t['n'] for t in self.tips.values()}

    def fuse(self, a, b):
        if a != b:
            self.fused.add((min(a, b), max(a, b)))

    def ancestors(self, i, depth):
        """Set of i and up to `depth` nodes above it (used to ignore your own branch)."""
        out = {i}
        while depth > 0 and self.parent[i] >= 0:
            i = self.parent[i]
            out.add(i)
            depth -= 1
        return out

    # --------------------------------------------------------------- queries

    def _cell(self, p):
        return (int(p[0] // self.CELL), int(p[1] // self.CELL))

    def near(self, p, radius):
        """Ids of live nodes within radius of p."""
        r = int(math.ceil(radius / self.CELL))
        cx, cy = self._cell(p)
        out = []
        r2 = radius * radius
        for gx in range(cx - r, cx + r + 1):
            for gy in range(cy - r, cy + r + 1):
                for i in self.grid.get((gx, gy), ()):
                    dx = self.pos[i, 0] - p[0]
                    dy = self.pos[i, 1] - p[1]
                    if dx * dx + dy * dy <= r2:
                        out.append(i)
        return out

    def rnorm(self, p):
        """Canvas-relative distance from the centre: 0 centre, 1 on the canvas edge."""
        return math.hypot((p[0] - self.cx) / self.hx, (p[1] - self.cy) / self.hy)

    def core_point(self, frac=1.0):
        """Random point inside the core oval (frac scales it)."""
        a = self.rng.uniform(0.0, math.tau)
        r = self.core_r * frac * math.sqrt(self.rng.random())
        return (self.cx + math.cos(a) * r * self.hx, self.cy + math.sin(a) * r * self.hy)

    def edge_point(self):
        """Random goal on the reach oval, spread evenly by LENGTH along it, so the long
        top/bottom edges get more explorers than the short sides (fair on a wide canvas)."""
        while True:
            a = self.rng.uniform(0.0, math.tau)
            speed = math.hypot(self.hx * math.sin(a), self.hy * math.cos(a))
            if self.rng.random() * max(self.hx, self.hy) <= speed:
                break
        return (self.cx + math.cos(a) * self.edge_r * self.hx,
                self.cy + math.sin(a) * self.edge_r * self.hy)

    def lifespan(self, r):
        """How long a still branch end survives at canvas-relative radius r (numpy ok)."""
        t = np.clip((r - self.core_r) / max(self.edge_r - self.core_r, 1e-3), 0.0, 1.0)
        t = t * t * (3.0 - 2.0 * t)
        return self.LIFE_CORE + (self.LIFE_EDGE - self.LIFE_CORE) * t

    def inside(self, p, margin=0.0):
        return margin <= p[0] <= self.width - margin and margin <= p[1] <= self.height - margin

    def alive_ids(self):
        return np.nonzero(self.alive)[0]

    # ------------------------------------------------------------- lifecycle

    def step(self, dt):
        self.time += dt
        self.grow(dt)
        self.die_back(dt)

    def grow(self, dt):
        raise NotImplementedError

    def die_back(self, dt):
        """Retract old branches from their tips. Faster when the network is over budget."""
        rate = self.RETRACT_RATE
        if self.count > self.max_nodes:
            rate *= 4.0
        self._retract_acc += rate * dt
        n = int(self._retract_acc)
        if n <= 0:
            return
        self._retract_acc -= n

        ids = self.alive_ids()
        leaves = ids[(self.nchild[ids] == 0)]
        if len(leaves) == 0:
            return
        # growing tips are protected unless we're over budget
        if self.count <= self.max_nodes:
            growing = self.tip_nodes()
            leaves = np.array([i for i in leaves if i not in growing], dtype=np.int64)
            if len(leaves) == 0:
                return
            # only leaves that have been still longer than their lifespan,
            # which is long in the core and short near the edge
            lp = self.pos[leaves]
            r = np.hypot((lp[:, 0] - self.cx) / self.hx, (lp[:, 1] - self.cy) / self.hy)
            leaves = leaves[self.time - self.birth[leaves] > self.lifespan(r)]
            if len(leaves) == 0:
                return
        oldest = leaves[np.argsort(self.birth[leaves])][:n]
        for i in oldest:
            self.remove_leaf(int(i))

    # ---------------------------------------------------------------- export

    def strengths(self):
        """Per-node strength 0..1 from how many nodes it carries. Leaves are 0 (tips fade)."""
        ids = self.alive_ids()
        desc = np.zeros(len(self.pos), np.float32)
        # children are always born after their parent: walk youngest -> oldest
        for i in ids[np.argsort(-self.birth[ids], kind='stable')]:
            p = self.parent[i]
            if p >= 0:
                desc[p] += desc[i] + 1.0
        s = np.clip(np.sqrt(desc + 1.0) / math.sqrt(self.THICK_REF), 0.25, 1.0)
        s[self.nchild == 0] = 0.0
        return s

    # look (display only); GrowthExt pushes these from the growth COMP's Look page
    smooth = 2              # smoothing passes along unbranched stretches
    seed_heads = 0.0        # share of settled tips with a seed head (0 = none)
    seed_size = 1.0         # seed head size multiplier
    SEED_AGE = 2.0          # a tip must have been still this long (s) before it flowers
    SEED_LEN = (0.035, 0.08)   # stem length, m (x seed_size)
    SEED_DOT = 0.012        # dot diameter, m (x seed_size)

    def display_positions(self):
        """Node positions smoothed along unbranched stretches (a node with exactly one
        child moves toward the middle of its parent and child; branch points, roots and
        tips stay put, so everything stays attached)."""
        P = self.pos.astype(np.float32).copy()
        n = int(self.smooth)
        if n <= 0:
            return P
        ids = self.alive_ids()
        has_par = ids[self.parent[ids] >= 0]
        only = np.full(len(self.pos), -1, np.int64)
        only[self.parent[has_par]] = has_par               # for single-child nodes: the child
        mid = ids[(self.nchild[ids] == 1) & (self.parent[ids] >= 0)]
        mid = mid[only[mid] >= 0]
        if len(mid) == 0:
            return P
        par, ch = self.parent[mid], only[mid]
        for _ in range(n):
            P[mid] = 0.5 * P[mid] + 0.25 * (P[par] + P[ch])
        return P

    @staticmethod
    def _hash01(i, k):
        """Deterministic 0..1 per (node id, k): the same tip always flowers the same way."""
        x = np.sin(np.asarray(i, np.float64) * 12.9898 + k * 78.233) * 43758.5453
        return x - np.floor(x)

    def _seed_heads(self, P):
        """Stems + dots for settled tips. Returns (stem segs (N, 4), dot centres (M, 2))."""
        if self.seed_heads <= 0.0:
            return np.zeros((0, 4), np.float32), np.zeros((0, 2), np.float32)
        ids = self.alive_ids()
        tips = ids[(self.nchild[ids] == 0) & (self.parent[ids] >= 0)]
        tips = tips[self.time - self.birth[tips] > self.SEED_AGE]
        tips = tips[self._hash01(tips, 1) < self.seed_heads]
        if len(tips) == 0:
            return np.zeros((0, 4), np.float32), np.zeros((0, 2), np.float32)
        d = P[tips] - P[self.parent[tips]]
        base = np.arctan2(d[:, 1], d[:, 0])
        count = 5 + (self._hash01(tips, 2) * 5).astype(int)           # 5..9 stems
        stems, dots = [], []
        lo, hi = self.SEED_LEN
        for j in range(9):
            on = count > j
            if not on.any():
                break
            t = tips[on]
            a = base[on] + (self._hash01(t, 10 + j) * 2.0 - 1.0) * 1.0      # +-57 deg fan
            ln = (lo + (hi - lo) * self._hash01(t, 30 + j)) * self.seed_size
            A = P[t]
            B = A + np.column_stack([np.cos(a), np.sin(a)]) * ln[:, None]
            stems.append(np.column_stack([A, B]))
            dots.append(B)
        return np.concatenate(stems).astype(np.float32), np.concatenate(dots).astype(np.float32)

    def export(self, max_segments):
        """Segments for drawing (/lines), as a (2, max_segments, 4) float32 array:
             row 0: x0, y0, x1, y1          (metres; flows from 0 -> 1, i.e. root -> tip)
             row 1: s0, s1, kind, size      (strength at each end; s0 = -1 ends the list;
                                             kind 0 = line, 1 = dot of diameter `size`,
                                             2 = seed-head stem)
        Growing tips also get a short segment from their last node to where the tip is now,
        so growth looks continuous instead of jumping one SEG_LEN at a time."""
        out = np.zeros((2, max_segments, 4), np.float32)
        out[1, :, 0] = -1.0
        s = self.strengths()
        P = self.display_positions()
        ids = self.alive_ids()
        child = ids[self.parent[ids] >= 0]
        par = self.parent[child]

        segs = [np.column_stack([P[par], P[child]])]
        w = [np.column_stack([s[par], s[child], np.zeros(len(child)), np.zeros(len(child))])]

        if self.fused:
            f = np.array(sorted(self.fused), np.int64)
            segs.append(np.column_stack([P[f[:, 0]], P[f[:, 1]]]))
            sm = np.minimum(s[f[:, 0]], s[f[:, 1]])
            w.append(np.column_stack([sm, sm, np.zeros(len(f)), np.zeros(len(f))]))

        tip_segs = [(P[t['n']], t['p']) for t in self.tips.values() if 'p' in t]
        if tip_segs:
            a = np.array([t[0] for t in tip_segs], np.float32)
            b = np.array([t[1] for t in tip_segs], np.float32)
            segs.append(np.column_stack([a, b]))
            w.append(np.zeros((len(a), 4), np.float32))

        stems, dots = self._seed_heads(P)
        if len(stems):
            segs.append(stems)
            sk = np.zeros((len(stems), 4), np.float32)                     # stems: own style in /lines
            sk[:, 2] = 2.0
            w.append(sk)
            segs.append(np.column_stack([dots, dots]))
            dk = np.zeros((len(dots), 4), np.float32)
            dk[:, 2] = 1.0
            dk[:, 3] = self.SEED_DOT * self.seed_size
            w.append(dk)

        segs = np.concatenate(segs)[:max_segments]
        w = np.concatenate(w)[:max_segments]
        n = len(segs)
        out[0, :n] = segs
        out[1, :n] = w
        self.n_segments = n
        return out

    def stats(self):
        return {'nodes': int(self.count), 'tips': len(self.tips), 'fused': len(self.fused),
                'segments': int(getattr(self, 'n_segments', 0)), 'time': round(self.time, 1)}
