"""algo_colonize.py - /growth/algo_colonize

Prototype B: SPACE COLONIZATION (Runions et al. 2005) - the classic root / vein algorithm.

Invisible ATTRACTOR points ("food") are scattered over the canvas.
Each growth iteration:
  1. every attractor looks for the closest node within INFLUENCE distance
  2. every node that was picked grows one piece toward the average direction
     of the attractors that picked it
  3. attractors that a node got within KILL distance of are eaten (removed)
Branching happens by itself: when one node's attractors pull in different directions,
neighbouring nodes get picked by different groups and split apart.

Idle loop: food appears in clusters every few seconds and rots after a while, new roots
appear now and then, and old branches die back from their tips (Network.die_back).
Later, touches/keystones become dense food clusters.
"""

import math

import numpy as np

from network import Network


class Algo(Network):

    SPEED = 0.18            # growth front speed, m/s (sets iterations per second)
    INFLUENCE = 0.45        # how far food can "call" a node, m
    KILL = 0.06             # node this close eats the food, m
    CLUSTER_EVERY = 1.2     # seconds between new food clusters
    CLUSTER_SIZE = (20, 45) # food points per cluster
    CLUSTER_R = (0.25, 0.6) # cluster radius, m
    FOOD_LIFE = 18.0        # food rots after this many seconds
    JITTER = 0.05           # random wobble added to each step direction, rad
    MOMENTUM = 0.6          # 0 = turn straight to the food, 1 = never turn (smoothness)
    NEW_ROOT_P = 0.06       # chance per cluster to also start a new root nearby
    START_ROOTS = 3
    MAX_FOOD = 900

    def __init__(self, width, height, max_nodes, seed):
        super().__init__(width, height, max_nodes, seed)
        self.food = np.zeros((0, 2), np.float32)
        self.food_birth = np.zeros(0, np.float64)
        self._iter_acc = 0.0
        self._cluster_acc = self.CLUSTER_EVERY
        for _ in range(self.START_ROOTS):
            self.new_root()
        for _ in range(4):
            self.add_cluster()

    # --------------------------------------------------------------------- food

    def new_root(self, near=None):
        r = self.rng
        if near is None:
            p = (r.uniform(0.5, self.width - 0.5), r.uniform(0.4, self.height - 0.4))
        else:
            p = (np.clip(near[0] + r.uniform(-0.5, 0.5), 0.1, self.width - 0.1),
                 np.clip(near[1] + r.uniform(-0.5, 0.5), 0.1, self.height - 0.1))
        self.add_node(p)

    def add_cluster(self):
        r = self.rng
        c = (r.uniform(0.3, self.width - 0.3), r.uniform(0.3, self.height - 0.3))
        rad = r.uniform(*self.CLUSTER_R)
        n = r.randint(*self.CLUSTER_SIZE)
        ang = np.array([r.uniform(0, math.tau) for _ in range(n)])
        dist = rad * np.sqrt(np.array([r.random() for _ in range(n)]))
        pts = np.column_stack([c[0] + np.cos(ang) * dist, c[1] + np.sin(ang) * dist]).astype(np.float32)
        pts[:, 0] = np.clip(pts[:, 0], 0.05, self.width - 0.05)
        pts[:, 1] = np.clip(pts[:, 1], 0.05, self.height - 0.05)
        self.food = np.concatenate([self.food, pts])[-self.MAX_FOOD:]
        self.food_birth = np.concatenate([self.food_birth, np.full(n, self.time)])[-self.MAX_FOOD:]
        if r.random() < self.NEW_ROOT_P:
            self.new_root(near=c)

    # --------------------------------------------------------------------- grow

    def grow(self, dt):
        # food: new clusters, old food rots
        self._cluster_acc += dt
        while self._cluster_acc >= self.CLUSTER_EVERY:
            self._cluster_acc -= self.CLUSTER_EVERY
            self.add_cluster()
        keep = (self.time - self.food_birth) < self.FOOD_LIFE
        self.food, self.food_birth = self.food[keep], self.food_birth[keep]

        # never let the canvas go empty
        if self.count == 0:
            for _ in range(self.START_ROOTS):
                self.new_root()

        # one iteration grows every active front by SEG_LEN
        self._iter_acc += dt * self.SPEED / self.SEG_LEN
        while self._iter_acc >= 1.0:
            self._iter_acc -= 1.0
            self.iterate()

        # tips = nodes that grew in the last iteration (for the smooth tip segment / die-back guard)
        self.tips = {k: {'n': i} for k, i in enumerate(getattr(self, '_last_grown', []))}

    def iterate(self):
        self._last_grown = []
        ids = self.alive_ids()
        if len(ids) == 0 or len(self.food) == 0:
            return
        nodes = self.pos[ids]                                   # (N, 2)
        diff = nodes[None, :, :] - self.food[:, None, :]        # (F, N, 2)
        d2 = np.einsum('fnk,fnk->fn', diff, diff)
        nearest = np.argmin(d2, axis=1)                         # per food: closest node (index into ids)
        nd2 = d2[np.arange(len(self.food)), nearest]

        # eat food that a node reached
        eaten = nd2 < self.KILL * self.KILL
        callers = (~eaten) & (nd2 < self.INFLUENCE * self.INFLUENCE)

        # sum of unit directions node -> food, per node
        pull = np.zeros((len(ids), 2), np.float32)
        if callers.any():
            f_idx = np.nonzero(callers)[0]
            n_idx = nearest[f_idx]
            v = self.food[f_idx] - nodes[n_idx]
            v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
            np.add.at(pull, n_idx, v)

        self.food = self.food[~eaten]
        self.food_birth = self.food_birth[~eaten]

        r = self.rng
        for k in np.nonzero(np.any(pull != 0, axis=1))[0]:
            v = pull[k]
            ln = float(np.hypot(v[0], v[1]))
            if ln < 1e-4:
                continue
            v = v / ln
            # momentum: blend with the direction this branch was already growing,
            # so it bends smoothly instead of zig-zagging toward each new food point
            par = self.parent[ids[k]]
            if par >= 0:
                prev = nodes[k] - self.pos[par]
                pl = float(np.hypot(prev[0], prev[1]))
                if pl > 1e-6:
                    v = (1.0 - self.MOMENTUM) * v + self.MOMENTUM * prev / pl
            a = math.atan2(v[1], v[0]) + r.uniform(-self.JITTER, self.JITTER)
            p = nodes[k] + self.SEG_LEN * np.array((math.cos(a), math.sin(a)), np.float32)
            if not self.inside(p, 0.02):
                continue
            # don't stack a new node on top of an existing one
            if any(True for _ in self.near(p, self.SEG_LEN * 0.5)):
                continue
            new = self.add_node(p, int(ids[k]))
            if new >= 0:
                self._last_grown.append(new)

    def stats(self):
        s = super().stats()
        s['food'] = int(len(self.food))
        return s
