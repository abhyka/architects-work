"""algo_hyphae.py - /growth/algo_hyphae

Prototype A: HYPHAL TIP GROWTH - grows the way real mycelium does.

Every growing tip is a little agent:
  - it keeps heading roughly the same way, with a random wander
  - it turns away from the canvas edge and from other hyphae close by (autotropism),
    so the network spreads out instead of knotting up
  - every new piece has a chance to split off a side branch
  - if it bumps into another hypha it FUSES with it and stops (anastomosis):
    this is what turns separate branches into a connected network
  - if there are too few tips, new ones sprout: mostly side shoots from the existing
    network, sometimes a brand new colony somewhere empty

Idle loop: old branches die back from their tips (Network.die_back) while new tips
keep sprouting, so the network keeps changing but never goes blank or fills up.
Later, touches/keystones become targets the tips steer toward (chemotropism).
"""

import math

from network import Network


class Algo(Network):

    SPEED = 0.18            # tip speed, m/s
    WANDER = 0.18           # random turning, rad / sqrt(s)
    BRANCH_P = 0.16         # chance per new piece to split off a side branch
    BRANCH_ANGLE = (0.45, 1.05)   # side branch angle range, rad (~25..60 deg)
    AVOID_R = 0.14          # how far a tip "feels" other hyphae, m
    AVOID = 1.2             # how hard it turns away, rad/s
    FUSE_R = 0.035          # touching distance for fusing, m
    FUSE_AFTER = 4          # a branch must grow this many pieces before it may fuse
                            # (otherwise a fresh side branch fuses with its own sibling)
    EDGE = 0.35             # start turning back this far from the edge, m
    TIP_DEATH_P = 0.003     # chance per piece that a tip simply stops
    MIN_TIPS = 12
    MAX_TIPS = 90
    NEW_COLONY_P = 0.25     # when sprouting, chance of a new colony instead of a side shoot
    START_COLONIES = 3

    def __init__(self, width, height, max_nodes, seed):
        super().__init__(width, height, max_nodes, seed)
        for _ in range(self.START_COLONIES):
            self.new_colony()

    # ---------------------------------------------------------------- sprouting

    def new_tip(self, node, heading):
        if len(self.tips) >= self.MAX_TIPS:
            return
        self.add_tip(node, h=heading, d=0.0, p=self.pos[node].copy(), age=0)

    def new_colony(self):
        r = self.rng
        p = (r.uniform(0.6, self.width - 0.6), r.uniform(0.5, self.height - 0.5))
        root = self.add_node(p)
        if root < 0:
            return
        n = r.randint(2, 4)                     # a few tips radiating from the spore
        a0 = r.uniform(0, math.tau)
        for k in range(n):
            self.new_tip(root, a0 + math.tau * k / n + r.uniform(-0.3, 0.3))

    def side_shoot(self):
        """Sprout a new tip from a random existing node, perpendicular-ish to its piece."""
        ids = self.alive_ids()
        if len(ids) == 0:
            return self.new_colony()
        i = int(ids[self.rng.randrange(len(ids))])
        par = self.parent[i]
        if par < 0:
            base = self.rng.uniform(0, math.tau)
        else:
            d = self.pos[i] - self.pos[par]
            base = math.atan2(d[1], d[0])
        side = 1 if self.rng.random() < 0.5 else -1
        self.new_tip(i, base + side * self.rng.uniform(*self.BRANCH_ANGLE))

    # --------------------------------------------------------------------- grow

    def grow(self, dt):
        r = self.rng
        for tid in list(self.tips.keys()):
            t = self.tips.get(tid)
            if t is None:
                continue
            node = t['n']
            p = t['p']
            h = t['h'] + r.gauss(0.0, self.WANDER) * math.sqrt(dt)

            # turn back from the edges: steer toward the canvas centre
            if not self.inside(p, self.EDGE):
                cx, cy = self.width * 0.5 - p[0], self.height * 0.5 - p[1]
                h += self._turn_toward(h, math.atan2(cy, cx)) * 2.0 * dt

            # autotropism: turn away from nearby hyphae that are not my own recent branch
            mine = self.ancestors(node, 6)
            ax = ay = 0.0
            for j in self.near(p, self.AVOID_R):
                if j in mine:
                    continue
                ax += p[0] - self.pos[j, 0]
                ay += p[1] - self.pos[j, 1]
            if ax or ay:
                h += self._turn_toward(h, math.atan2(ay, ax)) * self.AVOID * dt

            step = self.SPEED * dt
            p = p + step * self._vec(h)
            t['h'], t['p'] = h, p
            t['d'] += step

            if not self.inside(p, 0.02):
                self.tips.pop(tid, None)        # walked off the canvas: stop
                continue
            if t['d'] < self.SEG_LEN:
                continue

            # lay down a new piece
            new = self.add_node(p, node)
            if new < 0:
                self.tips.pop(tid, None)
                continue

            # touching another hypha? fuse and stop growing
            t['age'] = t.get('age', 0) + 1
            hit = self._touching(new, mine) if t['age'] >= self.FUSE_AFTER else -1
            if hit >= 0:
                self.fuse(new, hit)
                self.tips.pop(tid, None)
                continue
            if r.random() < self.TIP_DEATH_P:
                self.tips.pop(tid, None)
                continue

            t['n'], t['d'], t['p'] = new, 0.0, self.pos[new].copy()   # keep growing from the new piece
            if r.random() < self.BRANCH_P:
                side = 1 if r.random() < 0.5 else -1
                self.new_tip(new, h + side * r.uniform(*self.BRANCH_ANGLE))

        while len(self.tips) < self.MIN_TIPS and self.count < self.max_nodes:
            if r.random() < self.NEW_COLONY_P:
                self.new_colony()
            else:
                self.side_shoot()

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
        import numpy as np
        return np.array((math.cos(h), math.sin(h)), np.float32)

    @staticmethod
    def _turn_toward(h, target):
        """Signed angle (-pi..pi) to rotate heading h toward target."""
        return (target - h + math.pi) % math.tau - math.pi
