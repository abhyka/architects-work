"""TouchExt.py - /touch/TouchExt (extension on the touch COMP, op.Touch)

F3 touch detection. Whatever the source, it writes ONE table (docs/contracts.md):

  null_out_touch   id, touched, held
                   one row per keystone, in config order (op.Config null_out_keystones);
                   touched 0/1; held = seconds since the current touch started (0 if not)

Sources, combined (any of them touching = touched):
  Keyboard - keys listed in Keys ("1 2 3 4" by default) map in order to the keystones:
             first key = first keystone. Only while TouchDesigner has keyboard focus.
  Random   - keystones get touched by themselves now and then (Random Touches/min,
             Random Hold s), so F4 combinations can be tested without anyone.
  OSC      - the show input from the ESP32s: any OSC In channel ending in
             "<id>/touch" (e.g. /keystone/K1/touch) > 0.5 counts as touched.

Promoted: Tick() (every frame), Touched (list of touched ids), Reset().
"""

import random


class TouchExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.rng = random.Random(11)
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        self.held = {}            # id -> seconds held (only while touched)
        self.random_until = {}    # id -> time until which a random touch lasts
        self.time = 0.0
        self._write([])

    @property
    def Touched(self):
        return sorted(self.held)

    def Tick(self):
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        self.time += dt
        ids = [r[0].val for r in op.Config.op('null_out_keystones').rows()[1:]]

        touched = set()
        if p.Keyboard.eval():
            touched |= self._keyboard(ids)
        if p.Random.eval():
            touched |= self._random(ids, dt)
        if p.Osc.eval():
            touched |= self._osc(ids)

        for k in list(self.held):
            if k not in touched:
                del self.held[k]
        for k in touched:
            self.held[k] = self.held.get(k, -dt) + dt     # 0 on the first frame of a touch
        self._write(ids)

    # ------------------------------------------------------------ sources

    def _keyboard(self, ids):
        kb = self.ownerComp.op('keyboardin_keys')
        out = set()
        if kb is None:
            return out
        for i, ch in enumerate(kb.chans()):
            if i < len(ids) and ch.eval() > 0.5:
                out.add(ids[i])
        return out

    def _random(self, ids, dt):
        p = self.ownerComp.par
        rate = float(p.Randomrate.eval()) / 60.0          # touches per second, all keystones together
        hold = float(p.Randomhold.eval())
        r = self.rng
        if ids and r.random() < rate * dt:
            k = ids[r.randrange(len(ids))]
            self.random_until[k] = self.time + hold * r.uniform(0.5, 1.5)
        return {k for k, t in self.random_until.items() if t > self.time and k in ids}

    def _osc(self, ids):
        osc = self.ownerComp.op('oscin_keystones')
        out = set()
        if osc is None:
            return out
        for ch in osc.chans():
            name = ch.name.replace('\\', '/')
            for k in ids:
                if name.endswith(k + '/touch') and ch.eval() > 0.5:
                    out.add(k)
        return out

    # ------------------------------------------------------------ output

    def _write(self, ids):
        t = self.ownerComp.op('table_touch')
        if t is None:
            return
        t.clear()
        t.appendRow(['id', 'touched', 'held'])
        for k in ids:
            on = k in self.held
            t.appendRow([k, int(on), round(self.held[k], 3) if on else 0])
