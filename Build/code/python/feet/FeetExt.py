"""FeetExt.py - /feet/FeetExt (extension on the feet COMP, op.Feet)

F2 projection at feet (stub). Reads op.Tracking's people every frame and keeps, per id:
  - position (from tracking),
  - HEADING: the walking direction when they move faster than Min Speed, otherwise the
    last heading is held (standing still doesn't spin the visual),
  - FADE: 0 -> 1 over Fade In after they appear; after they're gone they stay as a
    "ghost" at their last spot and fade 1 -> 0 over Fade Out, so lost ids don't pop.

It packs everyone into a tiny float image for the shader (glsl_feet_pixel.glsl):
  row 0: x, y (metres), hx, hy (unit heading)      row 1: fade, age, id, 0
  (fade < 0 marks the end of the list). Max MAX_PEOPLE people.

Promoted: Tick() (every frame), OnCook(scriptOp) (for script_feetdata), Visible (list).
"""

import math

import numpy as np

MAX_PEOPLE = 64


class FeetExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.state = {}               # id -> dict(x, y, hx, hy, fade, born, gone)
        self.data = self._empty()

    # ------------------------------------------------------------ promoted

    @property
    def Visible(self):
        return [dict(id=k, **{n: round(v, 3) if isinstance(v, float) else v for n, v in s.items()})
                for k, s in self.state.items()]

    def Tick(self):
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        fin = max(float(p.Fadein.eval()), 1e-3)
        fout = max(float(p.Fadeout.eval()), 1e-3)
        vmin = float(p.Minspeed.eval())

        table = op.Tracking.op('null_out_people')
        seen = set()
        for r in table.rows()[1:]:
            try:
                pid = int(r[0].val)
                x, y, vx, vy, age = (float(r[i].val) for i in range(1, 6))
            except ValueError:
                continue
            seen.add(pid)
            s = self.state.get(pid)
            if s is None:
                s = self.state[pid] = {'x': x, 'y': y, 'hx': 0.0, 'hy': -1.0, 'fade': 0.0, 'age': 0.0, 'gone': False}
            s['x'], s['y'], s['age'], s['gone'] = x, y, age, False
            speed = math.hypot(vx, vy)
            if speed > vmin:                         # walking: face the walking direction
                s['hx'], s['hy'] = vx / speed, vy / speed
            s['fade'] = min(1.0, s['fade'] + dt / fin)

        for pid in list(self.state):
            if pid in seen:
                continue
            s = self.state[pid]
            s['gone'] = True                         # ghost: stays where it was, fades out
            s['fade'] -= dt / fout
            if s['fade'] <= 0.0:
                del self.state[pid]

        self.data = self._pack()
        self.ownerComp.op('script_feetdata').cook(force=True)

    def OnCook(self, scriptOp):
        scriptOp.copyNumpyArray(self.data)

    # ------------------------------------------------------------ internal

    @staticmethod
    def _empty():
        a = np.zeros((2, MAX_PEOPLE, 4), np.float32)
        a[1, :, 0] = -1.0
        return a

    def _pack(self):
        a = self._empty()
        items = sorted(self.state.items())[:MAX_PEOPLE]
        for i, (pid, s) in enumerate(items):
            a[0, i] = (s['x'], s['y'], s['hx'], s['hy'])
            a[1, i] = (max(s['fade'], 0.0), s['age'], float(pid), 0.0)
        # copyNumpyArray needs one plain contiguous float32 block (np.zeros already is)
        return np.ascontiguousarray(a, dtype=np.float32)
