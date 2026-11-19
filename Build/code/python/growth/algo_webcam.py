"""algo_webcam.py - /growth/algo_webcam

EXPERIMENT: the network grows into whatever the camera sees (a person, a hand...).
Instead of drawing the camera image with pixels, the mycelium draws it with lines.

Space colonization with the FOOD coming from a density image (0..1 per pixel):
  - FOOD keeps appearing where the image is bright (where you are), more where brighter,
    and rots after a couple of seconds - so the network chases what the camera sees NOW.
  - Only recently grown nodes compete for food (fast, and growth stays at the front).
  - If a part of the image lights up far from any network, a new ROOT sprouts there,
    so a whole body fills in quickly instead of one slow tendril.
  - DIE-BACK: branch ends where the image is empty die within about a second; where you
    are, they hold for several seconds. When you step away, your shape dissolves.
  - More wobble and short pieces than the other modes: a tangled, hand-drawn look.

set_density(arr) gives it a new image: a 2D numpy array, row 0 = BOTTOM of the canvas
(TouchDesigner's numpyArray order), values 0..1, any resolution (it is stretched over
the canvas). GrowthExt feeds it from /growth's density TOP a few times a second.
"""

import math

import numpy as np

from network import Network, nearest_within


class Algo(Network):

    SEG_LEN = 0.025          # length of one grown piece, m
    SPEED = 0.5              # growth front speed, m/s (fast enough to follow a visitor)
    INFLUENCE = 0.18         # how far food can call a node, m
    KILL = 0.035             # node this close eats the food, m
    JITTER = 0.30            # random wobble per step, rad (tangled look)
    MOMENTUM = 0.25
    ACTIVE = 1.5             # only nodes younger than this (s) compete for food
    FOOD_RATE = 900.0        # food points per second spread over the bright area
    FOOD_LIFE = 2.0          # seconds before food rots
    THRESHOLD = 0.15         # density below this counts as empty
    SEED_DIST = 0.5          # food this far from any node may start a new root, m
    SEEDS_PER_SEC = 3.0
    LIFE_EMPTY = 0.8         # a still branch end in an empty area dies after this, s
    LIFE_FULL = 6.0          # ... in a fully bright area after this, s
    RETRACT_RATE = 400.0     # leaves removed per second (all branches together)
    EMPTY_CUT = 1.2          # any node on empty image longer than this (s) is removed, even mid-branch
    CUT_PER_STEP = 120       # at most this many such nodes per step (reads as dissolving)
    THICK_REF = 300.0
    MAX_FOOD = 6000

    def __init__(self, width, height, max_nodes, seed):
        super().__init__(width, height, max_nodes, seed)
        self.density = np.zeros((1, 1), np.float32)
        self.food = np.zeros((0, 2), np.float32)
        self.food_die = np.zeros(0, np.float64)
        self._food_acc = 0.0
        self._seed_acc = 0.0
        self._iter_acc = 0.0
        self._nprng = np.random.default_rng(seed)
        self.empty_t = np.zeros(len(self.pos), np.float64)    # how long each node has sat on empty image

    # ------------------------------------------------------------------ input

    def set_density(self, arr):
        a = np.asarray(arr, np.float32)
        if a.ndim == 3:
            a = a[..., 0]
        self.density = np.clip(a, 0.0, 1.0)

    def density_at(self, pts):
        """Density under each point (metres). pts: (N, 2)."""
        H, W = self.density.shape
        c = np.clip((pts[:, 0] / self.width * W).astype(int), 0, W - 1)
        r = np.clip((pts[:, 1] / self.height * H).astype(int), 0, H - 1)
        return self.density[r, c]

    def sample_food(self, n):
        """n random points, more where the image is brighter (only above THRESHOLD)."""
        d = self.density
        w = np.where(d > self.THRESHOLD, d, 0.0).ravel()
        total = float(w.sum())
        if total <= 0.0 or n <= 0:
            return np.zeros((0, 2), np.float32)
        H, W = d.shape
        idx = self._nprng.choice(len(w), size=n, p=w / total)
        r, c = np.divmod(idx, W)
        x = (c + self._nprng.random(n)) / W * self.width
        y = (r + self._nprng.random(n)) / H * self.height
        return np.column_stack([x, y]).astype(np.float32)

    # ------------------------------------------------------------------- step

    def step(self, dt):
        self.time += dt
        # food: new where the image is bright, old food rots
        self._food_acc += dt * self.FOOD_RATE
        n = int(self._food_acc)
        if n:
            self._food_acc -= n
            new = self.sample_food(n)
            if len(new):
                self.food = np.concatenate([self.food, new])[-self.MAX_FOOD:]
                self.food_die = np.concatenate([self.food_die, np.full(len(new), self.time + self.FOOD_LIFE)])[-self.MAX_FOOD:]
        keep = self.food_die > self.time
        self.food, self.food_die = self.food[keep], self.food_die[keep]

        self._seed(dt)
        self._iter_acc += dt * self.SPEED / self.SEG_LEN
        k = 0
        while self._iter_acc >= 1.0 and k < 6:
            self._iter_acc -= 1.0
            k += 1
            self.iterate()
        if self._iter_acc > 1.0:
            self._iter_acc = 0.0
        self.die_back(dt)
        self.prune_empty(dt)

    def _seed(self, dt):
        """New roots where food has no network anywhere near."""
        self._seed_acc += dt * self.SEEDS_PER_SEC
        tries = int(self._seed_acc)
        if tries <= 0 or len(self.food) == 0:
            return
        self._seed_acc -= tries
        for _ in range(tries):
            p = self.food[self._nprng.integers(len(self.food))]
            if not self.near(p, self.SEED_DIST):
                self.add_node(p)

    def iterate(self):
        if len(self.food) == 0:
            self.tips = {}
            return
        ids = self.alive_ids()
        young = ids[self.time - self.birth[ids] < self.ACTIVE]
        # roots without children are always active (so a fresh root can start)
        lonely = ids[(self.parent[ids] < 0) & (self.nchild[ids] == 0)]
        ids = np.unique(np.concatenate([young, lonely]))
        if len(ids) == 0:
            self.tips = {}
            return
        nodes = self.pos[ids]
        nearest, nd2 = nearest_within(self.food, nodes, self.INFLUENCE)
        eaten = nd2 < self.KILL ** 2
        callers = (~eaten) & (nd2 < self.INFLUENCE ** 2)
        pull = np.zeros((len(ids), 2), np.float32)
        if callers.any():
            f = np.nonzero(callers)[0]
            v = self.food[f] - nodes[nearest[f]]
            v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
            np.add.at(pull, nearest[f], v)
        self.food, self.food_die = self.food[~eaten], self.food_die[~eaten]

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
            if any(True for _ in self.near(p, self.SEG_LEN * 0.4)):
                continue
            new = self.add_node(p, int(ids[k]))
            if new >= 0:
                grown.append(new)
        self.tips = {i: {'n': i} for i in grown}

    def die_back(self, dt):
        """Leaves retract quickly where the image is empty, slowly where you are."""
        self._retract_acc += self.RETRACT_RATE * (4.0 if self.count > self.max_nodes else 1.0) * dt
        n = int(self._retract_acc)
        if n <= 0:
            return
        self._retract_acc -= n
        ids = self.alive_ids()
        leaves = ids[self.nchild[ids] == 0]
        if len(leaves) == 0:
            return
        d = self.density_at(self.pos[leaves])
        life = self.LIFE_EMPTY + (self.LIFE_FULL - self.LIFE_EMPTY) * np.clip(d, 0.0, 1.0)
        over = (self.time - self.birth[leaves]) - life
        cand = leaves[over > 0]
        if len(cand) == 0:
            return
        order = np.argsort(-over[over > 0])[:n]      # the most overdue first
        for i in cand[order]:
            self.remove_leaf(int(i))

    def prune_empty(self, dt):
        """Any node that has been on EMPTY image for longer than EMPTY_CUT seconds goes,
        even mid-branch. Its children become roots of their own, so the part that is still
        on you survives and the trail across empty space falls away."""
        ids = self.alive_ids()
        if len(ids) == 0:
            return
        empty = self.density_at(self.pos[ids]) < self.THRESHOLD
        self.empty_t[ids] = np.where(empty, self.empty_t[ids] + dt, 0.0)
        gone = ids[self.empty_t[ids] > self.EMPTY_CUT]
        if len(gone) == 0:
            return
        # take the longest-empty first, a limited number per step so it reads as dissolving
        gone = gone[np.argsort(-self.empty_t[gone])][:self.CUT_PER_STEP]
        gs = set(int(i) for i in gone)
        kids = np.nonzero(self.alive & np.isin(self.parent, gone))[0]
        for c in kids:
            if int(c) not in gs:
                self.parent[c] = -1
        for i in gone:
            i = int(i)
            par = int(self.parent[i])
            if par >= 0 and par not in gs:
                self.nchild[par] -= 1
            self.parent[i] = -1
            self.nchild[i] = 0
            self.alive[i] = False
            self.count -= 1
            self.grid.get(self._cell(self.pos[i]), set()).discard(i)
            self.free.append(i)
        self.fused = {e for e in self.fused if e[0] not in gs and e[1] not in gs}
        self.tips = {k: t for k, t in self.tips.items() if t['n'] not in gs}

    def stats(self):
        s = super().stats()
        s['food'] = int(len(self.food))
        return s
