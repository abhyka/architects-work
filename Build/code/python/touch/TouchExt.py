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
  Serial   - the same messages as text lines over a USB cable (keystone firmware with
             USE_WIFI = false): "/keystone/K1/touch 1", "/keystone/K1/value 0.420", read by
             serial_keystones (Serial Port) and serial_keystones2 (Serial Port 2; 1 Dec: one
             keystone per ESP32, two boards on a USB hub), 115200, each with its own 2 s timeout.
             Close the Arduino Serial Monitor first:
             only one program can hold the port. Off by default for the same reason.

Reconnect (16 Dec 2026): a board that is unplugged and plugged in again leaves its Serial DAT on
the dead connection, without a warning. When a board's port is there but has been silent for
SILENT seconds, _reconnect closes and reopens its Serial DAT (same as Serial off / on).

Promoted: Tick() (every frame), Touched (list of touched ids), Reset(), SerialLine(text, src)
(called by serial_callbacks for every received line), SerialValues (id -> 0..1 strength),
SerialEvents (last touched / released lines from the board, for debugging).
"""

import os
import random

SERIALS = ('serial_keystones', 'serial_keystones2')
SILENT = 4.0            # s without any line before a board counts as dead (it prints 4 lines per second)
CLOSED = 0.5            # s the port stays closed before it opens again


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
        self.serial_touch = {}    # port -> {id -> 0/1}, last /keystone/<id>/touch line per cable
        self.SerialValues = {}    # id -> 0..1, last /keystone/<id>/value line
        self.SerialEvents = []    # last 20 'K1 TOUCHED' / 'K1 released ...' lines, with time
        self.reopen_at = {}       # Serial DAT -> when to open it again (while closed by _reconnect)
        self.tried = {}           # Serial DAT -> when it was last opened
        self._openAll()
        self.serial_seen = {}     # port -> self.time of its last line of any kind (boards print 4/s)
        self._write([])

    def SerialLine(self, text, src='serial_keystones'):
        self.serial_seen[src] = self.time
        line = str(text).strip()
        if ' TOUCHED' in line or ' released' in line:
            self.SerialEvents = (self.SerialEvents + ['%.1f  %s' % (self.time, line)])[-20:]
        parts = line.split()
        if len(parts) != 2 or not parts[0].startswith('/keystone/'):
            return                                    # tuning lines etc. from the firmware
        addr = parts[0].split('/')                    # ['', 'keystone', 'K1', 'touch']
        if len(addr) != 4:
            return
        try:
            v = float(parts[1])
        except ValueError:
            return
        if addr[3] == 'touch':
            self.serial_touch.setdefault(src, {})[addr[2]] = v > 0.5
        elif addr[3] == 'value':
            self.SerialValues[addr[2]] = v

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
        self._reconnect(p.Serial.eval())
        for src in list(self.serial_touch):           # per board (1 Dec: one keystone per board)
            if p.Serial.eval() and self.time - self.serial_seen.get(src, -1e9) < 2.0:
                touched |= {k for k in ids if self.serial_touch[src].get(k)}
            else:                                     # off, unplugged or re-flashing: forget
                for k in self.serial_touch.pop(src):
                    self.SerialValues.pop(k, None)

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

    # ------------------------------------------------------------ reconnect

    def _openAll(self):
        for n in SERIALS:                              # back to 'active follows the Serial toggle'
            o = self.ownerComp.op(n)
            if o is not None and o.par.active.mode != ParMode.EXPRESSION:
                o.par.active.mode = ParMode.EXPRESSION

    def _reconnect(self, on):
        for n in SERIALS:
            o = self.ownerComp.op(n)
            if o is None:
                continue
            if n in self.reopen_at:                    # closed a moment ago: open it again
                if self.time >= self.reopen_at[n]:
                    del self.reopen_at[n]
                    self.tried[n] = self.time
                    o.par.active.mode = ParMode.EXPRESSION
                continue
            last = max(self.serial_seen.get(n, 0.0), self.tried.get(n, 0.0))
            if not on:
                self.tried[n] = self.time              # Serial just switched on: give it SILENT seconds
            elif self.time - last > SILENT:
                self.tried[n] = self.time
                if os.path.exists(o.par.port.eval()):  # no board on this port: nothing to open
                    o.par.active = False
                    self.reopen_at[n] = self.time + CLOSED
                    self.SerialEvents = (self.SerialEvents + ['%.1f  %s silent: reconnecting' % (self.time, n)])[-20:]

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
