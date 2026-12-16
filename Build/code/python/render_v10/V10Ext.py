"""V10Ext.py - /render_v10/V10Ext (extension on the render_v10 COMP, op.RenderV10)

v10 · hanging mycelium (docs/td-port-plan-v10.md), port of the browser study reference/mycelium-3d.html
with its defaults (Halim, 8 Dec). Two jobs:

1. LOADER (once per network): reads a network .npz baked by code/python/growth/network_v10.py and
   uploads it as float data textures through Script TOPs (script_<name>, OnCookTex):
     seg_p0  start x y z, weight     seg_d0  network distance to K1-K4 at the start
     seg_p1  end x y z, weight       seg_d1  network distance to K1-K4 at the end
     seg_da  distance where a hypha hangs off its strand
     seg_g   growth clock, u at start, u at end, 2 x kind + rnd
   RGBA32F, 1024 wide, texel i = segment i. The interaction zone (study step 8, 9 Dec) follows the canvas in
   the same textures: segments nCanvas .. nCanvas + nZone (table_info rows 'segments' / 'zone'); geo_zone +
   mat_zone draw them in the same render as the canvas (16 Dec: one camera over the whole floor, cropped
   into null_out_v10 and null_out_zone, so the two sections meet without a seam). Bake (pulse) runs network_v10.generate() in TD's Python
   (~3.5 s) for the Seed / Connections / Hyphae / Bottom branches pars, saves and loads it.

2. STATE (every frame, Tick from execute_tick): the study's tick() - touch (hold, flash, ripples,
   routes between held stones), idle lights (breathing; deep dark: a random place per breath), stone
   glow, visitor lights, keystone colours, growth fronts, camera drift. Written into Script CHOPs that
   feed the GLSL MATs' Arrays page (OnCookState): lights (21: x y z intensity + reach k), rips (8), stones (4),
   pairs (6), zstones (3 zone stones: position, colour, ring colour), globals (6 x 4 packed scalars, names in
   code/glsl/render_v10/mat_v10_lines.glsl).

Inputs: op.Touch null_out_touch (K1-K4 = the study's K1-K4, config order) when Touch Input is on;
op.Tracking null_out_people (floor metres) for the visitor lights: each person in the interaction zone carries a
light at their feet that breathes (Visitor light / reach / breath, the study's zone visitors). Press(k) / Release(k) for tests.
"""

import math
import os
import random
import sys

import numpy as np

W = 1024
TEX = ('seg_p0', 'seg_p1', 'seg_d0', 'seg_d1', 'seg_da', 'seg_g')
PAIRS = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
KBASE = [(.36, .56, 1.0), (1.0, .58, .36), (.42, .84, .55), (.7, .5, 1.0)]
ZBASE = [(.38, .85, .8), (1.0, .8, .45), (1.0, .55, .7)]          # zone stones: teal, gold, rose
NL = 21                                                          # lights: 10 idle, 4 stones, 4 visitors, 3 zone stones


def _gen():
    p = os.path.join(project.folder, 'code', 'python', 'growth')
    if p not in sys.path:
        sys.path.insert(0, p)
    import importlib
    import network_v10
    return importlib.reload(network_v10)      # Bake always uses the generator as it is on disk


def ease(v, t, rate, dt):
    v = v + (t - v) * (1 - math.exp(-dt * rate))
    # snap when close: an hour of idle easing otherwise decays into denormals (~1e-322), which the
    # Script CHOPs hand to the shader as NaN, and the shader's NaN guard then drops every line (9 Dec)
    return t if abs(v - t) < 1e-9 else v


def lerp3(a, b, t):
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]


class V10Ext:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.Arrays = {}
        self.Info = {}
        self.T = 0.0
        self._initState()
        try:
            self.Load(cook=False)
        except Exception as e:
            self.Info = {'error': str(e)}
        run("op(%r).CookTextures()" % ownerComp.path, delayFrames=1)

    # ------------------------------------------------------------ loader

    def _path(self, path=None):
        path = path or self.ownerComp.par.Network.eval()
        return path if os.path.isabs(path) else os.path.join(project.folder, path)

    def Load(self, path=None, cook=True):
        full = self._path(path)
        if not os.path.exists(full):
            self.Bake(load=False)
        d = np.load(full)
        f = np.float32
        P, D, Wt, R, G, DA = d['P'].astype(f), d['D'].astype(f), d['W'].astype(f), d['R'].astype(f), d['G'].astype(f), d['DA'].astype(f)
        nC = len(P) // 2
        if 'ZP' in d.files:                          # the zone's segments follow the canvas's in every texture
            P, D, Wt, R, G, DA = (np.concatenate([a, d[k].astype(f)]) for a, k in ((P, 'ZP'), (D, 'ZD'), (Wt, 'ZW'), (R, 'ZR'), (G, 'ZG'), (DA, 'ZDA')))
            self.ZS = [list(map(float, z)) for z in d['ZS']]
        else:
            self.ZS = []
        nZ = len(P) // 2 - nC
        A = {}
        A['seg_p0'] = np.column_stack([P[0::2], Wt[0::2]])
        A['seg_p1'] = np.column_stack([P[1::2], Wt[1::2]])
        A['seg_d0'] = D[0::2]
        A['seg_d1'] = D[1::2]
        A['seg_da'] = DA[0::2]
        A['seg_g'] = np.column_stack([G[0::2, 0], G[0::2, 1], G[1::2, 1], 2 * G[0::2, 2] + R[0::2]])
        self.Arrays = A
        self.pairD = [float(x) for x in d['pairD']]
        self.KS = [list(map(float, k)) for k in d['KS']]
        self.mid = self._meetPoints(P[:nC * 2], D[:nC * 2])
        self.VH = float(self.KS[0][1])
        self.CW, self.CD = _gen().venue(self.ownerComp.par.Venue.eval())[:2]
        self.ZD = _gen().zone_args(self.ownerComp.par.Venue.eval())['ZD']
        self.Info = {'segments': nC, 'zone': nZ, 'file': os.path.relpath(full, project.folder), 'pairD': self.pairD}
        info = self.ownerComp.op('table_info')
        if info is not None:
            info.clear()
            for k, v in (('segments', nC), ('zone', nZ), ('file', self.Info['file'])):
                info.appendRow([k, v])
        if cook:
            self.CookTextures()
        return self.Info

    def _meetPoints(self, P, D):
        """Clear connections: where the two fronts of each stone pair meet (the middle of its route), the
        study's netInfo.mid: canvas vertices weighted by how close they are to the route (da + db = pair
        distance) and to its middle (da = db)."""
        out = []
        for i, (a, b) in enumerate(PAIRS):
            L = self.pairD[i]
            da, db = D[:, a].astype(np.float64), D[:, b].astype(np.float64)
            w = np.exp(-((da + db - L) / .04) ** 2 - ((da - db) / .08) ** 2)
            w[w <= 1e-3] = 0
            sw = w.sum()
            if sw > 0:
                out.append([float(x) for x in (P * w[:, None]).sum(0) / sw])
            else:
                ka, kb = self.KS[a], self.KS[b]
                out.append([(ka[0] + kb[0]) / 2, self.KS[0][1] - .2, (ka[2] + kb[2]) / 2])
        return out

    def Bake(self, load=True):
        g = _gen()
        p = self.ownerComp.par
        cw, cd, vh, ks = g.venue(p.Venue.eval())
        net = g.generate(int(p.Seed), float(p.Hyphae), int(p.Connections), float(p.Bottombranches), KS=ks, VH=vh, CW=cw, CD=cd, edge=float(p.Edgereach),
                         zone=float(p.Zonenetwork), **g.zone_args(p.Venue.eval()))
        out = os.path.join(project.folder, 'code', 'data', 'networks', 'v10', '%s_seed%d.npz' % (p.Venue.eval(), int(p.Seed)))
        g.save_npz(net, out, dict(venue=p.Venue.eval(), seed=int(p.Seed), dens=float(p.Hyphae), conn=int(p.Connections), under=float(p.Bottombranches), edge=float(p.Edgereach), zone=float(p.Zonenetwork)))
        p.Network = os.path.relpath(out, project.folder)
        if load:
            self.Load(out)
        return out

    def CookTextures(self):
        for n in TEX:
            o = self.ownerComp.op('script_' + n)
            if o is not None:
                o.cook(force=True)

    def OnCookTex(self, scriptOp):
        a = self.Arrays.get(scriptOp.name[len('script_'):])
        if a is None or not len(a):
            a = np.zeros((1, 4), np.float32)
        n = len(a)
        rows = max(1, (n + W - 1) // W)
        buf = np.zeros((rows * W, 4), np.float32)
        buf[:n] = a
        scriptOp.copyNumpyArray(buf.reshape(rows, W, 4))

    # ------------------------------------------------------------ state (the study's tick)

    def _initState(self):
        self.held = [False] * 4
        self.hold = [0.0] * 4
        self.age = [99.0] * 4
        self.rip = [0.0] * 4
        self.flash = [0.0] * 4
        self.pairG = [0.0] * 6
        self.pairS = [0.0] * 6
        self.pairF = [0.0] * 6
        self.bandW = [0.0] * 6
        self.gt = [0.0] * 4
        self.rips = []
        self.inv = [0.0] * 4
        self.invP = [0.0] * 4
        self.clear = 1.0 if self.ownerComp.par.Clearconnections else 0.0
        self.mid = getattr(self, 'mid', None)
        self.attract = 0.0
        self.deep = 0.0
        self.color = 0.0
        self.grow = 0.0
        self.touched = set()
        self.pairD = getattr(self, 'pairD', [1.0] * 6)
        self.KS = getattr(self, 'KS', [[0, .95, 0]] * 4)
        self.VH = getattr(self, 'VH', .95)
        self.idle = []
        g = _gen()
        for i in range(10):
            r = g.mulberry32(500 + i)
            L = dict(f=[.02 + r() * .05 for _ in range(6)], ph=[r() * 6.283 for _ in range(6)])
            L.update(bp=r() * 6.283, bk=.75 + r() * .5, base=.7 + r() * .5, pos=[0, .4, 0], rp=None, moved=False)
            self.idle.append(L)
        self.L = [[0.0, -50.0, 0.0, 0.0] for _ in range(NL)]
        self.LK = [1.0] * NL
        self.ZS = getattr(self, 'ZS', [])
        self.zcol = [list(c) for c in ZBASE]
        # zone visitors (one light each, slots 14-17): breathing phase and period from the study
        self.vis = [dict(here=0.0, pos=[0.0, .25, 4.8], last=None, bp=bp, bk=bk) for bp, bk in zip((.3, 2.2, 4.1, 5.3), (1, 1.13, .91, 1.05))]
        self.slot = {}                               # tracking id -> visitor slot
        self.kcol = [list(c) for c in KBASE]
        self.G = [[0.0] * 4 for _ in range(6)]

    def Reset(self):
        self._initState()

    def Press(self, k):
        if self.held[k]:
            return
        others = any(self.held)
        self.held[k] = True
        self.age[k] = 0.0
        self.rip[k] = .6 if others else 1.0
        self.flash[k] = 1.0
        if self.ownerComp.par.Clearconnections:          # clear connections: a touch is a local event
            self._ripple(k, .6, reach=1.0)
        else:
            self._ripple(k, 1.0)

    def _ripple(self, k, amp, at=None, reach=99.0):
        """A spherical wave from stone k (or from a point: at) through the volume, fading out past reach (m)."""
        self.rips.append(dict(k=k, at=at, reach=reach, age=0.0, amp=amp * float(self.ownerComp.par.Ripple)))
        if len(self.rips) > 8:
            self.rips.pop(0)

    def Release(self, k):
        self.held[k] = False

    def _touchInput(self):
        t = getattr(op, 'Touch', None)
        t = t.op('null_out_touch') if t is not None else None
        if t is None:
            return
        now = set()
        for i, row in enumerate(t.rows()[1:5]):
            if row[1].val == '1':
                now.add(i)
                if i not in self.touched:
                    self.Press(i)
        for i in self.touched - now:
            self.Release(i)
        self.touched = now

    def _visitors(self, cw, cd):
        """People from op.Tracking (floor metres) in the study's canvas space: x across, z toward the
        visitors (the canvas edge is z = cd / 2), as {id: (x, z)}."""
        t = getattr(op, 'Tracking', None)
        t = t.op('null_out_people') if t is not None else None
        vis = {}
        if t is None:
            return vis
        for row in t.rows()[1:]:
            try:
                vis[row[0].val] = (float(row[1].val) - cw / 2, float(row[2].val) - cd / 2)
            except (ValueError, IndexError):
                continue
        return vis

    def _zoneVisitors(self, vis, cw, cd, dt, T):
        """The study's zoneUpdate: each person in the interaction zone (z cd/2 .. cd/2 + its depth) carries a light at
        their feet (slots 14-17) that follows them a little behind, eases in as they enter, breathes like the
        idle lights and eases out as they leave. Returns the positions of the people in the zone."""
        p = self.ownerComp.par
        z0, z1 = cd / 2, cd / 2 + getattr(self, 'ZD', 3.0)
        for i in [i for i in self.slot if i not in vis]:
            del self.slot[i]
        free = [s for s in range(4) if s not in self.slot.values() and self.vis[s]['here'] < .02]
        for i in vis:
            if i not in self.slot and free:
                self.slot[i] = free.pop(0)
        vl, vr, vb = float(p.Visitorlight), float(p.Visitorreach), max(.5, float(p.Visitorbreath))
        inz = []
        for s, w in enumerate(self.vis):
            ids = [i for i, sl in self.slot.items() if sl == s]
            if ids:
                w['last'] = vis[ids[0]]
            x, z = w['last'] if w['last'] else (0.0, z1 + .5)
            here = bool(ids) and z0 - .05 < z < z1
            if here:
                inz.append((x, z))
            w['here'] = ease(w['here'], 1 if here else 0, 1.2 if here else .8, dt)
            w['pos'] = lerp3(w['pos'], [x, .28, max(z, z0 - .1)], 1 - math.exp(-dt * 2))
            br = math.pow(.5 + .5 * math.sin(6.283 * T / (vb * w['bk']) + w['bp']), 2)
            I = vl * w['here'] * (.3 + .7 * br)
            self.L[14 + s] = w['pos'] + [I] if I > 1e-4 else [0, -50, 0, 0]
            self.LK[14 + s] = vr
        return inz

    def Tick(self):
        p = self.ownerComp.par
        if not p.Running:
            return
        dt = min(max(absTime.stepSeconds, 1e-4), .05)
        self.T += dt
        T = self.T
        if p.Touchinput:
            self._touchInput()
        KS, VH = self.KS, self.VH
        cw, cd = getattr(self, 'CW', 4.0), getattr(self, 'CD', 2.5)
        # keystones: quick attack, slow release
        for k in range(4):
            self.hold[k] = ease(self.hold[k], 1 if self.held[k] else 0, 2.4 if self.held[k] else .3, dt)
            self.age[k] += dt
            self.flash[k] = self.flash[k] * math.exp(-dt * 1.2) if self.flash[k] > 1e-9 else 0.0
        for i, (a, b) in enumerate(PAIRS):
            if self.held[a] and self.held[b]:
                was = self.pairG[i]
                self.pairG[i] = min(1.0, self.pairG[i] + dt / 1.5)
                if was < 1 and self.pairG[i] >= 1:
                    self.pairF[i] = 1.0
                    if p.Clearconnections and self.mid:      # clear: the meeting is the event, a wave from where they met
                        self._ripple(a, 1.2, at=self.mid[i], reach=3.0)
                self.pairS[i] = ease(self.pairS[i], 1, 3, dt)
            else:
                self.pairS[i] = ease(self.pairS[i], 0, .25, dt)
                if self.pairS[i] < .01:
                    self.pairG[i] = 0.0
            self.pairF[i] = self.pairF[i] * math.exp(-dt * .7) if self.pairF[i] > 1e-9 else 0.0
        for r in self.rips:
            r['age'] += dt
        self.rips = [r for r in self.rips if r['age'] < 6]
        # visitors: a breathing light at the feet of each person in the interaction zone
        visIn = self._zoneVisitors(self._visitors(cw, cd), cw, cd, dt, T)
        anyHeld = any(self.held)
        self.attract = ease(self.attract, .6 if anyHeld else (.15 if visIn else 0), .5 if anyHeld else .25, dt)
        # idle lights
        nL, P = int(p.Idlelights), float(p.Breath)
        deepOn = bool(p.Deepdark)
        heldK = [k for k in range(4) if self.held[k] or self.hold[k] > .3]
        dimIdle = 1 - .3 * min(1, max(self.hold) + max(self.pairS))
        for i, Li in enumerate(self.idle):
            pp = self._wander(Li, T)
            tgt = None
            if heldK:
                k = min(heldK, key=lambda k: math.hypot(pp[0] - KS[k][0], pp[2] - KS[k][2]))
                a = T * .18 + i * 2.1
                tgt = [KS[k][0] + math.cos(a) * .4, VH - .3 + .1 * math.sin(T * .3 + i), KS[k][2] + math.sin(a) * .4]
            elif visIn:
                v = visIn[i % len(visIn)]
                tgt = [v[0], .3, 1.05]
            br = math.pow(.5 + .5 * math.sin(6.283 * T / (P * Li['bk']) + Li['bp']), 2)
            if deepOn:                                   # a random place in the volume per breath
                if Li['rp'] is None or (br < .015 and not Li['moved']):
                    lowB = float(p.Lowlights)
                    y = .05 + random.random() * .35 if random.random() < lowB else .35 + random.random() * .55
                    Li['rp'] = [(random.random() * 2 - 1) * 1.9, y, (random.random() * 2 - 1) * 1.15]
                    Li['moved'] = True
                    if br < .015:
                        Li['pos'] = list(Li['rp'])       # jumps while it is dark
                if br > .1:
                    Li['moved'] = False
                pp = [Li['rp'][0] + math.sin(T * Li['f'][0] * 2 + Li['ph'][0]) * .08,
                      Li['rp'][1] + math.sin(T * Li['f'][1] * 2 + Li['ph'][1]) * .03,
                      Li['rp'][2] + math.sin(T * Li['f'][2] * 2 + Li['ph'][2]) * .08]
            if tgt:
                pp = lerp3(pp, tgt, self.attract)
            Li['pos'] = lerp3(Li['pos'], pp, 1 - math.exp(-dt * 1.5))
            I = Li['base'] * ((0 if deepOn else .08) + (.8 if deepOn else .92) * br) * dimIdle if i < nL else 0.0
            self.L[i] = [Li['pos'][0], Li['pos'][1], Li['pos'][2], I]
        # clear connections: the untouched stones invite while someone holds a stone (a soft pulse at their base)
        self.clear = ease(self.clear, 1 if p.Clearconnections else 0, 3, dt)
        for k in range(4):
            self.inv[k] = ease(self.inv[k], 1 if anyHeld and not self.held[k] else 0, 1.5 if anyHeld else .8, dt)
        iv = float(p.Invitation)
        self.invP = [self.inv[k] * self.clear * iv * math.pow(.5 + .5 * math.sin(6.283 * T / 2.4 - k * 1.3), 2) for k in range(4)]
        # stone glow: a low breathing light under every stone; the touch swell adds to it (+ the invitation)
        sg, tw = float(p.Stoneglow), float(p.Touchweight)
        for k in range(4):
            self.L[10 + k] = [KS[k][0], VH - .15, KS[k][2],
                              sg * (.7 + .3 * math.sin(6.283 * T / 7 + k * 1.7)) * (1 - .5 * self.hold[k]) + (self.hold[k] * .8 + self.flash[k] * .9) * tw + self.invP[k] * .6]
        # zone stones: breathe like the canvas stones (slots 18-20)
        for k in range(3):
            if k < len(self.ZS):
                zs = self.ZS[k]
                self.L[18 + k] = [zs[0], VH - .15, zs[2], sg * (.7 + .3 * math.sin(6.283 * T / 7 + (4 + k) * 1.7))]
            else:
                self.L[18 + k] = [0, -50, 0, 0]
        cs = float(p.Colourstrength)
        for k, c in enumerate(KBASE):
            gy = .3 * c[0] + .59 * c[1] + .11 * c[2]
            self.kcol[k] = [gy + (c[j] - gy) * cs for j in range(3)]
        for k, c in enumerate(ZBASE):
            gy = .3 * c[0] + .59 * c[1] + .11 * c[2]
            self.zcol[k] = [gy + (c[j] - gy) * cs for j in range(3)]
        # globals
        self.deep = ease(self.deep, 1 if deepOn else 0, 2, dt)
        dk = self.deep
        self.color = ease(self.color, 1 if p.Colour else 0, 3, dt)
        self.grow = ease(self.grow, 1 if p.Growth else 0, 2, dt)
        self._growUpdate(dt)
        self.G = [
            [T, float(p.Lightreach) * (1 - .3 * dk), float(p.Darkness) * (1 - dk * .97), .012 * (1 - dk * .85)],
            [dk * float(p.Depthcue), float(p.Exposure), VH, float(p.Depthfade)],
            [float(p.Sway) / 1000, tw, self.color, float(p.Colourreach)],
            [self.grow, float(p.Branchlife), float(p.Growingstrands), float(p.Growthspeed)],
            [float(p.Growthglow), float(p.Ripplespeed), .055, float(p.Ripplepush) / 100],
            [1.3, float(p.Zonecolour), cd / 2, 0],          # zone tint: reach (m), amount, canvas front edge z
            [self.clear, float(p.Linklight), self.clear * float(p.Focus) * max(self.pairS), 0],   # clear connections
            [float(p.Linkcolourr), float(p.Linkcolourg), float(p.Linkcolourb), 0],
        ]
        self._camera(T)
        for n in ('lights', 'rips', 'stones', 'zstones', 'pairs', 'globals'):
            o = self.ownerComp.op('script_' + n)
            if o is not None:
                o.cook(force=True)

    def _wander(self, L, t):
        f, ph = L['f'], L['ph']
        return [math.sin(t * f[0] + ph[0]) * 1.5 + math.sin(t * f[3] * 2.1 + ph[3]) * .35,
                .42 + math.sin(t * f[1] + ph[1]) * .3 + math.sin(t * f[4] * 1.7 + ph[4]) * .08,
                (math.sin(t * f[2] + ph[2]) * .9 + math.sin(t * f[5] * 2.3 + ph[5]) * .2) * getattr(self, 'CD', 2.5) / 2.5]   # over the canvas's whole depth

    def _growUpdate(self, dt):
        p = self.ownerComp.par
        sp = float(p.Touchgrowth)
        nHeld = sum(1 for h in self.held if h)
        clear, anyHeld, soloR, iv = bool(p.Clearconnections), nHeld > 0, float(p.Soloreach), float(p.Invitation)
        for i, (a, b) in enumerate(PAIRS):
            w = (1 if self.held[a] and self.held[b] else (1 if clear and (self.held[a] or self.held[b]) else 0)) if nHeld >= 2 else (1 if self.held[a] or self.held[b] else 0)
            if nHeld:
                self.bandW[i] = ease(self.bandW[i], w, 3, dt)
        for k in range(4):
            reach = max([self.pairD[i] * .5 + .06 for i, (a, b) in enumerate(PAIRS) if a == k or b == k] or [0])
            # clear connections (11 Dec, client feedback "it looks like all 4 stones connect when I press one"): a stone
            # held alone only reaches Solo reach of the way toward the others, the full half only toward another held
            # stone; the untouched stones reach out a little while someone holds a stone (the invitation)
            if not clear:
                tgt = reach * 1.15 if self.held[k] else 0
            elif self.held[k]:
                partner = any((a == k and self.held[b]) or (b == k and self.held[a]) for a, b in PAIRS)
                solo = max([self.pairD[i] * soloR for i, (a, b) in enumerate(PAIRS) if a == k or b == k] or [0])
                tgt = reach * 1.15 if partner else solo
            else:
                tgt = .15 * iv if anyHeld else 0
            old = self.gt[k]
            self.gt[k] = min(tgt, old + sp * dt) if tgt > old else max(tgt, old - sp * .6 * dt)

    def _camera(self, T):
        """The projector view: one perspective camera (30 deg vertical) over the middle of the whole floor, canvas +
        interaction zone, exactly to its edges, drifting slowly (View drift) so high threads shift against low ones.
        crop_canvas / crop_zone cut its image into the two sections. (Until 16 Dec 2026 each section had its own
        camera with a 5 cm margin: a 10 cm black gap at the seam.)"""
        dr = float(self.ownerComp.par.Viewdrift)
        x, z = math.sin(T * .045) * dr, math.sin(T * .031 + 1) * dr * .7
        cam = self.ownerComp.op('cam_top')
        if cam is None:
            return
        zd = getattr(self, 'ZD', 3.0)
        H = (getattr(self, 'CD', 2.5) + zd) / 2 / math.tan(math.radians(15))
        cam.par.tx, cam.par.ty, cam.par.tz = x, H, zd / 2 + z
        cam.par.rx = -90 + math.degrees(math.atan(z / H))      # keeps aiming at the floor's middle, so its edges stay put
        cam.par.rz = math.degrees(math.atan(-x / H))

    def OnCookState(self, scriptOp):
        n = scriptOp.name[len('script_'):]
        if n == 'lights':
            names, rows = 'x y z i k', [l + [k] for l, k in zip(self.L, self.LK)]
        elif n == 'zstones':
            # the zone stones: position, colour and their floor rings' colour (as the canvas rings, idle)
            names = 'x y z r g b cr cg cb'
            rows = []
            v = .12 * (1 - .85 * self.deep)
            zt = float(self.ownerComp.par.Zonecolour)
            for k in range(3):
                zs = self.ZS[k] if k < len(self.ZS) else [0, -50, 0]
                col = [(1 + (c - 1) * self.color * zt) * .2 * v for c in self.zcol[k]]
                rows.append(list(zs) + self.zcol[k] + col)
        elif n == 'rips':
            rows = []
            for i in range(8):
                if i < len(self.rips):
                    r = self.rips[i]
                    k = self.KS[r['k']]
                    o = r.get('at') or [k[0], k[1] - .05, k[2]]
                    rows.append([o[0], o[1], o[2], r['age'], r['amp'], r.get('reach', 99.0)])
                else:
                    rows.append([0, 0, 0, 99, 0, 99])
            names = 'x y z age amp reach'
        elif n == 'stones':
            # + the keystone rings on the floor (geo_rings instances): position kx kz, colour cr cg cb =
            # white toward the stone colour, x (.12 idle, nearly off in deep dark) + hold + flash
            names = 'hold age rip gt r g b kx kz cr cg cb inv'
            rows = []
            for k in range(4):
                v = .12 * (1 - .85 * self.deep) + .9 * self.hold[k] + self.flash[k] + self.invP[k] * .5
                col = [(1 + (c - 1) * self.color) * .2 * v for c in self.kcol[k]]   # 0x333333 in the study
                rows.append([self.hold[k], self.age[k], self.rip[k], self.gt[k]] + self.kcol[k] + [self.KS[k][0], self.KS[k][2]] + col + [self.invP[k]])
        elif n == 'pairs':
            names = 'g s pd bw meet'
            rows = [[self.pairG[i], self.pairS[i] * (1 + self.pairF[i] * .8 * (1 - self.clear)), self.pairD[i], self.bandW[i],
                     self.pairF[i] * self.clear] for i in range(6)]
        else:
            names, rows = 'x y z w', self.G
        scriptOp.clear()
        scriptOp.numSamples = len(rows)
        for j, nm in enumerate(names.split()):
            c = scriptOp.appendChan(nm)
            c.vals = [float(r[j]) for r in rows]
