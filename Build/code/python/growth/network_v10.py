"""network_v10.py - v10 · hanging mycelium, generated in Python (runs inside TD and outside it).

Line-for-line port of generate() in the browser study reference/mycelium-3d.html (9 Dec 2026,
growth fourth take), with the same random numbers (mulberry32) and the same noise, so a seed gives
the same network as the study. Plan: docs/td-port-plan-v10.md.

Every segment has two vertices; per vertex:
  P   x, y, z            metres, canvas centre at the origin, y up (stones hang at y = VH)
  D   dist to K1..K4     network distance in metres (signals, ripples, colour, touch routes)
  W   weight             brightness weight of the strand at this point
  R   rnd                one random value per fibre / branch (shade, ragged fronts)
  G   clock, u, kind     growth: clock 0-1, place along its main strand 0-1, kind 0 main / 1 fine hypha
  DA  dist at attach     growth: network distance where a hypha hangs off its strand (= D for mains)
Plus pairD (network distance per stone pair, PAIRS order) and KS (stone positions).
The interaction zone (study step 8, 9 Dec: three zone stones, bands to the canvas's docks) has the same
arrays in net['zone'] (P D W R G DA segs ZS), saved Z-prefixed (ZP ZD ZW ZR ZG ZDA ZS); also identical to
the study (checked seed 7: canvas 298,394 + zone 272,432 segments, max difference 0).

  python3 network_v10.py                       # PoC venue, seed 7, the study's defaults
  python3 network_v10.py --seed 7 --under 1 --out code/data/networks/v10/poc_seed7.npz
"""

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
M32 = 0xFFFFFFFF
PAIRS = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
CAP = 600000


# ------------------------------------------------------------ the study's helpers

def mulberry32(a):
    s = [a & M32]

    def r():
        s[0] = (s[0] + 0x6D2B79F5) & M32
        a = s[0]
        t = ((a ^ (a >> 15)) * (1 | a)) & M32
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296.0
    return r


def make_noise(r):
    f = [[r() * 2 + .6, r() * 2 + .6, r() * 2 + .6, r() * 6.283] for _ in range(9)]
    sin = math.sin

    def n(x, y, z):
        o = [0.0, 0.0, 0.0]
        for c in range(3):
            s = 0.0
            for j in range(3):
                q = f[c * 3 + j]
                s += sin(x * q[0] + y * q[1] * 1.3 + z * q[2] + q[3] + sin(y * q[0] * .7 + z * q[1] - x * .5 + q[3]) * .9)
            o[c] = s / 3
        return o
    return n


def add(a, b): return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
def sub(a, b): return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
def mul(a, s): return [a[0] * s, a[1] * s, a[2] * s]
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def vlen(a): return math.hypot(a[0], a[1], a[2])


def norm(a):
    l = vlen(a) or 1
    return [a[0] / l, a[1] / l, a[2] / l]


def jround(x):                      # JavaScript Math.round (halves go up)
    return math.floor(x + .5)


def venue(name='poc'):
    """Canvas size, volume height and stone positions (centred, y up) from config/venue_<name>.json."""
    with open(os.path.join(ROOT, 'config', 'venue_%s.json' % name)) as fh:
        v = json.load(fh)
    mc = next(s for s in v['surfaces'] if s['name'] == 'main_canvas')
    cw, cd = mc['w'], mc['h']
    vh = v['keystones'][0].get('height', .95)
    ks = [[k['x'] - mc['x'] - cw / 2, vh, k['y'] - mc['y'] - cd / 2] for k in v['keystones'][:4]]
    return cw, cd, vh, ks


def zone_args(name='poc'):
    """generate()'s interaction zone settings from config/venue_<name>.json: depth ZD, the zone stones' distances from
    the zone's front edge ZF, and BL, how far (m) the canvas / zone branches meet scattered around the border."""
    with open(os.path.join(ROOT, 'config', 'venue_%s.json' % name)) as fh:
        t = json.load(fh)['tracked_area']
    return dict(ZD=float(t['h']), ZF=tuple(t.get('zone_stones_from_front', (.8, .4, 1.0))), BL=float(t.get('seam_blend', 0)))


# ------------------------------------------------------------ generate (the study's generate())

def generate(seed=7, dens=1.0, nPer=7, under=1.0, KS=None, VH=.95, CW=4.0, CD=2.5, edge=1.0, zone=1.0, ZD=3.0, ZF=(.8, .4, 1.0), BL=0.0):
    # ZD, ZF, BL: see zone_args(); the defaults are the study's (bit for bit the same network)
    if KS is None:
        KS = [[x - CW / 2, VH, y - CD / 2] for x, y in [(0.85, 0.55), (3.1, 0.7), (1.15, 1.9), (3.05, 2.0)]]
    XB, ZB = CW / 2 + .05, CD / 2 + .05            # the study: |x| > 2.05, |z| > 1.3 ends a walk
    rs = [mulberry32(seed)]                        # the study's r; step 7 swaps in its own stream

    def r():
        return rs[0]()
    noise = make_noise(r)
    flow = make_noise(r)

    def rv():
        while True:
            v = [r() * 2 - 1, r() * 2 - 1, r() * 2 - 1]
            d = dot(v, v)
            if not (d > 1 or d < 1e-4):
                return norm(v)

    # 1. strands per pair
    strands = []
    for pi, (a, b) in enumerate(PAIRS):
        A, B = KS[a], KS[b]
        L0 = math.hypot(B[0] - A[0], B[2] - A[2])
        dr = norm([B[0] - A[0], 0, B[2] - A[2]])
        side = [-dr[2], 0, dr[0]]
        bow = (r() - .5) * .35 * L0
        ofs = r() * 50
        m = nPer + math.floor(r() * 3) - 1
        for j in range(m):
            lane = ((j + .5) / m - .5) * 2 * (.12 + .1 * r()) * L0
            h = .04 + math.pow(r(), 1.5) * .8
            q = 1 + r() * .6
            kq = 2 + r() * 3
            pq = r() * 6.283
            o2 = r() * 50
            und = (.05 + r() * .15) * min(1, L0)
            ku = 1 + r() * 1.5
            pu = r() * 6.283
            vlane = (r() - .5) * .25 * min(1, L0)
            n = math.ceil(L0 * 1.3 / .012)
            pts = []
            for i in range(n + 1):
                s = i / n
                env = math.pow(math.sin(math.pi * s), .8)
                merge = .5 + .5 * math.sin(s * kq * math.pi + pq)
                lat = (bow * 4 * s * (1 - s)) + lane * env * (.35 + .65 * merge)
                prof = math.pow(math.sin(math.pi * s), q)
                y = VH - (VH - h) * prof + (und * math.sin(2 * math.pi * s * ku + pu) + vlane * (.35 + .65 * merge)) * env
                p = [A[0] + (B[0] - A[0]) * s + side[0] * lat, y, A[2] + (B[2] - A[2]) * s + side[2] * lat]
                nz = noise(p[0] * 1.6 + ofs, p[1] * 1.6 + o2, p[2] * 1.6 + ofs)
                p = add(p, mul(nz, .07 * env))
                p[1] = min(VH, max(.06, p[1]))
                pts.append(p)
            arc = [0.0]
            for i in range(1, len(pts)):
                arc.append(arc[i - 1] + vlen(sub(pts[i], pts[i - 1])))
            strands.append(dict(pi=pi, a=a, b=b, pts=pts, arc=arc, L=arc[-1]))

    # 2. network distances between the stones
    DK = [[0.0 if i == j else 1e3 for j in range(4)] for i in range(4)]
    for pi, (a, b) in enumerate(PAIRS):
        ss = [s for s in strands if s['pi'] == pi]
        mL = sum(s['L'] for s in ss) / len(ss)
        DK[a][b] = DK[b][a] = mL
    for k in range(4):
        for i in range(4):
            for j in range(4):
                DK[i][j] = min(DK[i][j], DK[i][k] + DK[k][j])
    pairD = [DK[a][b] for a, b in PAIRS]
    for s in strands:
        D0 = DK[s['a']][s['b']]
        L = s['L']
        s['d'] = [[min(DK[k][s['a']] + x / L * D0, DK[k][s['b']] + (1 - x / L) * D0) for k in range(4)] for x in s['arc']]
        pts = s['pts']
        n = len(pts)
        s['T'] = [norm(sub(pts[min(n - 1, i + 1)], pts[max(0, i - 1)])) for i in range(n)]
        F = []
        for T in s['T']:
            Nn = cross(T, [0, 1, 0])
            Nn = [1, 0, 0] if vlen(Nn) < 1e-3 else norm(Nn)
            F.append((Nn, cross(T, Nn)))
        s['F'] = F

    P, D, Wt, R, G, DA = [], [], [], [], [], []
    st = dict(segs=0, rr=0.0, gC=0.0, gK=0, gU=0.0, gDA=None, zlo=-ZB, zhi=ZB + BL)   # zlo / zhi: where walkers stop in depth (the zone: in front)
    rg = mulberry32((seed ^ 0x5bd1e995) & M32)

    def seg(p0, p1, d0, d1, w0, w1, u0=None, u1=None):
        if st['segs'] >= CAP:
            return
        st['segs'] += 1
        if u0 is None:
            u0 = st['gU']
        if u1 is None:
            u1 = st['gU']
        P.extend((p0[0], p0[1], p0[2], p1[0], p1[1], p1[2]))
        D.extend(d0)
        D.extend(d1)
        Wt.extend((w0, w1))
        R.extend((st['rr'], st['rr']))
        G.extend((st['gC'], u0, st['gK'], st['gC'], u1, st['gK']))
        a0, a1 = (st['gDA'], st['gDA']) if st['gK'] else (d0, d1)
        DA.extend(a0)
        DA.extend(a1)

    for s in strands:                    # each strand grows out from one of its two stones
        s['gc'] = rg()
        fromA = rg() < .5
        s['u'] = [x / s['L'] if fromA else 1 - x / s['L'] for x in s['arc']]

    def sstep(a, b, x):
        t = min(1, max(0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)

    def fd(s, i):                         # edge reaches (step 7) fade out toward the canvas border
        if s.get('fade'):                 # lighter than a band; the front ones (open) carry on into the zone
            return s['fade'] * (1 if s.get('open') else 1 - sstep(.72, 1, s['arc'][i] / s['L']))
        return .7 + .3 * (1 - sstep(s['zf'], 1, s['arc'][i] / s['L'])) if s.get('zf') else 1   # zone routes: the reach's weight at the seam

    # 3. each strand: a slim braided bundle
    def bundles(lst):
      for s in lst:
        m = 3 + math.floor(r() * 4)
        rb = .006
        n = len(s['pts'])
        for j in range(m):
            ph = r() * 6.283
            rad = rb * (.3 + .7 * r())
            tw = (-1 if r() < .5 else 1) * (2 + r() * 3) * 6.283
            kp = 2 + r() * 4
            pp = r() * 6.283
            wj = .85 * (.7 + .3 * r())
            prev = pd = None
            st['rr'] = r()
            for i in range(n):
                a = s['arc'][i]
                part = .6 + .8 * (.5 + .5 * math.sin(a * kp + pp))
                opn = 1 + 1.5 * ((0 if s.get('fade') else math.exp(-a / .05)) + (0 if s.get('open') or s.get('zf') else math.exp(-(s['L'] - a) / .05)))   # reaches don't flare at their band; no flare at the seam
                ang = ph + tw * a
                Nn, Bn = s['F'][i]
                rq = rad * part * opn
                p = add(s['pts'][i], add(mul(Nn, math.cos(ang) * rq), mul(Bn, math.sin(ang) * rq)))
                st['gC'] = s['gc']
                st['gK'] = 0
                if prev is not None:
                    seg(prev, p, pd, s['d'][i], wj * fd(s, i - 1), wj * fd(s, i), s['u'][i - 1], s['u'][i])
                prev = p
                pd = s['d'][i]
    bundles(strands)

    # 4. walker for fans and explorers
    def walk(p0, dir0, fn0, L, d0, w0, o):
        stack = [[p0, dir0, fn0, L, 0, d0, w0, 0.0]]
        jit, fl_k, grav, fork, maxGen = o['jit'], o['flow'], o['grav'], o['fork'], o['maxGen']
        lvl, lvlK, trunk = o.get('lvl'), o.get('lvlK', 0), o.get('trunk')
        step = o.get('step') or .01
        while stack and st['segs'] < CAP:
            p, dr, fn, Lb, gen, d, w, pl = stack.pop()
            st['rr'] = r()
            t = 0.0
            while t < Lb:
                fl = flow(p[0] * 2.2, p[1] * 2.2, p[2] * 2.2)
                dr = norm(add(add(dr, mul(rv(), jit)), add(mul(fl, fl_k), [0, (lvl - p[1]) * lvlK if lvl is not None else -grav, 0])))
                q = add(p, mul(dr, step))
                if q[1] > VH:
                    q[1] = VH
                    dr[1] = -abs(dr[1])
                if q[1] < .04 or abs(q[0]) > XB or q[2] < st['zlo'] or q[2] > st['zhi']:
                    break
                t += step
                dq = [x + step for x in d]
                f0 = w * math.pow(max(0, 1 - (t - step) / Lb), .5)
                f1 = w * math.pow(max(0, 1 - t / Lb), .5)
                if trunk:
                    seg(p, q, d, dq, f0, f1, (pl + t - step) / L, (pl + t) / L)
                else:
                    seg(p, q, d, dq, f0, f1)
                if gen < maxGen and Lb - t > .08 and r() < fork:
                    a = (16 + r() * 14) * math.pi / 180
                    perp = norm(cross(dr, fn))
                    cd = norm(add(mul(dr, math.cos(a)), mul(perp, math.sin(a))))
                    dr = norm(add(mul(dr, math.cos(a * .6)), mul(perp, -math.sin(a * .6))))
                    stack.append([q, cd, fn, (Lb - t) * (.7 + .2 * r()), gen + 1, dq, w * .85, pl + t])
                p = q
                d = dq

    FAN = dict(jit=.04, flow=.07, grav=.01, fork=.045, maxGen=3, step=.01)
    SHEATH = dict(jit=.02, flow=.01, grav=0, fork=0, maxGen=0, step=.01)
    def dress(lst):
      for s in lst:
        n = len(s['pts'])
        for h in range(jround(s['L'] * 12 * dens)):          # a light coat, lying along
            i = math.floor(r() * n)
            Nn, Bn = s['F'][i]
            a = r() * 6.283
            rad = add(mul(Nn, math.cos(a)), mul(Bn, math.sin(a)))
            st.update(gC=s['gc'], gK=1, gU=s['u'][i], gDA=s['d'][i])
            walk(add(s['pts'][i], mul(rad, .008 * r())), norm(add(mul(s['T'][i], -1 if r() < .5 else 1), mul(rad, .15))), rad, .03 + r() * .06, s['d'][i], .2 * fd(s, i), SHEATH)
        for h in range(jround(s['L'] * 6 * dens)):           # vein fans off the strand
            i = math.floor(.1 * n + r() * .8 * n)
            Nn, Bn = s['F'][i]
            a = r() * 6.283
            rad = add(mul(Nn, math.cos(a) * 1.4), mul(Bn, math.sin(a) * .4))
            dr = norm(add(rad, mul(s['T'][i], (r() - .5) * 1.2)))
            st.update(gC=s['gc'], gK=1, gU=s['u'][i], gDA=s['d'][i])
            walk(s['pts'][i], dr, norm(cross(dr, s['T'][i])), .1 + math.pow(r(), 1.4) * .35, s['d'][i], (.32 + .12 * r()) * fd(s, i), dict(FAN, lvl=s['pts'][i][1], lvlK=.4))
    dress(strands)

    # 5. explorers: root-like branches from under each stone
    for k, kp in enumerate(KS):
        d0 = [DK[j][k] for j in range(4)]
        others = [math.atan2(q[2] - kp[2], q[0] - kp[0]) for j, q in enumerate(KS) if j != k]
        for i in range(jround(9 * dens)):
            tries = 0
            while True:
                ang = r() * 6.283
                tries += 1
                if not (tries < 20 and any(abs(math.atan2(math.sin(ang - o), math.cos(ang - o))) < .5 for o in others)):
                    break
            out = [math.cos(ang), 0, math.sin(ang)]
            dr = norm([out[0] * .85, -.35 - r() * .3, out[2] * .85])
            st.update(gC=rg(), gK=0)
            walk([kp[0] + out[0] * .04, VH - .01, kp[2] + out[2] * .04], dr, norm(cross(dr, [0, 1, 0])), .6 + r() * 1.2, d0, .55,
                 dict(jit=.025, flow=.09, grav=0, fork=.03, maxGen=3, step=.012, lvl=.08 + r() * .8, lvlK=.15, trunk=1))

    # 6. undergrowth (bottom branches)
    UNDER = dict(jit=.035, flow=.1, grav=0, fork=.05, maxGen=3, step=.012, lvlK=.25)

    def hang(lst):
        for s in lst:
            n = len(s['pts'])
            for h in range(jround(s['L'] * 9 * dens * under)):
                i = math.floor(.08 * n + r() * .84 * n)
                a = r() * 6.283
                dr = norm([math.cos(a) * .6, -.8 - r() * .4, math.sin(a) * .6])
                st.update(gC=s['gc'], gK=1, gU=s['u'][i], gDA=s['d'][i])
                walk(s['pts'][i], dr, norm(cross(dr, [0, 1, 0])), .25 + math.pow(r(), 1.2) * .7, s['d'][i], (.28 + .1 * r()) * fd(s, i),
                     dict(UNDER, lvl=.04 + math.pow(r(), 1.5) * .3))
    if under > 0:
        hang(strands)
        for k, kp in enumerate(KS):
            d0 = [DK[j][k] for j in range(4)]
            for i in range(jround(10 * dens * under)):
                ang = r() * 6.283
                out = [math.cos(ang), 0, math.sin(ang)]
                dr = norm([out[0] * .6, -.7, out[2] * .6])
                st.update(gC=rg(), gK=0)
                walk([kp[0] + out[0] * .04, VH - .01, kp[2] + out[2] * .04], dr, norm(cross(dr, [0, 1, 0])), .9 + r() * 1.1, d0, .4,
                     dict(UNDER, fork=.035, lvl=.05 + r() * .2, lvlK=.12, trunk=1))

    # 7. edge reach: side branches off the bands (at the band point nearest to each border point) out to
    # points evenly around the canvas border, spreading like a delta, drifting to their own height and
    # fading out at the edge; on their band's clock
    reach, docks = [], []
    if edge > 0:
        rs[0] = mulberry32((seed ^ 0x27d4eb2f) & M32)
        hx, hz, per = CW / 2 - .04, CD / 2 - .04, 2 * (CW + CD)
        nT = jround(per / .45 * edge)
        off = r()
        for t in range(nT):
            u = (t + off) / nT * per
            if u < CW:
                bx, bz = u - CW / 2, -hz
            else:
                u -= CW
                if u < CD:
                    bx, bz = hx, u - CD / 2
                else:
                    u -= CD
                    if u < CW:
                        bx, bz = CW / 2 - u, hz
                    else:
                        u -= CW
                        bx, bz = -hx, CD / 2 - u
            bx, bz = min(hx, max(-hx, bx)), min(hz, max(-hz, bz))
            front = bz > hz - 1e-6           # front border: carries on into the zone - low, calm, no fade (9 Dec)
            if front and BL > 0:             # meet scattered around the border, not in one row on it (no random draws)
                bz = hz + BL * ((t * .618034) % 1 * 1.6 - .6)
            # the nearest band point (seen from the top) with enough of its band's growth still ahead to grow
            # the reach at the band's own pace (else its front shoots out like a spark); the nearest if none
            ps, ia, L0, ps2, ia2, L2 = strands[0], 0, 1e9, strands[0], 0, 1e9
            for s0 in strands:
                for i in range(0, len(s0['pts']), 4):
                    f = s0['arc'][i] / s0['L']
                    if f < .06 or f > .94:
                        continue
                    dd = math.hypot(s0['pts'][i][0] - bx, s0['pts'][i][2] - bz)
                    if dd < L2:
                        L2, ps2, ia2 = dd, s0, i
                    if dd < L0 and (1 - s0['u'][i]) * s0['L'] >= 1.3 * dd:
                        L0, ps, ia = dd, s0, i
            if L0 > 1e8:
                L0, ps, ia = L2, ps2, ia2
            A = ps['pts'][ia]
            dr = norm([bx - A[0], 0, bz - A[2]])
            side = [-dr[2], 0, dr[0]]
            bow = (r() - .5) * .3 * L0
            ofs = r() * 50
            hEnd = .06 + math.pow(r(), 1.2) * .75
            m = 1 + math.floor(r() * 2)
            for j in range(m):
                lane = ((j + .5) / m - .5) * 2 * (.08 + .08 * r()) * L0
                h0 = min(.9, max(.06, hEnd + (r() - .5) * .2))
                h = .06 + (h0 - .06) * .1 if front else h0
                q = 1 + r() * .6
                o2 = r() * 50
                und = (.04 + r() * .1) * min(1, L0)
                ku = 1 + r()
                pu = r() * 6.283
                n = math.ceil(L0 * 1.3 / .012)
                pts = []
                for i in range(n + 1):
                    sv = i / n
                    env = math.pow(math.sin(math.pi * sv * .5), .8) * (1 - .85 * sstep(.6, 1, sv) if front else 1)
                    lat = bow * 4 * sv * (1 - sv) + lane * sv
                    y = A[1] + (h - A[1]) * math.pow(math.sin(math.pi * sv * .5), q) + und * math.sin(2 * math.pi * sv * ku + pu) * env
                    p = [A[0] + (bx - A[0]) * sv + side[0] * lat, y, A[2] + (bz - A[2]) * sv + side[2] * lat]
                    nz = noise(p[0] * 1.6 + ofs, p[1] * 1.6 + o2, p[2] * 1.6 + ofs)
                    p = add(p, mul(nz, .07 * env))
                    p = [min(CW / 2, max(-CW / 2, p[0])), min(VH, max(.06, p[1])), min(CD / 2 + (BL if front else 0), max(-CD / 2, p[2]))]
                    pts.append(p)
                arc = [0.0]
                for i in range(1, len(pts)):
                    arc.append(arc[i - 1] + vlen(sub(pts[i], pts[i - 1])))
                s = dict(pts=pts, arc=arc, L=arc[-1], fade=.7, open=front)
                s['d'] = [[v + x for v in ps['d'][ia]] for x in arc]
                s['T'] = [norm(sub(pts[min(n, i + 1)], pts[max(0, i - 1)])) for i in range(len(pts))]
                F = []
                for T in s['T']:
                    Nn = cross(T, [0, 1, 0])
                    Nn = [1, 0, 0] if vlen(Nn) < 1e-3 else norm(Nn)
                    F.append((Nn, cross(T, Nn)))
                s['F'] = F
                u0 = ps['u'][ia]
                s['gc'] = ps['gc']                     # grows on as its band's front passes
                s['u'] = [min(1, u0 + x / ps['L']) for x in arc]   # at its band's pace
                reach.append(s)
            if front:                          # front border: a dock for the interaction zone (step 8; no random draws)
                s0 = reach[len(reach) - m]
                docks.append(dict(p=s0['pts'][-1], d=s0['d'][-1], ends=[dict(p=q['pts'][-1], d=q['d'][-1]) for q in reach[len(reach) - m:]]))
        bundles(reach)
        dress(reach)
        if under > 0:
            hang(reach)

    PC, DC, WC, RC, GC, DAC, segsC = P, D, Wt, R, G, DA, st['segs']

    # 8. the interaction zone (study step 8, 8 Dec): the tracked area in front of the canvas (z CD/2 .. CD/2 + ZD; the study: ZD = 3)
    # gets three hanging zone stones (left, corridor centre, right) and the canvas's kind of network: bands from
    # each stone through 1-2 knots to the docks (the edge reaches' ends on the canvas's front border), bands
    # between the zone stones, explorers and low roots. Its own arrays and random streams, so the canvas above
    # is unchanged; network distances carry on from the docks. Returned as net['zone'].
    Z1 = CD / 2 + ZD
    ZS = [[-1.3, VH, Z1 - ZF[0]], [.1, VH, Z1 - ZF[1]], [1.35, VH, Z1 - ZF[2]]]
    zout = None
    if zone > 0 and docks:
        P, D, Wt, R, G, DA = [], [], [], [], [], []
        st['segs'] = 0
        rs[0] = mulberry32((seed ^ 0x51ed27) & M32)
        rz = mulberry32((seed ^ 0x3c6ef372) & M32)
        zs = []
        for sv in ZS:
            sv[0] += (r() - .5) * .2
            sv[2] += (r() - .5) * .2
        st['zlo'], st['zhi'] = CD / 2 - .1 - BL, Z1

        def band(A, B, m, looseA, looseB, dOf, uOf):
            L0 = math.hypot(B[0] - A[0], B[2] - A[2])
            bow = (r() - .5) * .45 * L0
            ofs = r() * 50
            for j in range(m):
                if looseB == 2:
                    Bj = [B[0] + (r() - .5) * .4, B[1], B[2]]
                elif looseB:
                    Bj = [B[0] + (r() - .5) * .3, B[1] + (r() - .5) * .2, B[2] + (r() - .5) * .3]
                else:
                    Bj = B
                Aj = [A[0] + (r() - .5) * .3, A[1] + (r() - .5) * .2, A[2] + (r() - .5) * .3] if looseA else A
                dr = norm([Bj[0] - Aj[0], 0, Bj[2] - Aj[2]])
                side = [-dr[2], 0, dr[0]]
                lane = ((j + .5) / m - .5) * 2 * (.18 + .12 * r()) * L0 * .5
                h = .04 + math.pow(r(), 1.5) * .8
                q = 1 + r() * .6
                kq = 2 + r() * 3
                pq = r() * 6.283
                o2 = r() * 50
                und = (.05 + r() * .15) * min(1, L0)
                ku = 1 + r() * 1.5
                pu = r() * 6.283
                vlane = (r() - .5) * .25 * min(1, L0)
                n = math.ceil(L0 * 1.3 / .012)
                pts = []
                for i in range(n + 1):
                    t = i / n
                    sn = math.pow(math.sin(math.pi * t), .8)
                    env = .35 + .65 * sn if (looseB and t > .5) or (looseA and t < .5) else sn
                    merge = .5 + .5 * math.sin(t * kq * math.pi + pq)
                    lat = bow * 4 * t * (1 - t) + lane * env * (.35 + .65 * merge)
                    base = Aj[1] + (Bj[1] - Aj[1]) * sstep(.3, 1, t)
                    y = base - (base - min(h, base)) * math.pow(math.sin(math.pi * t), q) + (und * math.sin(2 * math.pi * t * ku + pu) + vlane * (.35 + .65 * merge)) * env
                    p = [Aj[0] + (Bj[0] - Aj[0]) * t + side[0] * lat, y, Aj[2] + (Bj[2] - Aj[2]) * t + side[2] * lat]
                    nz = noise(p[0] * 1.6 + ofs, p[1] * 1.6 + o2, p[2] * 1.6 + ofs)
                    p = add(p, mul(nz, .07 * env))
                    p = [min(CW / 2, max(-CW / 2, p[0])), min(VH, max(.06, p[1])), min(Z1, max(CD / 2 - .06 - BL, p[2]))]
                    pts.append(p)
                arc = [0.0]
                for i in range(1, len(pts)):
                    arc.append(arc[i - 1] + vlen(sub(pts[i], pts[i - 1])))
                sL = arc[-1]
                s = dict(pts=pts, arc=arc, L=sL)
                s['d'] = [dOf(sL - x, sL) for x in arc]
                s['T'] = [norm(sub(pts[min(n, i + 1)], pts[max(0, i - 1)])) for i in range(len(pts))]
                F = []
                for T in s['T']:
                    Nn = cross(T, [0, 1, 0])
                    Nn = [1, 0, 0] if vlen(Nn) < 1e-3 else norm(Nn)
                    F.append((Nn, cross(T, Nn)))
                s['F'] = F
                s['gc'] = rz()
                s['u'] = [min(1, uOf(x, sL)) for x in arc]
                zs.append(s)

        # each dock hangs off the nearest stone (by x), reached through 1-2 knots; every strand runs the whole
        # way stone -> knot -> dock (bundled trunk, soft waist at the knot, no loose ends) and lands exactly on the
        # end of one of the dock's canvas reaches, at the reach's weight (zf: full weight 30 cm in)
        def route(A, K, dk, m):
            B0 = dk['p']
            L1 = math.hypot(K[0] - A[0], K[2] - A[2])
            L2 = math.hypot(B0[0] - K[0], B0[2] - K[2])
            LT = L1 + L2
            Tk = L1 / LT
            d1 = norm([K[0] - A[0], 0, K[2] - A[2]])
            d2 = norm([B0[0] - K[0], 0, B0[2] - K[2]])
            bow = (r() - .5) * .3 * LT
            ofs = r() * 50
            for j in range(m):
                en = dk['ends'][j % len(dk['ends'])]        # lands on the end of one of the dock's canvas reaches
                Kj = [K[0] + (r() - .5) * .16, K[2] + (r() - .5) * .16]
                Bj = en['p']
                r()
                lane = ((j + .5) / m - .5) * 2 * (.18 + .12 * r()) * L1 * .5
                h = .04 + math.pow(r(), 1.5) * .8
                q = 1 + r() * .6
                kq = 2 + r() * 3
                pq = r() * 6.283
                o2 = r() * 50
                und = (.05 + r() * .15) * min(1, LT)
                ku = 1 + r() * 1.5
                pu = r() * 6.283
                vlane = (r() - .5) * .25 * min(1, LT)
                n = math.ceil(LT * 1.3 / .012)
                pts = []
                for i in range(n + 1):
                    t = i / n
                    sn = math.pow(math.sin(math.pi * t), .8)
                    w = sstep(Tk - .1, Tk + .1, t)
                    if t < Tk:
                        bx = A[0] + (Kj[0] - A[0]) * t / Tk
                        bz = A[2] + (Kj[1] - A[2]) * t / Tk
                    else:
                        bx = Kj[0] + (Bj[0] - Kj[0]) * (t - Tk) / (1 - Tk)
                        bz = Kj[1] + (Bj[2] - Kj[1]) * (t - Tk) / (1 - Tk)
                    side = norm([-(d1[2] + (d2[2] - d1[2]) * w), 0, d1[0] + (d2[0] - d1[0]) * w])
                    env = ((.35 + .65 * sn) * (1 - sstep(.88, 1, t)) if t > .5 else sn) * (.35 + .65 * sstep(0, .12, abs(t - Tk)))
                    merge = .5 + .5 * math.sin(t * kq * math.pi + pq)
                    lat = bow * 4 * t * (1 - t) + lane * env * (.35 + .65 * merge)
                    base = A[1] + (Bj[1] - A[1]) * sstep(.3, 1, t)
                    y = base - (base - min(h, base)) * math.pow(math.sin(math.pi * t), q) + (und * math.sin(2 * math.pi * t * ku + pu) + vlane * (.35 + .65 * merge)) * env
                    p = [bx + side[0] * lat, y, bz + side[2] * lat]
                    nz = noise(p[0] * 1.6 + ofs, p[1] * 1.6 + o2, p[2] * 1.6 + ofs)
                    p = add(p, mul(nz, .07 * env))
                    p = [min(CW / 2, max(-CW / 2, p[0])), min(VH, max(.06, p[1])), min(Z1, max(CD / 2 - .06 - BL, p[2]))]
                    pts.append(p)
                arc = [0.0]
                for i in range(1, len(pts)):
                    arc.append(arc[i - 1] + vlen(sub(pts[i], pts[i - 1])))
                sL = arc[-1]
                s = dict(pts=pts, arc=arc, L=sL, zf=max(0, 1 - .3 / sL))
                s['d'] = [[v + sL - x for v in en['d']] for x in arc]
                s['T'] = [norm(sub(pts[min(n, i + 1)], pts[max(0, i - 1)])) for i in range(len(pts))]
                F = []
                for T in s['T']:
                    Nn = cross(T, [0, 1, 0])
                    Nn = [1, 0, 0] if vlen(Nn) < 1e-3 else norm(Nn)
                    F.append((Nn, cross(T, Nn)))
                s['F'] = F
                s['gc'] = rz()
                s['u'] = [x / sL for x in arc]
                zs.append(s)
            return LT

        sd = [[] for _ in ZS]
        for dk in docks:
            sd[min(range(len(ZS)), key=lambda i: abs(ZS[i][0] - dk['p'][0]))].append(dk)
        dS = [[1e3] * 4 for _ in ZS]
        aways = [[] for _ in ZS]
        for si, sv in enumerate(ZS):
            my = sorted(sd[si], key=lambda dk: dk['p'][0])
            if not my:
                continue
            nk = 2 if len(my) >= 3 else 1
            for ki in range(nk):
                grp = my[math.floor(ki * len(my) / nk):math.floor((ki + 1) * len(my) / nk)]
                cx = sum(dk['p'][0] for dk in grp) / len(grp)
                f = .4 + r() * .2
                kn = [sv[0] + (cx - sv[0]) * f + (r() - .5) * .3, .45 + r() * .35, sv[2] + (CD / 2 - sv[2]) * f + (r() - .5) * .25]
                for dk in grp:
                    LT = route(sv, kn, dk, max(1, jround((2 + r() * 2) * zone)))
                    dS[si] = [min(v, dk['d'][k] + LT * 1.1) for k, v in enumerate(dS[si])]
                aways[si].append(math.atan2(kn[2] - sv[2], kn[0] - sv[0]))
        # cross routes (9 Dec): every dock is also reached from the next-nearest stone, through its own knot -
        # diagonal strands that fill the floor between the fans, all connected
        for dk in docks:
            own = min(range(len(ZS)), key=lambda i: abs(ZS[i][0] - dk['p'][0]))
            si = min((i for i in range(len(ZS)) if i != own), key=lambda i: abs(ZS[i][0] - dk['p'][0]))
            sv = ZS[si]
            f = .45 + r() * .2
            kn = [sv[0] + (dk['p'][0] - sv[0]) * f + (r() - .5) * .4, .4 + r() * .35, sv[2] + (CD / 2 - sv[2]) * f + (r() - .5) * .3]
            LT = route(sv, kn, dk, max(1, jround((1 + r() * 1.5) * zone)))
            dS[si] = [min(v, dk['d'][k] + LT * 1.1) for k, v in enumerate(dS[si])]
            aways[si].append(math.atan2(kn[2] - sv[2], kn[0] - sv[0]))

        # bands between the zone stones, growing from both stones
        pr = [(i, j, math.hypot(ZS[i][0] - ZS[j][0], ZS[i][2] - ZS[j][2]) * 1.1) for i in range(len(ZS)) for j in range(i + 1, len(ZS))]
        for it in range(3):
            for i, j, L in pr:
                dS[i] = [min(v, dS[j][k] + L) for k, v in enumerate(dS[i])]
                dS[j] = [min(v, dS[i][k] + L) for k, v in enumerate(dS[j])]
        for i, j, _ in pr:
            band(ZS[i], ZS[j], max(1, jround((2 + r() * 3) * zone)), False, False,
                 lambda rem, L, a=dS[i], b=dS[j]: [min(a[k] + L - rem, b[k] + rem) for k in range(4)], lambda x, L: min(x, L - x) / (L / 2))
            aways[i].append(math.atan2(ZS[j][2] - ZS[i][2], ZS[j][0] - ZS[i][0]))
            aways[j].append(math.atan2(ZS[i][2] - ZS[j][2], ZS[i][0] - ZS[j][0]))
        bundles(zs)
        dress(zs)
        for si, sv in enumerate(ZS):           # explorers from under every stone, away from its bands
            for i in range(jround(20 * dens)):
                tries = 0
                while True:
                    ang = r() * 6.283
                    tries += 1
                    if not (tries < 20 and any(abs(math.atan2(math.sin(ang - o), math.cos(ang - o))) < .25 for o in aways[si])):
                        break
                out = [math.cos(ang), 0, math.sin(ang)]
                dr = norm([out[0] * .85, -.35 - r() * .3, out[2] * .85])
                st.update(gC=rz(), gK=0)
                walk([sv[0] + out[0] * .04, VH - .01, sv[2] + out[2] * .04], dr, norm(cross(dr, [0, 1, 0])), .9 + r() * 1.6, dS[si], .6,
                     dict(jit=.025, flow=.09, grav=0, fork=.03, maxGen=3, step=.012, lvl=.08 + r() * .8, lvlK=.15, trunk=1))
        if under > 0:
            hang(zs)
            for si, sv in enumerate(ZS):       # low roots from the stones
                for i in range(jround(5 * dens * under)):
                    ang = r() * 6.283
                    out = [math.cos(ang), 0, math.sin(ang)]
                    dr = norm([out[0] * .6, -.7, out[2] * .6])
                    st.update(gC=rz(), gK=0)
                    walk([sv[0] + out[0] * .04, VH - .01, sv[2] + out[2] * .04], dr, norm(cross(dr, [0, 1, 0])), .9 + r() * 1.1, dS[si], .4,
                         dict(UNDER, fork=.035, lvl=.05 + r() * .2, lvlK=.12, trunk=1))
        zout = dict(P=P, D=D, W=Wt, R=R, G=G, DA=DA, segs=st['segs'], ZS=ZS)

    return dict(P=PC, D=DC, W=WC, R=RC, G=GC, DA=DAC, segs=segsC, pairD=pairD, KS=KS, strands=len(strands), reach=len(reach), VH=VH, CW=CW, CD=CD,
                zone=zout, ZS=ZS, docks=len(docks))


def save_npz(net, path, meta=None):
    import numpy as np
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = np.float32
    z = net.get('zone')          # the interaction zone (step 8): same layout, Z-prefixed; ZS = its three stones
    zone = {} if not z else dict(ZP=np.array(z['P'], f).reshape(-1, 3), ZD=np.array(z['D'], f).reshape(-1, 4),
                                  ZW=np.array(z['W'], f), ZR=np.array(z['R'], f),
                                  ZG=np.array(z['G'], f).reshape(-1, 3), ZDA=np.array(z['DA'], f).reshape(-1, 4),
                                  ZS=np.array(z['ZS'], f))
    np.savez_compressed(path,
                        P=np.array(net['P'], f).reshape(-1, 3), D=np.array(net['D'], f).reshape(-1, 4),
                        W=np.array(net['W'], f), R=np.array(net['R'], f),
                        G=np.array(net['G'], f).reshape(-1, 3), DA=np.array(net['DA'], f).reshape(-1, 4),
                        pairD=np.array(net['pairD'], f), KS=np.array(net['KS'], f),
                        meta=np.array(json.dumps(meta or {})), **zone)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--venue', default='poc')
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--dens', type=float, default=1.0, help='Hyphae (study slider, 1)')
    ap.add_argument('--conn', type=int, default=7, help='Connections: strands per stone pair (study slider, 7)')
    ap.add_argument('--under', type=float, default=1.0, help='Bottom branches (study default since 9 Dec: 1)')
    ap.add_argument('--edge', type=float, default=1.0, help='Edge reach: bands from the stones to the canvas border (study slider, 1; 0 = none)')
    ap.add_argument('--zone', type=float, default=1.0, help='Zone network: the interaction zone in front of the canvas (study slider, 1; 0 = none)')
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    cw, cd, vh, ks = venue(a.venue)
    t0 = time.time()
    net = generate(a.seed, a.dens, a.conn, a.under, KS=ks, VH=vh, CW=cw, CD=cd, edge=a.edge, zone=a.zone, **zone_args(a.venue))
    out = a.out or os.path.join(ROOT, 'code', 'data', 'networks', 'v10', '%s_seed%d.npz' % (a.venue, a.seed))
    save_npz(net, out, dict(venue=a.venue, seed=a.seed, dens=a.dens, conn=a.conn, under=a.under, edge=a.edge, zone=a.zone, VH=vh, CW=cw, CD=cd))
    print('%s: %d strands + %d edge reaches, %dk segments, zone %dk, %.1f s' % (os.path.relpath(out, ROOT), net['strands'], net['reach'], net['segs'] // 1000,
          (net['zone'] or {}).get('segs', 0) // 1000, time.time() - t0))


if __name__ == '__main__':
    main()
