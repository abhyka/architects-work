"""algo_colonize.py - /growth/algo_colonize

Prototype B: SPACE COLONIZATION (Runions et al. 2005) - the classic root / vein algorithm.

Invisible ATTRACTOR points ("food") lie on the canvas. Each growth iteration:
  1. every attractor looks for the closest node within INFLUENCE distance
  2. every node that was picked grows one piece toward the average direction
     of the attractors that picked it
  3. attractors that a node got within KILL distance of are eaten (removed)
Branching happens by itself: when one node's attractors pull in different directions,
neighbouring nodes get picked by different groups and split apart.

Behaviour (reference: the advancing / retreating fronts of reaction-diffusion):
  - CORE: food keeps appearing inside the core oval, so a dense network lives there.
  - EXPLORERS: every so often a TRAIL of food is laid from the rim of the core out to a
    goal near the canvas edge, fanning out toward the end. Branches follow it outward.
    Trail food rots after a while, and branch ends near the edge only live a few seconds
    (Network.lifespan), so the network reaches the edge, then pulls back again.
  - Everything is canvas-relative (Network.rnorm): wide oval core on a wide canvas,
    goals spread evenly along the edge.
Later, touches/keystones become dense food the explorers grow toward.
"""

import math

import numpy as np

from network import Network


class Algo(Network):

    SPEED = 0.18            # growth front speed, m/s (sets iterations per second)
    INFLUENCE = 0.45        # how far food can "call" a node, m
    KILL = 0.06             # node this close eats the food, m
    CORE_FOOD_RATE = 25.0   # food points per second appearing in the core
    CORE_FOOD_LIFE = 10.0   # seconds before core food rots
    TRAIL_SPACING = 0.12    # metres between food points along an explorer trail
    TRAIL_WIDTH = (0.04, 0.22)   # sideways scatter of trail food: at the core rim .. at the edge
    TRAIL_FAN = 12          # extra food points fanned out around the goal
    TRAIL_LIFE = 12.0       # seconds before trail food rots
    JITTER = 0.03           # random wobble added to each step direction, rad (0.05 before the 24 Nov look pass)
    MOMENTUM = 0.66         # 0 = turn straight to the food, 1 = never turn (0.6 before the 24 Nov look pass; 0.72 curled into loops)
    CORE_SHARE = 0.55       # the core may use at most this share of Max Nodes
    START_ROOTS = 3
    MAX_FOOD = 1200

    def __init__(self, width, height, max_nodes, seed):
        super().__init__(width, height, max_nodes, seed)
        self.food = np.zeros((0, 2), np.float32)
        self.food_die = np.zeros(0, np.float64)       # time at which each food point rots
        self._iter_acc = 0.0
        self._core_acc = 0.0
        self._explore_acc = 0.0
        for _ in range(self.START_ROOTS):
            self.new_root()

    # --------------------------------------------------------------------- food

    def new_root(self):
        self.add_node(self.core_point(0.5))

    def add_food(self, pts, life):
        pts = np.asarray(pts, np.float32).reshape(-1, 2)
        pts[:, 0] = np.clip(pts[:, 0], 0.05, self.width - 0.05)
        pts[:, 1] = np.clip(pts[:, 1], 0.05, self.height - 0.05)
        self.food = np.concatenate([self.food, pts])[-self.MAX_FOOD:]
        self.food_die = np.concatenate([self.food_die, np.full(len(pts), self.time + life)])[-self.MAX_FOOD:]

    def core_node_count(self):
        ids = self.alive_ids()
        if len(ids) == 0:
            return 0
        p = self.pos[ids]
        return int((np.hypot((p[:, 0] - self.cx) / self.hx, (p[:, 1] - self.cy) / self.hy) < self.core_r).sum())

    def lay_trail(self):
        """Food from the core rim out to a goal near the edge, widening as it goes."""
        r = self.rng
        gx, gy = self.edge_point()
        # canvas-relative direction from the centre to the goal
        ux, uy = (gx - self.cx) / self.hx, (gy - self.cy) / self.hy
        ln = math.hypot(ux, uy)
        ux, uy = ux / ln, uy / ln
        sx, sy = self.cx + ux * self.core_r * self.hx, self.cy + uy * self.core_r * self.hy
        dx, dy = gx - sx, gy - sy
        length = math.hypot(dx, dy)
        n = max(int(length / self.TRAIL_SPACING), 1)
        nx, ny = -dy / length, dx / length
        pts = []
        for k in range(1, n + 1):
            f = k / n
            w = self.TRAIL_WIDTH[0] + (self.TRAIL_WIDTH[1] - self.TRAIL_WIDTH[0]) * f
            o = r.uniform(-w, w)
            pts.append((sx + dx * f + nx * o, sy + dy * f + ny * o))
        for _ in range(self.TRAIL_FAN):                 # fingers at the end
            o = r.uniform(-1.0, 1.0) * self.TRAIL_WIDTH[1] * 1.8
            back = r.uniform(0.0, 0.35)
            pts.append((gx - dx / length * back + nx * o, gy - dy / length * back + ny * o))
        self.add_food(pts, self.TRAIL_LIFE)

    # --------------------------------------------------------------------- grow

    def grow(self, dt):
        # core food (only while the core is within its share of the node budget)
        self._core_acc += dt * self.CORE_FOOD_RATE
        n = int(self._core_acc)
        if n:
            self._core_acc -= n
            if self.core_node_count() < self.max_nodes * self.CORE_SHARE:
                self.add_food([self.core_point() for _ in range(n)], self.CORE_FOOD_LIFE)

        # explorer trails
        self._explore_acc += dt * self.explore
        while self._explore_acc >= 1.0:
            self._explore_acc -= 1.0
            self.lay_trail()

        keep = self.food_die > self.time
        self.food, self.food_die = self.food[keep], self.food_die[keep]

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
        self.food_die = self.food_die[~eaten]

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
