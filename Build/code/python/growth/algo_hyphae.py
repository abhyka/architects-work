"""algo_hyphae.py - /growth/algo_hyphae

Prototype A: HYPHAL TIP GROWTH - grows the way real mycelium does.

Every growing tip is a little agent that keeps heading roughly the same way with a
random wander, turns away from other hyphae close by (autotropism), sometimes splits
off a side branch, and FUSES when it bumps into another hypha (anastomosis).

Behaviour (reference: the advancing / retreating fronts of reaction-diffusion):
  - CORE: a dense, long-lived network in the middle of the canvas. Core tips wander
    inside the core oval and turn back when they reach its rim.
  - EXPLORERS: every so often a branch sets off from the rim of the core toward a goal
    near the canvas edge, fanning out into fingers the further out it gets. When it
    reaches the edge it stops, and because branch ends near the edge only live a few
    seconds (Network.lifespan), it pulls back again: the network keeps "checking" the
    edges and retreating, while the core stays.
  - Everything is canvas-relative (Network.rnorm): on a 7 x 3 m wall the core is a wide
    oval, and explorers head for all edges fairly (more to the long top/bottom edges).
Later, touches/keystones become goals the explorers steer toward (chemotropism).
"""

import math

import numpy as np

from network import Network


class Algo(Network):

    SPEED = 0.18            # tip speed, m/s
    WANDER = 0.18           # random turning, rad / sqrt(s)
    BRANCH_P = 0.16         # core: chance per new piece to split off a side branch
    BRANCH_P_EDGE = 0.22    # explorers: branch chance at the edge (rises from ~0.04 at the core rim)
    BRANCH_ANGLE = (0.45, 1.05)   # side branch angle range, rad (~25..60 deg)
    AVOID_R = 0.14          # how far a tip "feels" other hyphae, m
    AVOID = 1.2             # how hard it turns away, rad/s
    FUSE_R = 0.035          # touching distance for fusing, m
    FUSE_AFTER = 4          # a branch must grow this many pieces before it may fuse
    GOAL_STEER = 1.4        # how hard explorers turn toward their goal, rad/s
    EXPLORER_AVOID = 1.0    # share of AVOID explorers use (lower = they follow their goal more)
    CORE_STEER = 2.5        # how hard core tips turn back at the core rim, rad/s
    FINGER_SPREAD = 0.35    # side branches of explorers aim this far (rad) beside the parent's goal
    TIP_DEATH_P = 0.003     # chance per piece that a tip simply stops
    MIN_CORE_TIPS = 8
    CORE_SHARE = 0.55       # the core may use at most this share of Max Nodes; the rest is for explorers
    MAX_TIPS = 120

    def __init__(self, width, height, max_nodes, seed):
        super().__init__(width, height, max_nodes, seed)
        self._explore_acc = 0.0
        for _ in range(3):
            self.new_colony()

    # ---------------------------------------------------------------- sprouting

    def new_tip(self, node, heading, goal=None):
        if len(self.tips) >= self.MAX_TIPS:
            return
        self.add_tip(node, h=heading, d=0.0, p=self.pos[node].copy(), age=0, goal=goal)

    def new_colony(self):
        root = self.add_node(self.core_point(0.6))
        if root < 0:
            return
        n = self.rng.randint(2, 4)                 # a few tips radiating from the spore
        a0 = self.rng.uniform(0, math.tau)
        for k in range(n):
            self.new_tip(root, a0 + math.tau * k / n + self.rng.uniform(-0.3, 0.3))

    def core_ids(self):
        ids = self.alive_ids()
        if len(ids) == 0:
            return ids
        p = self.pos[ids]
        r = np.hypot((p[:, 0] - self.cx) / self.hx, (p[:, 1] - self.cy) / self.hy)
        return ids[r < self.core_r]

    def core_shoot(self):
        """A new wandering tip from a random core node."""
        ids = self.core_ids()
        if len(ids) == 0:
            return self.new_colony()
        i = int(ids[self.rng.randrange(len(ids))])
        self.new_tip(i, self.rng.uniform(0, math.tau))

    def launch_explorer(self):
        """Pick a goal near the edge, start from the core node that faces it best."""
        ids = self.core_ids()
        if len(ids) == 0:
            return
        gx, gy = self.edge_point()
        # direction to the goal in canvas-relative space
        gdir = np.array(((gx - self.cx) / self.hx, (gy - self.cy) / self.hy))
        gdir /= max(np.linalg.norm(gdir), 1e-6)
        cand = ids if len(ids) <= 300 else np.array(self.rng.sample(list(ids), 300))
        p = self.pos[cand]
        q = np.column_stack(((p[:, 0] - self.cx) / self.hx, (p[:, 1] - self.cy) / self.hy))
        start = int(cand[np.argmax(q @ gdir)])        # the core node furthest toward the goal
        h = math.atan2(gy - self.pos[start, 1], gx - self.pos[start, 0])
        self.new_tip(start, h, goal=(gx, gy))

    # --------------------------------------------------------------------- grow

    def grow(self, dt):
        r = self.rng
        for tid in list(self.tips.keys()):
            t = self.tips.get(tid)
            if t is None:
                continue
            node, p, goal = t['n'], t['p'], t.get('goal')
            h = t['h'] + r.gauss(0.0, self.WANDER) * math.sqrt(dt)
            rn = self.rnorm(p)

            if goal is None:
                # core tip: turn back toward the centre when past the core rim
                if rn > self.core_r:
                    h += self._turn_toward(h, math.atan2(self.cy - p[1], self.cx - p[0])) * self.CORE_STEER * dt
            else:
                # explorer: steer toward the goal near the edge
                h += self._turn_toward(h, math.atan2(goal[1] - p[1], goal[0] - p[0])) * self.GOAL_STEER * dt

            # autotropism: turn away from nearby hyphae that are not my own recent branch
            mine = self.ancestors(node, 6)
            ax = ay = 0.0
            for j in self.near(p, self.AVOID_R):
                if j in mine:
                    continue
                ax += p[0] - self.pos[j, 0]
                ay += p[1] - self.pos[j, 1]
            if ax or ay:
                avoid = self.AVOID if goal is None else self.AVOID * self.EXPLORER_AVOID
                h += self._turn_toward(h, math.atan2(ay, ax)) * avoid * dt

            step = self.SPEED * dt
            p = p + step * self._vec(h)
            t['h'], t['p'] = h, p
            t['d'] += step

            if not self.inside(p, 0.02):
                self.tips.pop(tid, None)
                continue
            if goal is not None and self.rnorm(p) >= self.edge_r:
                self.add_node(p, node)                # touched the edge: stop here
                self.tips.pop(tid, None)
                continue
            if t['d'] < self.SEG_LEN:
                continue

            new = self.add_node(p, node)
            if new < 0:
                self.tips.pop(tid, None)
                continue

            # fusing: core tips fuse freely; explorers only once they're out of the core,
            # otherwise they'd stop the moment they leave it
            t['age'] = t.get('age', 0) + 1
            can_fuse = t['age'] >= self.FUSE_AFTER and (goal is None or rn > self.core_r * 1.25)
            hit = self._touching(new, mine) if can_fuse else -1
            if hit >= 0:
                self.fuse(new, hit)
                self.tips.pop(tid, None)
                continue
            if r.random() < self.TIP_DEATH_P:
                self.tips.pop(tid, None)
                continue

            t['n'], t['d'], t['p'] = new, 0.0, self.pos[new].copy()

            if goal is None:
                if r.random() < self.BRANCH_P:
                    side = 1 if r.random() < 0.5 else -1
                    self.new_tip(new, h + side * r.uniform(*self.BRANCH_ANGLE))
            else:
                # explorers fan out into fingers the further out they get
                out = min(max((rn - self.core_r) / max(self.edge_r - self.core_r, 1e-3), 0.0), 1.0)
                if r.random() < 0.04 + (self.BRANCH_P_EDGE - 0.04) * out:
                    side = 1 if r.random() < 0.5 else -1
                    ga = math.atan2((goal[1] - self.cy) / self.hy, (goal[0] - self.cx) / self.hx)
                    ga += side * self.FINGER_SPREAD * r.uniform(0.5, 1.5)
                    g2 = (self.cx + math.cos(ga) * self.edge_r * self.hx, self.cy + math.sin(ga) * self.edge_r * self.hy)
                    self.new_tip(new, h + side * r.uniform(*self.BRANCH_ANGLE) * 0.6, goal=g2)

        # keep the core alive, but within its share of the node budget
        core_full = len(self.core_ids()) >= self.max_nodes * self.CORE_SHARE
        if core_full:
            for k in [k for k, t in self.tips.items() if t.get('goal') is None]:
                del self.tips[k]                      # core is full: core tips rest
        else:
            core_tips = sum(1 for t in self.tips.values() if t.get('goal') is None)
            while core_tips < self.MIN_CORE_TIPS:
                self.core_shoot()
                core_tips += 1

        # send out explorers at a steady rate
        self._explore_acc += dt * self.explore
        while self._explore_acc >= 1.0:
            self._explore_acc -= 1.0
            if self.count < self.max_nodes:
                self.launch_explorer()

    # ------------------------------------------------------------------ helpers

    def _touching(self, new, mine):
        best, best_d = -1, self.FUSE_R
        p = self.pos[new]
        for j in self.near(p, self.FUSE_R):
            if j == new or j in mine:
                continue
            d = math.hypot(self.pos[j, 0] - p[0], self.pos[j, 1] - p[1])
            if d < best_d:
                best, best_d = j, d
        return best

    @staticmethod
    def _vec(h):
        return np.array((math.cos(h), math.sin(h)), np.float32)

    @staticmethod
    def _turn_toward(h, target):
        """Signed angle (-pi..pi) to rotate heading h toward target."""
        return (target - h + math.pi) % math.tau - math.pi
