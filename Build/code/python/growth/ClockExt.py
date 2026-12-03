"""ClockExt.py - /growth/ClockExt (second extension on the growth COMP, op.Growth)

P3 of docs/td-port-plan-v2-v4.md: all timing for the baked network. The renderers get no
Python per frame; they read the CHOPs below. Ported from the prototype's cycle()
(reference/volumetric-mycelium.html). Signal waves, music beats and beat sprouts were
removed on 25 Nov 2026 (Halim: they don't work for our case; see docs/decisions.md).

1. Idle cycle (growT in birth units; a point shows once growT >= its birth). Since 25 Nov
   (Halim: fade, don't shrink) growT just keeps running at Speed: every part of the web
   fades out Lifetime after its birth (over Fade Length), so the fade sweeps through the
   network in the order it grew; once the last tip has faded (growT = max_birth + Lifetime
   + Fade Length) the next network of the bank grows (Cycle Bank). mode: grow (growT <
   max_birth), hold, fade (growT > Lifetime). Auto off = it grows and stays (no fade).
   Scatter (v4: particles drift apart) is only a manual effect now (Scatter / Gather).
2. Strand clocks: one per baked keystone pair strand, from op.Network connections:
     reach a -> b, strength s   ga = s * T      (grows from a; Single Reach caps s at 0.5)
     pair a - b,  strength s    ga = gb = s * T / 2   (both ends meet in the middle at 1)
   A strand point shows where sA <= ga or sB <= gb (-1 = nothing). Release shrinks it back.
   Smoothing: while a pair grows, neither side pulls back (a reach that turns into a pair
   keeps its half); otherwise a side slides back at most at op.Network Shrink Speed.
3. Visitor strands (Visitors page): the baked strands ('V000', 'H<hub>') ... start on a
   grid across the interaction zone (visitor_anchors, every 0.33 m, at the visitors'
   feet) and run across the canvas edge into the web. Every tracked person
   (op.Tracking null_out_people, floor metres) claims the grid point under their feet
   (they only switch when another point is Follow Margin m closer). A claimed strand grows
   from the feet at Visitor Speed (birth units / s) and keeps growing while they stay, up
   to its hub. Unclaimed it keeps its length and FADES OUT over Fade Time s (Halim, 25 Nov:
   fade instead of shrink), then resets; claimed again while fading, it fades back in and
   grows on. ga = grown length, strength = ga / T, fade = opacity 0..1.
   Feet ring (Halim, 25 Nov): every person gets a ring of mycelium around their feet (a
   random baked variant, network_gen.feet_ring) that FOLLOWS THEM smoothly (Ring Follow)
   and turns so its front points along their branch. It grows once, from the back around
   both sides at Ring Speed; when the halves meet at the front their branch starts there
   (the part inside the ring is hidden: hide = ring radius / VEL0). The branch's base is
   dragged along with the person (null_out_strandoff: offset person - grid point, fading
   out over Drag Length m along the branch), so ring and branch stay joined while they
   walk; only when they move Follow Margin past another grid point does a new branch grow
   from the ring (the old one fades). A person who leaves: their ring fades where they
   were. null_out_rings_a / _b (RING_SLOTS samples, newest first): x y z angle / variant g
   fade active.
   3 Dec (Halim: "remove the circles around the feet; branches from your position toward the
   canvas, constantly"): with Feet Rings off (default) there are no rings. Each person claims
   the Branches nearest grid points (not taken by someone nearer), every frame, with only
   Follow Margin of hysteresis. Each claimed strand's base sits exactly at the person (offset
   person - grid point, faded out over Drag Length along it) and it LOOPS: grows from the
   person at Visitor Speed up to Reach x its length, fades out over Loop Fade s, starts again
   from 0, the person's branches staggered over the loop, so new branches keep leaving the
   person toward the canvas while they stand there. Unclaimed: fades where it is (Fade Time).

Outputs:
  null_out_clock   (CHOP, 1 sample)  grow_t, max_birth, mode (0 grow 1 hold 2 fade),
                   mode_time, scatter, seed, time (s, wraps hourly),
                   hx hy hz (meta_H, container half size), visitors (claimed anchors),
                   ring_seg ring_dot (feet ring block sizes, for render_feet), fx fy fz (v4 field
                   cells), npts (skeleton points, v4 bound particles), life fade_len (birth
                   units: a part of the web fades from age life to life + fade_len)
  null_out_strands (CHOP, 1 sample per strand, strand_pairs order: keystone pairs, then
                   visitor strands) ga, gb, fade (opacity, 1 for keystone strands), hide
                   (birth units hidden from end a: the part inside a feet ring), T, strength
  null_out_strandoff (CHOP, 1 sample per strand) ox, oz (base offset, m), drag (birth units
                   over which it fades out along the strand), pad
  null_out_dust    (CHOP, DUST_SLOTS samples) dust slots for the strands that are grown now
                   (most grown first): start (first main-strand segment in the strand
                   textures), nseg (main-strand segments; stored 3x, so segment j is at
                   start + 3j), strand (index), active (0/1). Drawn by render_feet mat_strandparts.

Promoted: Tick() (every frame, execute_clock), SetMode(name), FadeNow(), Regrow(), Clock (dict),
Strands (list), OnCookChop(scriptOp), OnLoad().
"""

import math

import numpy as np

MODES = ('grow', 'hold', 'fade')
CLOCK_CHANS = ('grow_t', 'max_birth', 'mode', 'mode_time', 'scatter', 'seed', 'time',
               'hx', 'hy', 'hz', 'visitors', 'ring_seg', 'ring_dot', 'fx', 'fy', 'fz', 'npts',
               'life', 'fade_len')
TIME_WRAP = 3600.0      # 'time' wraps every hour (keeps float precision for the shaders)
DUST_SLOTS = 16         # strands that can carry dust at once (render_feet draws 3000 specks each)
RING_SLOTS = 12         # feet rings on screen at once (render_feet mat_rings / mat_ringdots)
VEL0 = 0.55             # network_gen: metres per birth unit


class ClockExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.mode, self.mode_t = 'grow', 0.0
        self.grow_t = 0.0
        self.scat, self.scat_target = 0.0, 0.0
        self.strands = []               # dicts: a, b, T, ga, gb, strength
        self.time = 0.0                 # running time for the shaders (wraps at TIME_WRAP)
        self._file = None               # the network file the clock was set up for
        self.claims = {}                # person id -> visitor strand index (in self.strands)
        self.main = []                  # per strand: (first main segment, main segment count)
        self.people = {}                # person id -> feet ring state (follows them)
        self._angles = {}               # visitor strand index -> ring angle toward it
        self._serial = 0

    def onInitTD(self):
        self.OnLoad()

    # ------------------------------------------------------------ promoted

    @property
    def Clock(self):
        return {'grow_t': self.grow_t, 'max_birth': self._max_birth(), 'mode': self.mode,
                'mode_time': self.mode_t, 'scatter': self.scat, 'time': self.time}

    @property
    def Strands(self):
        return [{k: v for k, v in s.items() if k not in ('pair', 'visitor', 'ox', 'oz')} for s in self.strands]

    def OnLoad(self):
        """A network was (re)loaded: start growing it from 0, fresh strand list."""
        a = self._arrays()
        self._file = self._info_file()
        self.grow_t, self.mode, self.mode_t = 0.0, 'grow', 0.0
        self.scat = self.scat_target = 0.0
        self.strands = []
        self.claims = {}
        self.people = {}
        self._angles = {}
        self.main = self._mainRuns(a)
        if a and 'strand_pairs' in a:
            for (pa, pb), T in zip(a['strand_pairs'], a['strand_T']):
                self.strands.append({'a': str(pa), 'b': str(pb), 'T': float(T),
                                     'ga': -1.0, 'gb': -1.0, 'fade': 1.0, 'hide': 0.0, 'strength': 0.0, 'pair': 0.0,
                                     'ox': 0.0, 'oz': 0.0,
                                     'visitor': str(pa).startswith('V')})
        self._cookChops()

    def SetMode(self, name):
        """'scatter' / 'gather' (v4: particles drift apart / come back) or 'grow' (restart the
        growth of this network). The cycle itself (grow, hold, fade) follows grow_t."""
        if name == 'scatter':
            self.scat_target = 1.0
        elif name == 'gather':
            self.scat_target = 0.0
        elif name == 'grow':
            self.grow_t, self.mode, self.mode_t = 0.0, 'grow', 0.0
        elif name not in MODES:
            raise ValueError('mode must be one of %s, scatter or gather' % (MODES,))

    def FadeNow(self):
        """Skip ahead so the web starts fading now (root first), as if Lifetime had passed."""
        life = float(self.ownerComp.par.Lifetime.eval())
        self.grow_t = max(self.grow_t, life, self._max_birth())

    def Regrow(self):
        """Next network of the bank (or the same one with Cycle Bank off), growing from 0."""
        G = self.ownerComp
        if G.par.Cyclebank.eval():
            G.Next()          # -> GrowthExt.Load -> OnLoad
        else:
            G.Load()

    def Tick(self):
        p = self.ownerComp.par
        if self._info_file() != self._file:      # loaded without us (e.g. start-up order)
            self.OnLoad()
        dt = min(max(absTime.stepSeconds, 1e-4), 0.05)
        self.time = (self.time + dt) % TIME_WRAP
        self._cycle(dt, p)
        self._strandClocks(dt)
        self._visitorClocks(dt, p)
        self._cookChops()

    def OnCookChop(self, scriptOp):
        scriptOp.clear()
        if scriptOp.name == 'script_clock':
            H = self._arrays().get('meta_H', (2.0, 0.6, 2.0))
            vals = (self.grow_t, self._max_birth(), MODES.index(self.mode), self.mode_t, self.scat,
                    int(self.ownerComp.par.Seed.eval()), self.time, H[0], H[1], H[2],
                    len(set(self.claims.values())),
                    *(self._arrays().get('ring_block', (0, 0))),
                    *self._fieldDims(), len(self._arrays().get('pts', ())),
                    *self._lifeFade())
            scriptOp.numSamples = 1
            for name, v in zip(CLOCK_CHANS, vals):
                scriptOp.appendChan(name).vals = [float(v)]
        elif scriptOp.name in ('script_rings_a', 'script_rings_b'):
            rows = self._ringSlots()
            scriptOp.numSamples = RING_SLOTS
            names = ('x', 'y', 'z', 'angle') if scriptOp.name.endswith('_a') else ('variant', 'g', 'fade', 'active')
            for c, name in enumerate(names):
                off = 0 if scriptOp.name.endswith('_a') else 4
                scriptOp.appendChan(name).vals = [float(r[off + c]) for r in rows]
        elif scriptOp.name == 'script_strandoff':
            n = len(self.strands)
            drag = float(self.ownerComp.par.Draglength.eval()) / VEL0
            scriptOp.numSamples = max(n, 1)
            for name, vals in (('ox', [s['ox'] for s in self.strands]), ('oz', [s['oz'] for s in self.strands]),
                               ('drag', [drag] * n), ('pad', [0.0] * n)):
                scriptOp.appendChan(name).vals = vals if n else [0.0]
        elif scriptOp.name == 'script_dust':
            grown = sorted((i for i, s in enumerate(self.strands) if s['ga'] > 0 or s['gb'] > 0),
                           key=lambda i: -max(self.strands[i]['ga'], self.strands[i]['gb']))[:DUST_SLOTS]
            rows = [(self.main[i][0], self.main[i][1], i, 1) if i < len(self.main) else (0, 0, i, 0)
                    for i in grown]
            rows += [(0, 0, -1, 0)] * (DUST_SLOTS - len(rows))
            scriptOp.numSamples = DUST_SLOTS
            for c, name in enumerate(('start', 'nseg', 'strand', 'active')):
                scriptOp.appendChan(name).vals = [float(r[c]) for r in rows]
        else:                                        # script_strands
            n = len(self.strands)
            scriptOp.numSamples = max(n, 1)
            for k in ('ga', 'gb', 'fade', 'hide', 'T', 'strength'):
                c = scriptOp.appendChan(k)
                c.vals = [s[k] for s in self.strands] if n else [-1.0]

    # ------------------------------------------------------------ the cycle

    def _cycle(self, dt, p):
        """Idle cycle with a lifetime fade (Halim, 25 Nov: fade, don't shrink). grow_t keeps
        running at Speed; every part of the web shows once grow_t passes its birth and fades
        out Lifetime later (over Fade Length), so the fade sweeps through the network in the
        order it grew. When the last tip has faded the next network grows. Auto off: it grows
        and then stays (no fade)."""
        sp = float(p.Speed.eval())
        mb = self._max_birth()
        life, flen = float(p.Lifetime.eval()), float(p.Fadelength.eval())
        self.grow_t += dt * sp
        if not p.Auto.eval():
            self.grow_t = min(self.grow_t, mb + 0.5)
            self._fade_on = False
        else:
            self._fade_on = True
            if self.grow_t >= mb + life + flen:
                self.Regrow()                        # resets to grow
                return
        m = 'grow' if self.grow_t < mb else ('hold' if self.grow_t < life or not self._fade_on else 'fade')
        if m != self.mode:
            self.mode, self.mode_t = m, 0.0
        self.mode_t += dt
        ease = 1 - math.exp(-dt * (0.9 if self.scat_target > self.scat else 1.4))
        self.scat += (self.scat_target - self.scat) * ease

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
            if s['visitor']:
                continue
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

    # ------------------------------------------------------------ visitor strands + feet rings

    def _visitorClocks(self, dt, p):
        """People -> feet rings (one per person, following them) and visitor strands (one per
        claimed grid point, its base dragged along with the person)."""
        vis = [i for i, s in enumerate(self.strands) if s['visitor']]
        if not vis:
            return
        a = self._arrays()
        anchors = a.get('visitor_anchors')
        canvas = a.get('meta_canvas')
        meta = a.get('ring_meta')
        H = a.get('meta_H', (2.0, 0.6, 2.0))
        present = {}
        if p.Visitors.eval() and anchors is not None and canvas is not None and hasattr(op, 'Tracking'):
            cx, cy, cw, ch = (float(v) for v in canvas[:4])
            margin = float(p.Followmargin.eval())
            seen = {}
            for r in op.Tracking.op('null_out_people').rows()[1:]:
                pid, x, y = r[0].val, float(r[1].val), float(r[2].val)
                X, Z = x - cx - cw / 2, y - cy - ch / 2              # floor -> generator x, z
                d = [math.hypot(float(A[0]) - X, float(A[2]) - Z) for A in anchors[:len(vis)]]
                near = min(range(len(d)), key=d.__getitem__)
                cur = self.claims.get(pid)
                if cur is not None and d[cur] <= d[near] + margin:
                    near = cur                       # stay on the current point
                seen[pid] = near
                present[pid] = (X, Z)
            self.claims = seen
        else:
            self.claims = {}
        up = float(p.Visitorspeed.eval())
        rspeed = float(p.Ringspeed.eval())
        follow = min(1.0, dt * float(p.Ringfollow.eval()))
        turn = min(1.0, dt * 4.0)
        fade_out = dt / max(float(p.Fadetime.eval()), 0.05)
        ring_y = 0.8 * float(H[1])

        if not (hasattr(p, 'Ringson') and p.Ringson.eval()):
            self._streamClocks(dt, p, vis, anchors, present, up, fade_out)
            self._ring_y = ring_y
            return

        # feet rings: one per person, gliding after them
        for pid, (X, Z) in present.items():
            k = self.claims[pid]
            per = self.people.get(pid)
            if per is None:
                import random
                nvar = len(meta) if meta is not None else 1
                self._serial += 1
                v = random.randrange(nvar)
                per = {'x': X, 'z': Z, 'variant': v, 'ring': 0.0, 'fade': 1.0, 'born': self._serial,
                       'R': float(meta[v][1]) if meta is not None else 0.3,
                       'front': float(meta[v][0]) if meta is not None else 0.0,
                       'angle': self._exitAngle(k, anchors), 'alive': True}
                self.people[pid] = per
            per['alive'] = True
            per['x'] += (X - per['x']) * follow
            per['z'] += (Z - per['z']) * follow
            per['fade'] = min(1.0, per['fade'] + dt * 2.0)
            per['ring'] += rspeed * dt
            per['k'] = k
            target = self._exitAngle(k, anchors)                     # turn toward the branch
            da = (target - per['angle'] + math.pi) % (2 * math.pi) - math.pi
            per['angle'] += da * turn
        for pid in list(self.people):
            if pid not in present:                                   # left: fade where they were
                per = self.people[pid]
                per['alive'] = False
                per['fade'] -= fade_out
                if per['fade'] <= 0:
                    del self.people[pid]

        # visitor strands: claimed ones grow from their person's ring, base dragged along
        owner = {per['k']: per for per in self.people.values() if per['alive']}
        for k, i in enumerate(vis):
            s = self.strands[i]
            g = max(s['ga'], 0.0)
            per = owner.get(k)
            if per is not None:
                s['fade'] = min(1.0, s['fade'] + dt * 2.0)
                s['hide'] = per['R'] / VEL0
                s['ox'], s['oz'] = per['x'] - float(anchors[k][0]), per['z'] - float(anchors[k][2])
                if per['ring'] >= per['front']:                      # ring closed: the branch grows
                    g = min(s['T'], max(g, s['hide']) + up * dt)
            elif g > 0:
                s['fade'] -= fade_out                                # keep everything, fade out
                if s['fade'] <= 0:
                    g, s['fade'], s['ox'], s['oz'] = 0.0, 1.0, 0.0, 0.0
            s['ga'] = g if g > 0 else -1.0
            s['gb'] = -1.0
            s['strength'] = g / s['T'] if s['T'] > 0 else 0.0
        self._ring_y = ring_y

    def _streamClocks(self, dt, p, vis, anchors, present, up, fade_out):
        """No rings (3 Dec): each person owns grid strands (the nearest free ones when they
        appear, then kept while they are tracked), bases at the person's live position, each
        strand growing and fading in a loop, staggered, so full branches keep streaming from
        the person toward the canvas and move along with them."""
        nb = max(1, int(p.Branches.eval())) if hasattr(p, 'Branches') else 3
        reach = float(p.Reach.eval()) if hasattr(p, 'Reach') else 1.0
        loopfade = max(float(p.Loopfade.eval()), 0.05) if hasattr(p, 'Loopfade') else 1.0
        self.people = {}                                     # no rings
        # who owns which strand (3 Dec): a person KEEPS their strands while tracked, so the whole
        # set moves with them (base offset = their live position) and keeps growing; only new
        # people / free slots take the nearest free strands
        prev = getattr(self, '_owned', {})                   # strand k -> person id (last frame)
        owned, count = {}, {}
        for k, pid in prev.items():
            if pid in present and count.get(pid, 0) < nb:
                owned[k] = pid
                count[pid] = count.get(pid, 0) + 1
        cand = []
        for pid, (X, Z) in present.items():
            if count.get(pid, 0) >= nb:
                continue
            for k in range(len(vis)):
                if k not in owned:
                    cand.append((math.hypot(float(anchors[k][0]) - X, float(anchors[k][2]) - Z), pid, k))
        cand.sort()
        for d, pid, k in cand:
            if k in owned or count.get(pid, 0) >= nb:
                continue
            owned[k] = pid
            count[pid] = count.get(pid, 0) + 1
        self._owned = owned
        self.claims = {pid: k for k, pid in owned.items()}
        for k, i in enumerate(vis):
            s = self.strands[i]
            T = s['T']
            g = max(s['ga'], 0.0)
            pid = owned.get(k)
            s['hide'] = 0.0
            if pid is not None:
                X, Z = present[pid]
                s['ox'], s['oz'] = X - float(anchors[k][0]), Z - float(anchors[k][2])
                if s.get('loop') is None:                    # newly claimed: join the stagger
                    mine = sorted(kk for kk, q in owned.items() if q == pid)
                    j = mine.index(k) if k in mine else 0
                    s['loop'] = 'wait'
                    s['wait'] = j * (reach * T / max(up, 1e-3) + loopfade) / max(len(mine), 1)
                    if g <= 0:
                        s['fade'] = 1.0
                if s['loop'] == 'wait':
                    s['wait'] -= dt
                    if s['wait'] <= 0:
                        s['loop'], g, s['fade'] = 'grow', 0.0, 1.0
                elif s['loop'] == 'grow':
                    s['fade'] = min(1.0, s['fade'] + dt * 4.0)
                    g = min(reach * T, g + up * dt)
                    if g >= reach * T - 1e-6:
                        s['loop'] = 'fade'
                elif s['loop'] == 'fade':
                    s['fade'] -= dt / loopfade
                    if s['fade'] <= 0:
                        s['loop'], g, s['fade'] = 'grow', 0.0, 0.0
            else:
                s['loop'] = None
                if g > 0:
                    s['fade'] -= fade_out                    # left: fade where it is
                    if s['fade'] <= 0:
                        g, s['fade'], s['ox'], s['oz'] = 0.0, 1.0, 0.0, 0.0
            s['ga'] = g if g > 0 else -1.0
            s['gb'] = -1.0
            s['strength'] = g / T if T > 0 else 0.0

    def _exitAngle(self, k, anchors):
        """Ring angle so its front (local -z) points where visitor strand k leaves a ring of
        ~0.3 m: the main strand point at sA = 0.3 / VEL0, seen from its grid point."""
        if k in self._angles:
            return self._angles[k]
        a = self._arrays()
        sa = a.get('strand_a')
        i = [j for j, s in enumerate(self.strands) if s['visitor']][k]
        st, n = self.main[i] if i < len(self.main) else (0, 0)
        A = anchors[k]
        dx, dz = 0.0, -1.0
        if sa is not None and n:
            seg = sa[st:st + 3 * n:3]
            j = int(np.searchsorted(seg[:, 3], 0.3 / VEL0))
            j = min(max(j, 0), len(seg) - 1)
            dx, dz = float(seg[j, 0] - A[0]), float(seg[j, 2] - A[2])
            L = math.hypot(dx, dz) or 1.0
            dx, dz = dx / L, dz / L
        self._angles[k] = math.atan2(-dx, -dz)                       # local -z -> (dx, dz)
        return self._angles[k]

    def _ringSlots(self):
        """Up to RING_SLOTS rings (newest first): x y z angle, variant g fade active."""
        live = sorted(self.people.values(), key=lambda per: -per['born'])[:RING_SLOTS]
        y = getattr(self, '_ring_y', 0.48)
        rows = [(per['x'], y, per['z'], per['angle'], per['variant'], per['ring'], per['fade'], 1)
                for per in live]
        rows += [(0, 0, 0, 0, 0, -1, 0, 0)] * (RING_SLOTS - len(rows))
        return rows

    # ------------------------------------------------------------ helpers

    @staticmethod
    def _mainRuns(a):
        """(first segment, segment count) of every strand's main path in the strand textures
        (strand_c: index in b, level in a; the main path is stored 3x per segment)."""
        c = a.get('strand_c') if a else None
        if c is None or not len(c):
            return []
        n = int(c[:, 2].max()) + 1
        out = [(0, 0)] * n
        main = c[:, 3] < 0.5
        for k in range(n):
            idx = np.nonzero(main & (np.abs(c[:, 2] - k) < 0.5))[0]
            if len(idx):
                out[k] = (int(idx[0]), len(idx) // 3)
        return out

    def _lifeFade(self):
        """(lifetime, fade length) in birth units for the shaders; a huge lifetime = no fade."""
        p = self.ownerComp.par
        if not getattr(self, '_fade_on', True):
            return (1e6, 1.0)
        return (float(p.Lifetime.eval()), max(float(p.Fadelength.eval()), 0.01))

    def _fieldDims(self):
        f = self._arrays().get('field_a')
        return (f.shape[2], f.shape[1], f.shape[0]) if f is not None and f.ndim == 4 else (0, 0, 0)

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

    def _cookChops(self):
        for n in ('script_clock', 'script_strands', 'script_strandoff', 'script_dust', 'script_rings_a', 'script_rings_b'):
            o = self.ownerComp.op(n)
            if o is not None:
                o.cook(force=True)
