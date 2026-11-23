"""NetworkExt.py - /network/NetworkExt (extension on the network COMP, op.Network)

F4 networking: turns keystone touches (op.Touch) into connections. ALL rules live here,
so the projection and the LEDs read one result. First rule set (adjust with the pars):

  1. ONE keystone touched   -> "reaches" grow from it toward EVERY other keystone and stop
                               at Single Reach (0.5 = halfway). Reach To = Nearest: only
                               toward the nearest one (the first rule set).
  2. TWO OR MORE touched    -> every touched pair connects ("pair"); it grows from both
                               stones until they meet (strength 1 = joined).
     Pairs: all touched pairs, or only each stone's Neighbours nearest stones.
  3. Growth is gradual      -> strength rises at Grow Speed per second (tap = small reach).
  4. Release                -> strength falls at Shrink Speed per second; a connection is
                               removed at 0. Touching again regrows from where it is.

Output (docs/contracts.md):
  null_out_connections   a, b, kind, strength, age
                         kind = pair | reach (reach grows from a toward b only);
                         strength 0..1 = how far it has grown; age = seconds since it began
  null_out_network       connection visual layer for the main canvas (glsl_network)

Promoted: Tick() (every frame), OnCook(scriptOp) (script_netdata), Connections, Reset().
"""

import math

import numpy as np

MAX_KEYS = 32
MAX_CONN = 128


class NetworkExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        self.conns = {}       # (a, b, kind) -> dict(strength, age)
        self.data = self._empty()
        self._write([])

    @property
    def Connections(self):
        return [{'a': a, 'b': b, 'kind': k, 'strength': round(c['strength'], 3), 'age': round(c['age'], 2)}
                for (a, b, k), c in sorted(self.conns.items())]

    def Tick(self):
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        grow = float(p.Growspeed.eval())
        shrink = float(p.Shrinkspeed.eval())
        reach = float(p.Singlereach.eval())

        keys = self._keystones()                     # id -> (x, y)
        touched = [r[0].val for r in op.Touch.op('null_out_touch').rows()[1:]
                   if r[1].val == '1' and r[0].val in keys]

        # what SHOULD be growing right now, and how far it may grow
        targets = {}
        if len(touched) == 1:
            # nobody else touching: reach out toward every other stone (or only the nearest)
            a = touched[0]
            if p.Reachto.eval() == 'all':
                others = [k for k in keys if k != a]
            else:
                others = [b for b in (self._nearest(a, keys),) if b is not None]
            for b in others:
                targets[(a, b, 'reach')] = reach
        elif len(touched) >= 2:
            for a, b in self._pairs(touched, keys):
                targets[(a, b, 'pair')] = 1.0

        for key, cap in targets.items():
            c = self.conns.setdefault(key, {'strength': 0.0, 'age': 0.0})
            if c['strength'] < cap:
                c['strength'] = min(cap, c['strength'] + grow * dt)
            else:                                        # e.g. a pair turned back into a reach
                c['strength'] = max(cap, c['strength'] - shrink * dt)
        for key in list(self.conns):
            c = self.conns[key]
            c['age'] += dt
            if key not in targets:
                c['strength'] -= shrink * dt
                if c['strength'] <= 0.0:
                    del self.conns[key]

        self._write(touched)
        self.data = self._pack(keys, set(touched))
        self.ownerComp.op('script_netdata').cook(force=True)

    def OnCook(self, scriptOp):
        scriptOp.copyNumpyArray(self.data)

    # ------------------------------------------------------------ rules

    def _keystones(self):
        out = {}
        for r in op.Config.op('null_out_keystones').rows()[1:]:
            out[r[0].val] = (float(r[1].val), float(r[2].val))
        return out

    @staticmethod
    def _dist(keys, a, b):
        (ax, ay), (bx, by) = keys[a], keys[b]
        return math.hypot(bx - ax, by - ay)

    def _nearest(self, a, keys):
        others = [k for k in keys if k != a]
        return min(others, key=lambda k: self._dist(keys, a, k)) if others else None

    def _pairs(self, touched, keys):
        """Pairs between touched stones: all of them, or each stone's nearest neighbours."""
        p = self.ownerComp.par
        allpairs = [(a, b) for i, a in enumerate(touched) for b in touched[i + 1:]]
        if p.Pairs.eval() == 'all':
            return allpairs
        n = max(int(p.Neighbours.eval()), 1)
        keep = set()
        for a in touched:
            near = sorted((k for k in touched if k != a), key=lambda k: self._dist(keys, a, k))[:n]
            for b in near:
                keep.add(tuple(sorted((a, b))))
        return [pr for pr in allpairs if tuple(sorted(pr)) in keep]

    # ------------------------------------------------------------ output

    def _write(self, touched):
        t = self.ownerComp.op('table_connections')
        if t is None:
            return
        t.clear()
        t.appendRow(['a', 'b', 'kind', 'strength', 'age'])
        for c in self.Connections:
            t.appendRow([c['a'], c['b'], c['kind'], c['strength'], c['age']])

    @staticmethod
    def _empty():
        a = np.zeros((3, MAX_CONN, 4), np.float32)
        a[2, :, 0] = -1.0          # connection list end marker
        a[1, :, 3] = -1.0          # keystone list end marker
        return a

    def _pack(self, keys, touched):
        """Data image for glsl_network:
             row 0: per connection ax, ay, bx, by           (metres)
             row 1: per keystone   x, y, touched, valid      (valid < 0 ends the list)
             row 2: per connection strength, kind (1 = pair, 0 = reach), 0, 0  (strength < 0 ends)"""
        a = self._empty()
        for i, (k, (x, y)) in enumerate(list(keys.items())[:MAX_KEYS]):
            a[1, i] = (x, y, 1.0 if k in touched else 0.0, 1.0)
        for i, ((ka, kb, kind), c) in enumerate(sorted(self.conns.items())[:MAX_CONN]):
            if ka in keys and kb in keys:
                a[0, i] = (*keys[ka], *keys[kb])
                a[2, i] = (c['strength'], 1.0 if kind == 'pair' else 0.0, 0.0, 0.0)
        # copyNumpyArray needs one plain contiguous float32 block
        return np.ascontiguousarray(a, dtype=np.float32)
