"""ClockExt.py - /growth/ClockExt (second extension on the growth COMP, op.Growth)

P3 of docs/td-port-plan-v2-v4.md: all timing for the baked network. The renderers get no
Python per frame; they read the CHOPs + textures below. Ported from the prototype's cycle(),
signalFromHub() and computeG() (reference/volumetric-mycelium.html).

1. Idle cycle (growT in birth units; a point shows once growT >= its birth). With Scatter
   off (default since 25 Nov, Halim) it is grow -> hold -> shrink -> next network:
     grow    growT rises at Speed per second until max_birth + 0.5
     hold    Hold Time s ("breathing")
     scatter Scatter Time s (v4 particles drift off; scatter eases to 1)
     gather  Gather Time s (scatter eases back to 0)
     hold    Hold Time s
     shrink  growT falls at Speed x Shrink Factor; at 0 the next network of the bank loads
             (Cycle Bank) and it grows again.
   Auto off = it stays where it is (pulses still work). The prototype's own auto cycle never
   reaches shrink (after gather it scatters again); here the second hold always shrinks.
2. Signals: a wave from one hub running along the grown network. In hold, every Signal
   Min..Max s from a random grown hub; and from a keystone the moment it is touched (the
   keystones are hubs 0..K-1). Each signal computes G (distance from the source, birth units)
   for every line vertex and dot once (signal_g.py) -> textures sig_lines / sig_dots.
   Shader uniform, as the prototype: sig = (t*1.6, t*1.6-1.8, t*1.6-3.6, exp(-t*0.07)):
   three wave fronts in birth units + a fading amplitude.
3. Strand clocks: one per baked keystone pair strand, from op.Network connections:
     reach a -> b, strength s   ga = s * T      (grows from a; Single Reach caps s at 0.5)
     pair a - b,  strength s    ga = gb = s * T / 2   (both ends meet in the middle at 1)
   A strand point shows where sA <= ga or sB <= gb (-1 = nothing). Release shrinks it back.
   Smoothing: while a pair grows, neither side pulls back (a reach that turns into a pair
   keeps its half); otherwise a side slides back at most at op.Network Shrink Speed.

Outputs:
  null_out_clock   (CHOP, 1 sample)  grow_t, max_birth, mode (0 grow 1 hold 2 scatter
                   3 gather 4 shrink), mode_time, scatter, sig_t, sig0, sig1, sig2, sig_amp,
                   sig_hub, signals (count), seed, time (s, wraps hourly), hx hy hz (meta_H),
                   level (music), sig_beat (sprout the signal came from, -1), beats (active),
                   bass, beat_count
  null_out_strands (CHOP, 1 sample per strand, strand_pairs order) ga, gb, T, strength
  null_out_sig_lines / null_out_sig_dots (TOP, via GrowthExt) G start, G end / G per dot

4. Beats (Beats page): every beat (music bass beats, a metronome, or Beat Now) starts a
   baked beat sprout (network_gen.beat_sprout: a new node at a random point in the volume
   reaching out to its nearest hubs) and a signal from it. Clocks as the prototype's
   touches: g grows 1.6 / s to its max, after Beat Life it shrinks 1.5 / s.
   null_out_beats (CHOP, 1 sample per sprout): g (-1 = not active).

Promoted: Tick() (every frame, execute_clock), SetMode(name), Signal(hub), FireBeat(k), Regrow(),
Clock (dict), Strands (list), OnCookChop(scriptOp), OnLoad().
"""

import math
import os
import random
import sys

import numpy as np

_HERE = os.path.join(project.folder, 'code', 'python', 'growth')
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from signal_g import NEVER, SignalG  # noqa: E402

MODES = ('grow', 'hold', 'scatter', 'gather', 'shrink')
CLOCK_CHANS = ('grow_t', 'max_birth', 'mode', 'mode_time', 'scatter', 'sig_t', 'sig0', 'sig1',
               'sig2', 'sig_amp', 'sig_hub', 'signals', 'seed', 'time', 'hx', 'hy', 'hz',
               'level', 'sig_beat', 'beats', 'bass', 'beat_count')
TIME_WRAP = 3600.0      # 'time' wraps every hour (keeps float precision for the shaders)
WIDTH = 1024


class ClockExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.mode, self.mode_t = 'grow', 0.0
        self.grow_t = 0.0
        self.scat, self.scat_target = 0.0, 0.0
        self.scattered = False          # the hold after gather shrinks
        self.sig_t, self.sig_hub, self.sig_cool, self.signals = -1.0, -1, 2.0, 0
        self.strands = []               # dicts: a, b, T, ga, gb, strength
        self.time = 0.0                 # running time for the shaders (wraps at TIME_WRAP)
        self.beats = []                 # active beat sprouts: dicts k, life, g
        self.beat_g = np.zeros(0, np.float32)
        self.sig_beat = -1              # the beat sprout the current signal started from
        self.level = self.bass = self.bass_avg = 0.0
        self.beat_cool = self.metro_t = 0.0
        self.beat_count = 0
        self.sg = None
        self._file = None               # the network file the clock was set up for
        self._touched = set()

    def onInitTD(self):
        self.OnLoad()

    # ------------------------------------------------------------ promoted

    @property
    def Clock(self):
        s = self._sigvec()
        return {'grow_t': self.grow_t, 'max_birth': self._max_birth(), 'mode': self.mode,
                'mode_time': self.mode_t, 'scatter': self.scat, 'sig_t': self.sig_t,
                'sig': s[:3], 'sig_amp': s[3], 'sig_hub': self.sig_hub, 'signals': self.signals}

    @property
    def Strands(self):
        return [{k: v for k, v in s.items() if k != 'pair'} for s in self.strands]

    def OnLoad(self):
        """A network was (re)loaded: start growing it from 0, no signal, fresh strand list."""
        a = self._arrays()
        self._file = self._info_file()
        self.sg = SignalG(a) if a and 'v_edge' in a else None
        self.grow_t, self.mode, self.mode_t = 0.0, 'grow', 0.0
        self.scat = self.scat_target = 0.0
        self.scattered = False
        self.sig_t, self.sig_hub, self.sig_cool = -1.0, -1, 2.0
        self.strands = []
        self.beats = []
        self.beat_g = np.full(len(a.get('beat_pt', ())) if a else 0, -1.0, np.float32)
        self.sig_beat = -1
        if a and 'strand_pairs' in a:
            for (pa, pb), T in zip(a['strand_pairs'], a['strand_T']):
                self.strands.append({'a': str(pa), 'b': str(pb), 'T': float(T),
                                     'ga': -1.0, 'gb': -1.0, 'strength': 0.0, 'pair': 0.0})
        self._clearSignal()
        self._cookChops()

    def SetMode(self, name):
        if name not in MODES:
            raise ValueError('mode must be one of %s' % (MODES,))
        if name == 'scatter' and self.mode == 'grow':
            self.grow_t = self._max_birth()          # as the prototype's Scatter button
        self.mode, self.mode_t = name, 0.0
        if name == 'hold' and not self.scattered:
            self.scat_target = 0.0

    def Regrow(self):
        """Next network of the bank (or the same one with Cycle Bank off), growing from 0."""
        G = self.ownerComp
        if G.par.Cyclebank.eval():
            G.Next()          # -> GrowthExt.Load -> OnLoad
        else:
            G.Load()

    def Signal(self, hub):
        """A signal from one hub (index): G for every vertex / dot, then the wave starts."""
        if self.sg is None or not (0 <= hub < self.sg.n_hubs):
            return False
        G, GD = self.sg.compute(self.sg.hub_dist([int(hub)]))
        self._setSig(G, GD)
        self.sig_t, self.sig_hub, self.sig_beat = 0.0, int(hub), -1
        self.signals += 1
        return True

    def FireBeat(self, k=None):
        """Start beat sprout k (or a random one whose hubs have grown): it grows from its
        point out to the network (the prototype's touchNet), and its signal floods the
        network from there. Too many at once: the oldest starts shrinking."""
        a = self._arrays()
        bp, bc, dR = a.get('beat_pt'), a.get('beat_conn'), a.get('dR')
        if bp is None or not len(bp) or dR is None:
            return -1
        active = {b['k'] for b in self.beats}
        if k is None:
            ok = [i for i in range(len(bp)) if i not in active
                  and all(dR[int(h)] <= self.grow_t + .01 for h in bc[i, 0::2] if h >= 0)]
            if not ok:
                return -1
            k = random.choice(ok)
        p = self.ownerComp.par
        growing = [b for b in self.beats if b['life'] < float(p.Beatlife.eval())]
        if len(growing) >= int(p.Maxbeats.eval()):
            oldest = min(growing, key=lambda b: -b['life'])
            oldest['life'] = float(p.Beatlife.eval())          # start shrinking
        self.beats.append({'k': int(k), 'life': 0.0, 'g': 0.0, 'max': float(bp[k, 3])})
        self.beat_count += 1
        if p.Beatsignal.eval() and self.sg is not None:
            init = {int(h): float(T) for h, T in zip(bc[k, 0::2], bc[k, 1::2]) if h >= 0}
            G, GD = self.sg.compute(self.sg.hub_dist(init))
            self._setSig(G, GD)
            self.sig_t, self.sig_hub, self.sig_beat = 0.0, -1, int(k)
            self.signals += 1
        return int(k)

    def Tick(self):
        p = self.ownerComp.par
        if self._info_file() != self._file:      # loaded without us (e.g. start-up order)
            self.OnLoad()
        dt = min(max(absTime.stepSeconds, 1e-4), 0.05)
        self.time = (self.time + dt) % TIME_WRAP
        self._cycle(dt, p)
        self._signals(dt, p)
        self._beats(dt, p)
        self._strandClocks(dt)
        self._cookChops()

    def OnCookChop(self, scriptOp):
        scriptOp.clear()
        if scriptOp.name == 'script_clock':
            s = self._sigvec()
            H = self._arrays().get('meta_H', (2.0, 0.6, 2.0))
            vals = (self.grow_t, self._max_birth(), MODES.index(self.mode), self.mode_t, self.scat,
                    self.sig_t, s[0], s[1], s[2], s[3], self.sig_hub, self.signals,
                    int(self.ownerComp.par.Seed.eval()), self.time, H[0], H[1], H[2],
                    self.level, self.sig_beat, len(self.beats), self.bass, self.beat_count)
            scriptOp.numSamples = 1
            for name, v in zip(CLOCK_CHANS, vals):
                scriptOp.appendChan(name).vals = [float(v)]
        elif scriptOp.name == 'script_beats':
            n = len(self.beat_g)
            scriptOp.numSamples = max(n, 1)
            scriptOp.appendChan('g').vals = self.beat_g.tolist() if n else [-1.0]
        else:                                        # script_strands
            n = len(self.strands)
            scriptOp.numSamples = max(n, 1)
            for k in ('ga', 'gb', 'T', 'strength'):
                c = scriptOp.appendChan(k)
                c.vals = [s[k] for s in self.strands] if n else [-1.0]

    # ------------------------------------------------------------ the cycle

    def _cycle(self, dt, p):
        sp = float(p.Speed.eval())
        auto = bool(p.Auto.eval())
        mb = self._max_birth()
        m = self.mode
        if m == 'grow':
            self.grow_t += dt * sp
            if self.grow_t >= mb + 0.5:
                self.grow_t = mb + 0.5
                self.SetMode('hold')
        elif m == 'shrink':
            self.grow_t -= dt * sp * float(p.Shrinkfactor.eval())
            if self.grow_t <= 0:
                self.grow_t = 0.0
                if auto:
                    self.Regrow()                    # resets to grow
                    return
        elif m == 'hold':
            self.mode_t += dt
            if auto and self.mode_t > float(p.Holdtime.eval()):
                self.SetMode('shrink' if (self.scattered or not p.Scatter.eval()) else 'scatter')
        elif m == 'scatter':
            self.scat_target = 1.0
            self.mode_t += dt
            if auto and self.mode_t > float(p.Scattertime.eval()):
                self.SetMode('gather')
        elif m == 'gather':
            self.scat_target = 0.0
            self.scattered = True
            self.mode_t += dt
            if self.mode_t > float(p.Gathertime.eval()):
                self.SetMode('hold')
        if self.mode in ('grow', 'shrink'):
            self.mode_t += dt
        ease = 1 - math.exp(-dt * (0.9 if self.scat_target > self.scat else 1.4))
        self.scat += (self.scat_target - self.scat) * ease

    # ------------------------------------------------------------ signals

    def _signals(self, dt, p):
        if self.sig_t >= 0:
            self.sig_t += dt
        # a keystone touched just now -> a signal from its hub (keystones = hubs 0..K-1)
        touched = set()
        t = op.Touch.op('null_out_touch') if hasattr(op, 'Touch') else None
        if t is not None:
            touched = {r[0].val for r in t.rows()[1:] if r[1].val == '1'}
        new = touched - self._touched
        self._touched = touched
        if new and p.Touchsignal.eval():
            ids = [str(k) for k in self._arrays().get('keystone_ids', [])]
            for kid in sorted(new):
                if kid in ids:
                    self.Signal(ids.index(kid))
                    self.sig_cool = random.uniform(float(p.Signalmin.eval()), float(p.Signalmax.eval()))
        # idle signals while holding
        self.sig_cool -= dt
        if p.Signals.eval() and self.mode == 'hold' and self.sig_cool <= 0:
            self.sig_cool = random.uniform(float(p.Signalmin.eval()), float(p.Signalmax.eval()))
            dR = self._arrays().get('dR')
            if dR is not None:
                born = [i for i, d in enumerate(dR) if d <= self.grow_t]
                if born:
                    self.Signal(random.choice(born))

    # ------------------------------------------------------------ beats

    def _beats(self, dt, p):
        """Beat source: music (bass beats as the prototype: bass above Threshold x its
        running average + Floor, with a cooldown), metronome (BPM), or off. Every beat
        fires a beat sprout. Also the music level (prototype: bass * .6 + mid * .8)."""
        src = p.Beatsource.eval()
        fire = False
        self.beat_cool -= dt
        if src == 'music':
            gain = float(p.Audiogain.eval())
            b = self._band('null_bass') * gain
            m = self._band('null_mid') * gain
            self.bass = b
            self.level += ((b * .6 + m * .8) - self.level) * .2
            self.bass_avg += (b - self.bass_avg) * .03
            if b > self.bass_avg * float(p.Beatthreshold.eval()) + float(p.Beatfloor.eval()):
                fire = True
        else:
            self.bass = 0.0
            self.level += (0 - self.level) * .05
            if src == 'metronome':
                self.metro_t += dt
                per = 60.0 / max(float(p.Bpm.eval()), 1.0)
                if self.metro_t >= per:
                    self.metro_t -= per
                    fire = True
        if fire and self.beat_cool <= 0:
            self.beat_cool = float(p.Beatcooldown.eval())
            self.FireBeat()
        # beat clocks, as the prototype's touches: grow 1.6 / s, shrink 1.5 / s after Beat Life
        life = float(p.Beatlife.eval())
        keep = []
        for b in self.beats:
            b['life'] += dt
            if b['life'] < life:
                b['g'] = min(b['life'] * 1.6, b['max'] + .3)
            else:
                b['g'] = max(0.0, b['g'] - 1.5 * dt)
            if b['life'] >= life and b['g'] <= 0:
                if self.sig_beat == b['k']:
                    self.sig_beat = -1
                continue
            keep.append(b)
        self.beats = keep
        self.beat_g[:] = -1.0
        for b in self.beats:
            self.beat_g[b['k']] = b['g']

    def _band(self, name):
        """RMS level of one audio band (null_bass / null_mid), averaged over its channels."""
        c = self.ownerComp.op(name)
        if c is None or not c.numChans:
            return 0.0
        return sum(float(ch[0]) for ch in c.chans()) / c.numChans

    def _sigvec(self):
        t = self.sig_t
        if t < 0:
            return (0.0, 0.0, 0.0, 0.0)
        return (t * 1.6, t * 1.6 - 1.8, t * 1.6 - 3.6, math.exp(-t * 0.07))

    # ------------------------------------------------------------ strand clocks

    def _strandClocks(self, dt):
        """Targets from the connections, then: a side never pulls back while a pair on that
        strand is growing (a reach that becomes a pair keeps its half), and otherwise slides
        back at most at Network Shrink Speed (no jumps when a reach / pair ends)."""
        conns = {}
        t = op.Network.op('null_out_connections') if hasattr(op, 'Network') else None
        if t is not None:
            for r in t.rows()[1:]:
                conns.setdefault((r[0].val, r[1].val), []).append((r[2].val, float(r[3].val)))
        try:
            shrink = float(op.Network.par.Shrinkspeed.eval())
        except Exception:
            shrink = 0.5
        for s in self.strands:
            T = s['T']
            ta = tb = 0.0
            st = pair = 0.0
            for (x, y), flip in (((s['a'], s['b']), False), ((s['b'], s['a']), True)):
                for kind, v in conns.get((x, y), []):
                    st = max(st, v)
                    if kind == 'pair':
                        pair = max(pair, v)
                        ta, tb = max(ta, v * T / 2), max(tb, v * T / 2)
                    elif flip:
                        tb = max(tb, v * T)
                    else:
                        ta = max(ta, v * T)
            growing = pair > 0 and pair >= s.get('pair', 0.0)
            s['pair'] = pair
            for side, target in (('ga', ta), ('gb', tb)):
                prev = s[side]
                if growing:
                    g = max(target, prev)
                else:
                    g = max(target, prev - shrink * T * dt)
                s[side] = g if g > 0 else -1.0
            s['strength'] = st

    # ------------------------------------------------------------ helpers

    def _arrays(self):
        try:
            return self.ownerComp.Arrays
        except Exception:
            return {}

    def _info_file(self):
        try:
            return self.ownerComp.Info.get('file')
        except Exception:
            return None

    def _max_birth(self):
        mb = self._arrays().get('max_birth')
        return float(mb) if mb is not None else 0.0

    def _clearSignal(self):
        a = self._arrays()
        n = len(a.get('lines_a', ()))
        m = len(a.get('dots_a', ()))
        self._setSig(np.full((n, 2), NEVER), np.full(m, NEVER))

    def _setSig(self, G, GD):
        ge = self.ownerComp.ext.GrowthExt
        lines = np.zeros((len(G), 4), np.float32)
        lines[:, :2] = G
        dots = np.zeros((len(GD), 4), np.float32)
        dots[:, 0] = GD
        ge.SetImage('sig_lines', lines)
        ge.SetImage('sig_dots', dots)

    def _cookChops(self):
        for n in ('script_clock', 'script_strands', 'script_beats'):
            o = self.ownerComp.op(n)
            if o is not None:
                o.cook(force=True)
