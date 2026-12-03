"""network_gen.py - the network generator of the web prototype, ported to Python.

Reference: reference/volumetric-mycelium.html ("v2 · Network"): functions rnd / rr,
initNoise, sn (simplex), curl, field, perp, inside, grow, umbel, traceEdge, dijkstra,
sprout, pushEdge, buildNet. Ported line by line, KEEPING THE ORDER OF RANDOM DRAWS, so the
same seed gives the same network as the browser (__dbg.buildSeed(seed) there).

  python3 network_gen.py --seed 123 --shape wall        # prints a summary
  from network_gen import build_net                    # importable from TD as well

Coordinates as in the prototype: metres, the container box centred on the origin with
half sizes H (wall 3.5 x 1.5 x 1, cube 1.5^3, floor 3.5 x 0.6 x 2.5). Conversion to the
installation's coordinates (canvas corner origin) happens when baking, not here.

Pure Python on purpose: grow() / sprout() draw a random number every step, so they can't
be vectorised without breaking seed parity. Slow is fine: networks are pre-baked.
"""

import math
import sys

SHAPES = {'wall': (3.5, 1.5, 1.0), 'cube': (1.5, 1.5, 1.5), 'floor': (3.5, 0.6, 2.5)}
DEFAULTS = dict(nodes=40, conn=0.35, branch=0.55, twigs=0.45, umbel=0.5, fscale=1.6)
VEL0 = 0.55


class Gen:
    def __init__(self, seed, H, settings=None):
        self.seed = int(seed)
        self.H = tuple(H)
        self.S = dict(DEFAULTS, **(settings or {}))
        self.P = [0] * 512

    # ------------------------------------------------------------ random (Park-Miller)
    def rnd(self):
        self.seed = (self.seed * 16807) % 2147483647
        return (self.seed - 1) / 2147483646

    def rr(self, a, b):
        return a + (b - a) * self.rnd()

    # ------------------------------------------------------------ vectors (as V in the HTML)
    @staticmethod
    def hypot(a, b, c):
        """V8's Math.hypot (Kahan-compensated, scaled by the max), bit for bit."""
        xs = (abs(a), abs(b), abs(c))
        m = max(xs)
        if m == 0:
            return 0.0
        if m == math.inf:
            return math.inf
        s = 0.0
        comp = 0.0
        for x in xs:
            n = x / m
            summand = n * n - comp
            prelim = s + summand
            comp = (prelim - s) - summand
            s = prelim
        return math.sqrt(s) * m

    def norm(self, a):
        l = self.hypot(a[0], a[1], a[2]) or 1
        return (a[0] / l, a[1] / l, a[2] / l)

    def vlen(self, a):
        return self.hypot(a[0], a[1], a[2])

    @staticmethod
    def add(a, b):
        return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

    @staticmethod
    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    @staticmethod
    def mul(a, s):
        return (a[0] * s, a[1] * s, a[2] * s)

    @staticmethod
    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    @staticmethod
    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    # ------------------------------------------------------------ noise
    G3 = ((1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1),
          (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1))

    def init_noise(self):
        p = list(range(256))
        for i in range(255, 0, -1):
            j = math.floor(self.rnd() * (i + 1))
            p[i], p[j] = p[j], p[i]
        self.P = [p[i & 255] for i in range(512)]

    def sn(self, x, y, z):
        P, G3 = self.P, self.G3
        F, G = 1 / 3, 1 / 6
        s = (x + y + z) * F
        i, j, k = math.floor(x + s), math.floor(y + s), math.floor(z + s)
        t = (i + j + k) * G
        x0, y0, z0 = x - i + t, y - j + t, z - k + t
        if x0 >= y0:
            if y0 >= z0:
                i1, j1, k1, i2, j2, k2 = 1, 0, 0, 1, 1, 0
            elif x0 >= z0:
                i1, j1, k1, i2, j2, k2 = 1, 0, 0, 1, 0, 1
            else:
                i1, j1, k1, i2, j2, k2 = 0, 0, 1, 1, 0, 1
        else:
            if y0 < z0:
                i1, j1, k1, i2, j2, k2 = 0, 0, 1, 0, 1, 1
            elif x0 < z0:
                i1, j1, k1, i2, j2, k2 = 0, 1, 0, 0, 1, 1
            else:
                i1, j1, k1, i2, j2, k2 = 0, 1, 0, 1, 1, 0
        X = (x0, x0 - i1 + G, x0 - i2 + 2 * G, x0 - 1 + 3 * G)
        Y = (y0, y0 - j1 + G, y0 - j2 + 2 * G, y0 - 1 + 3 * G)
        Z = (z0, z0 - k1 + G, z0 - k2 + 2 * G, z0 - 1 + 3 * G)
        ii, jj, kk = i & 255, j & 255, k & 255
        gi = (P[ii + P[jj + P[kk]]], P[ii + i1 + P[jj + j1 + P[kk + k1]]],
              P[ii + i2 + P[jj + j2 + P[kk + k2]]], P[ii + 1 + P[jj + 1 + P[kk + 1]]])
        n = 0.0
        for c in range(4):
            tt = 0.6 - X[c] * X[c] - Y[c] * Y[c] - Z[c] * Z[c]
            if tt > 0:
                tt *= tt
                g = G3[gi[c] % 12]
                n += tt * tt * (g[0] * X[c] + g[1] * Y[c] + g[2] * Z[c])
        return 32 * n

    def curl(self, x, y, z):
        e = 0.05
        sn = self.sn
        a = lambda X, Y, Z: sn(X, Y, Z)
        b = lambda X, Y, Z: sn(X + 31.4, Y + 12.7, Z + 5.3)
        c = lambda X, Y, Z: sn(X - 17.9, Y + 41.2, Z - 8.8)
        return ((c(x, y + e, z) - c(x, y - e, z)) - (b(x, y, z + e) - b(x, y, z - e)),
                (a(x, y, z + e) - a(x, y, z - e)) - (c(x + e, y, z) - c(x - e, y, z)),
                (b(x + e, y, z) - b(x - e, y, z)) - (a(x, y + e, z) - a(x, y - e, z)))

    # ------------------------------------------------------------ field, helpers
    def field(self, p, fm):
        f = fm / self.S['fscale']
        v = list(self.norm(self.curl(p[0] * f, p[1] * f, p[2] * f)))
        m = 0.35
        H = self.H
        for a in range(3):
            d = abs(p[a]) - (H[a] - m)
            if d > 0:
                v[a] -= math.copysign(1.0, p[a]) * (d / m) * 2.2 if p[a] != 0 else 0.0
        return tuple(v)

    def perp(self, d):
        a = (1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0)
        u = self.norm(self.cross(d, a))
        w = self.cross(d, u)
        t = self.rnd() * 6.283
        return self.add(self.mul(u, math.cos(t)), self.mul(w, math.sin(t)))

    def inside(self, p, t):
        H = self.H
        return abs(p[0]) < H[0] + t and abs(p[1]) < H[1] + t and abs(p[2]) < H[2] + t

    # ------------------------------------------------------------ grow (hyphae, twigs, flowers)
    def grow(self, seeds, budget=600000, gen=0, hl=1.0, PA=None):
        """gen / hl / PA: the v9 additions (opt.gen = further generations of side hyphae,
        opt.hl = hyphae length, PA = the anchor of every flower point). Defaults = v2."""
        S = self.S
        L, D, PT, PD, paths, AN = [], [], [], [], [], []
        inert = (0.975, 0.9, 0.8, 0.985)
        ds = (0.03, 0.025, 0.02, 0.012)
        vel = (0.55, 0.45, 0.4, 0.5)
        fm = (0.55, 1.2, 2.4, 1)
        pB = (3.2 * S['branch'], 3.5 * S['branch'], 6 * S['twigs'], 0)
        ang = (0.45, 0.6, 0.8, 0)
        pT = (22 * S['twigs'], 30 * S['twigs'], 0, 0)
        q = list(seeds)
        qi = 0
        segs = 0
        while qi < len(q) and segs < budget:
            b = q[qi]
            qi += 1
            an = b.get('an', -1)
            p = tuple(b['p'])
            d = self.norm(b['d'])
            birth = b['birth']
            length = 0.0
            lv = b['lv']
            gn = b.get('gn', 0)
            path = {'p': [p], 'b': [birth]} if lv < 2 else None
            sd = self.rnd()
            while length < b['max']:
                f = (0, 0, 0) if lv == 3 else self.field(p, fm[lv])
                jit = (self.rnd() - 0.5, self.rnd() - 0.5, self.rnd() - 0.5)
                d = self.norm(self.add(self.mul(d, inert[lv]), self.add(self.mul(f, 1 - inert[lv]), self.mul(jit, 0.04 * lv))))
                np_ = self.add(p, self.mul(d, ds[lv]))
                nb = birth + ds[lv] / vel[lv]
                L.extend((p[0], p[1], p[2], np_[0], np_[1], np_[2]))
                D.extend((birth, lv, sd, 0, nb, lv, sd, 0))
                AN.extend((an, an))
                segs += 1
                if lv == 0:
                    for o in (0.006, -0.006):
                        ax = self.mul(self.norm(self.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))), o)
                        L.extend((p[0] + ax[0], p[1] + ax[1], p[2] + ax[2], np_[0] + ax[0], np_[1] + ax[1], np_[2] + ax[2]))
                        D.extend((birth, lv, sd, 0, nb, lv, sd, 0))
                        AN.extend((an, an))
                p = np_
                birth = nb
                length += ds[lv]
                if path:
                    path['p'].append(p)
                    path['b'].append(birth)
                if not self.inside(p, 0.15):
                    break
                if lv < 3 and self.rnd() < pB[lv] * ds[lv]:
                    pp = self.perp(d)
                    cd = self.norm(self.add(d, self.mul(pp, math.tan(ang[lv] * self.rr(0.5, 1.2)))))
                    cl = min(self.rr(0.05, 0.22) if lv == 2 else ((b['max'] - length) * self.rr(0.25, 0.6) + 0.2) * (hl if lv == 1 else 1),
                             0.25 if lv == 2 else 2.5 * hl)
                    q.append({'p': p, 'd': cd, 'birth': birth, 'lv': lv + 1, 'max': cl, 'an': an, 'gn': gn})
                    if lv == 2 and self.rnd() < 0.5:
                        dd = self.norm(self.add(d, self.mul(self.perp(d), 0.9)))
                        q.append({'p': p, 'd': dd, 'birth': birth, 'lv': 3, 'max': self.rr(0.04, 0.15), 'an': an})
                if gen and lv == 2 and gn < gen and length > 0.15 and self.rnd() < 1.6 * S['branch'] * ds[lv]:
                    cd2 = self.norm(self.add(d, self.mul(self.perp(d), math.tan(self.rr(0.35, 0.8)))))
                    q.append({'p': p, 'd': cd2, 'birth': birth, 'lv': 2,
                              'max': min(2, (b['max'] - length) * self.rr(0.4, 0.8) + 0.25 * hl), 'an': an, 'gn': gn + 1})
                if pT[lv] and self.rnd() < pT[lv] * ds[lv]:
                    pp = self.perp(d)
                    td = self.norm(self.add(d, self.mul(pp, math.tan(self.rr(0.35, 0.9)))))
                    q.append({'p': p, 'd': td, 'birth': birth, 'lv': 3, 'max': self.rr(0.06, 0.45 if lv == 0 else 0.3), 'an': an})
                if lv == 1 and self.rnd() < S['umbel'] * 0.25 * ds[lv]:
                    self.umbel(p, d, birth, PT, PD, L, D, AN, an, PA)
            if (lv == 1 or lv == 2) and self.rnd() < S['umbel'] * 0.45:
                self.umbel(p, d, birth, PT, PD, L, D, AN, an, PA)
            if path and len(path['p']) > 4:
                paths.append(path)
        mb = max((D[i] for i in range(0, len(D), 4)), default=0.0)
        return {'AN': AN, 'L': L, 'D': D, 'PT': PT, 'PD': PD, 'paths': paths, 'maxBirth': mb}

    def umbel(self, p, d, birth, PT, PD, L, D, AN, an=-1, PA=None):
        n = math.floor(self.rr(7, 18))
        r = self.rr(0.05, 0.11)
        sd = self.rnd()
        for _ in range(n):
            k = self.rr(0.2, 0.8)
            dr = self.norm(self.add(self.mul(d, k), self.mul(self.perp(d), 1)))
            e = self.add(p, self.mul(dr, r * self.rr(0.6, 1.1)))
            b2 = birth + 0.25 + self.rnd() * 0.3
            L.extend((p[0], p[1], p[2], e[0], e[1], e[2]))
            D.extend((birth, 2.5, sd, 0, b2, 2.5, sd, 0))
            if AN is not None:
                AN.extend((an, an))
            PT.extend(e)
            PD.extend((b2, self.rr(0.7, 1.3), sd, 1))
            if PA is not None:
                PA.append(an)
        PT.extend(p)
        PD.extend((birth + 0.2, 1.6, sd, 1))
        if PA is not None:
            PA.append(an)

    # ------------------------------------------------------------ v2 network
    def trace_edge(self, A, B):
        pts = [tuple(A)]
        p = tuple(A)
        tv = self.norm(self.sub(B, A))
        d = self.norm(self.add(tv, self.mul(self.perp(tv), 0.7)))
        ds = 0.03
        for i in range(4000):
            to = self.sub(B, p)
            dist = self.vlen(to)
            if dist < ds * 1.5:
                break
            f = self.field(p, 0.9)
            w = 0.06 + 0.5 * max(0, 1 - dist / 0.7) + i * 0.0006
            d = self.norm(self.add(self.mul(d, 0.9), self.add(self.mul(f, 0.055), self.mul(self.norm(to), w))))
            p = self.add(p, self.mul(d, ds))
            pts.append(p)
        pts.append(tuple(B))
        s = [0.0]
        for i in range(1, len(pts)):
            s.append(s[i - 1] + self.vlen(self.sub(pts[i], pts[i - 1])) / VEL0)
        return {'pts': pts, 's': s, 'T': s[-1]}

    @staticmethod
    def dijkstra(n, adj, init):
        d = list(init)
        done = [False] * n
        while True:
            u, b = -1, math.inf
            for i in range(n):
                if not done[i] and d[i] < b:
                    b, u = d[i], i
            if u < 0:
                break
            done[u] = True
            for v, w in adj[u]:
                if d[u] + w < d[v]:
                    d[v] = d[u] + w
        return d

    def sprout(self, e, bOf, seeds, A, hyl=1.0):
        S = self.S
        ds = 0.03
        for i in range(1, len(e['pts']) - 2):
            p = e['pts'][i]
            d = self.norm(self.sub(e['pts'][i + 1], p))
            b0 = bOf(e['s'][i])
            hy = self.rnd() < 2.2 * S['branch'] * ds
            tw = self.rnd() < 20 * S['twigs'] * ds
            if not hy and not tw:
                continue
            an = len(A['B'])
            A['E'].append(A['ei'])
            A['S'].append(e['s'][i])
            A['B'].append(b0)
            A['H'].append(-1)
            if hy:
                pp = self.perp(d)
                seeds.append({'p': p, 'd': self.norm(self.add(d, self.mul(pp, math.tan(self.rr(0.4, 0.9))))),
                              'birth': b0, 'lv': 1, 'max': self.rr(0.3, 1.4) * hyl, 'an': an})
            if tw:
                pp = self.perp(d)
                seeds.append({'p': p, 'd': self.norm(self.add(d, self.mul(pp, math.tan(self.rr(0.35, 0.9))))),
                              'birth': b0, 'lv': 3, 'max': self.rr(0.05, 0.35), 'an': an})

    def push_edge(self, e, bOf, sd, L, D, AN, VE=None, VS=None, ei=0):
        path = {'p': e['pts'], 'b': [bOf(x) for x in e['s']], 'mono': False}
        for i in range(len(e['pts']) - 1):
            p, np_ = e['pts'][i], e['pts'][i + 1]
            b0, b1 = path['b'][i], path['b'][i + 1]
            d = self.norm(self.sub(np_, p))
            ax = self.norm(self.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
            for o in (0, 0.006, -0.006):
                a = self.mul(ax, o)
                L.extend((p[0] + a[0], p[1] + a[1], p[2] + a[2], np_[0] + a[0], np_[1] + a[1], np_[2] + a[2]))
                D.extend((b0, 0, sd, 0, b1, 0, sd, 0))
                AN.extend((-1, -1))
                if VE is not None:
                    VE.extend((ei, ei))
                    VS.extend((e['s'][i], e['s'][i + 1]))
        return path

    def build_net(self, fixed=None, v9=False, ks_pairs=False):
        """fixed: optional list of hub positions placed FIRST (keystones); the other hubs are
        spread around them with the same best-candidate rule. Without it, identical to the
        browser's buildNet (seed parity). v9=True: the study's v9 build (all neighbour links,
        hyphae length S['hyl'], S['gens'] generations of side hyphae, budget 900k, flower anchors
        in v2['PA']). ks_pairs (30 Nov, Halim: the network between two stones goes straight
        between them): also a link between every pair of fixed hubs (keystones); their indices
        in self.ks_links."""
        S, H = self.S, self.H
        N = S['nodes']
        hubs = [tuple(f) for f in (fixed or [])]
        fx, fz = (S['fill'], S['fill']) if S.get('fill') else (0.86, 0.82)   # 3 Dec: S['fill'] = how far
        for _ in range(N - len(hubs)):                                      # to the edges (study: .86 / .82)
            best, bd = None, -1
            for _k in range(14):
                c = (self.rr(-1, 1) * H[0] * fx, self.rr(-1, 1) * H[1] * 0.82, self.rr(-1, 1) * H[2] * fz)
                m = math.inf
                for h in hubs:
                    m = min(m, self.vlen(self.sub(c, h)))
                if m > bd:
                    bd, best = m, c
            hubs.append(best)
        # Gabriel graph -> spanning tree (Kruskal) + a share of the loops
        sp = math.cbrt(8 * H[0] * H[1] * H[2] / N)
        cand = []
        for a in range(N):
            for b in range(a + 1, N):
                dd = self.vlen(self.sub(hubs[a], hubs[b]))
                m = self.mul(self.add(hubs[a], hubs[b]), 0.5)
                r2 = dd * dd / 4
                ok = True
                for c in range(N):
                    if not ok:
                        break
                    if c == a or c == b:
                        continue
                    q = self.sub(hubs[c], m)
                    if self.dot(q, q) < r2:
                        ok = False
                if ok:
                    cand.append((a, b, dd))
        cand.sort(key=lambda x: x[2])
        par = list(range(N))

        def fd(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        E = []
        for c in cand:
            ra, rb = fd(c[0]), fd(c[1])
            if ra != rb:
                par[ra] = rb
                E.append(c)
            elif c[2] < sp * 2.2 and self.rnd() < (1 if v9 else S['conn']):
                E.append(c)
        self.ks_links = []
        if ks_pairs and fixed:
            have = {(min(a, b), max(a, b)) for a, b, _ in E}
            K = len(fixed)
            for a in range(K):
                for b in range(a + 1, K):
                    if (a, b) not in have:
                        E.append((a, b, self.vlen(self.sub(hubs[a], hubs[b]))))
            self.ks_links = [i for i, (a, b, _) in enumerate(E) if a < K and b < K]
        tr = []
        for a, b, _dd in E:
            e = self.trace_edge(hubs[a], hubs[b])
            e.update(a=a, b=b)
            tr.append(e)
        adj = [[] for _ in hubs]
        for e in tr:
            adj[e['a']].append((e['b'], e['T']))
            adj[e['b']].append((e['a'], e['T']))
        root = math.floor(self.rnd() * N)
        init = [math.inf] * N
        init[root] = 0
        dR = self.dijkstra(N, adj, init)
        L, D, AN, VE, VS, paths, seeds = [], [], [], [], [], [], []
        A = {'E': [], 'S': [], 'B': [], 'H': [], 'ei': 0}
        for ei, e in enumerate(tr):
            a, b, T = e['a'], e['b'], e['T']
            bOf = (lambda a, b, T: (lambda s: min(dR[a] + s, dR[b] + T - s)))(a, b, T)
            paths.append(self.push_edge(e, bOf, self.rnd(), L, D, AN, VE, VS, ei))
            A['ei'] = ei
            self.sprout(e, bOf, seeds, A, S.get('hyl', 1.6) if v9 else 1.0)
        nE = len(L) // 3
        PT, PD, PAh = [], [], []
        for i, h in enumerate(hubs):
            PT.extend(h)
            PD.extend((dR[i] + 0.1, 4, self.rnd(), 1))
        for i, h in enumerate(hubs):
            an = len(A['B'])
            A['E'].append(-1)
            A['S'].append(0)
            A['B'].append(dR[i])
            A['H'].append(i)
            dirv = self.norm((self.rnd() - 0.5, self.rnd() - 0.5, self.rnd() - 0.5))
            self.umbel(h, dirv, dR[i], PT, PD, L, D, AN, an, PAh)
        subPA = []
        if v9:
            sub = self.grow(seeds, budget=900000, gen=int(S.get('gens', 2)), hl=S.get('hyl', 1.6), PA=subPA)
        else:
            sub = self.grow(seeds, budget=450000)
        Lf, Df, ANf = L + sub['L'], D + sub['D'], AN + sub['AN']
        PTf, PDf = PT + sub['PT'], PD + sub['PD']
        mb = max((Df[i] for i in range(0, len(Df), 4)), default=0.0)
        return {'L': Lf, 'D': Df, 'PT': PTf, 'PD': PDf, 'paths': paths, 'maxBirth': mb,
                'v2': {'hy': sub['paths'], 'N': N, 'hubs': hubs, 'tr': tr, 'adj': adj, 'dR': dR,
                       'root': root, 'nE': nE, 'VE': VE, 'VS': VS, 'AN': ANf, 'A': A, 'PA': PAh + subPA}}


def build_net(seed, shape='wall', H=None, settings=None):
    """Same as the browser's __dbg.buildSeed(seed): seed, shuffle the noise table, buildNet."""
    g = Gen(seed, H or SHAPES[shape], settings)
    g.init_noise()
    return g.build_net()


# ---------------------------------------------------------------- project extension
# Keystones as fixed hubs + one strand per keystone pair (docs/td-port-plan-v2-v4.md,
# "Adapted to this project"). Not in the browser prototype: no seed parity expected here.

def pair_strand(g, A, B, hyphae=True):
    """A traced strand from keystone A to keystone B (same tracer as the network links) plus
    a few side hyphae like the prototype's touch4. Every point carries sA (birth-units from
    A) and sB (from B), so a runtime clock can grow it from A, from B, or from both.
    'hyphae' is a list of paths (each a list of (pos, sA, sB, level))."""
    e = g.trace_edge(A, B)
    T = e['T']
    pts = [(p, s, T - s, 0) for p, s in zip(e['pts'], e['s'])]       # (pos, sA, sB, level)
    hy = []
    if hyphae:
        seeds = []
        for i in range(4, len(e['pts']) - 4, 9):
            if g.rnd() < 0.6:
                d = g.norm(g.sub(e['pts'][i + 1], e['pts'][i]))
                seeds.append({'p': e['pts'][i], 'd': g.norm(g.add(d, g.mul(g.perp(d), 0.8))),
                              'birth': e['s'][i], 'lv': 1, 'max': g.rr(0.2, 0.7), 'an': i})
        sub = g.grow(seeds, budget=8000)
        for path in sub['paths']:
            # a hypha belongs to the strand point it sprouted from: sA = that point's sA + its
            # own birth offset, sB likewise, so it appears right after the strand reaches there
            b0 = path['b'][0]
            k = min(range(len(e['pts'])), key=lambda j: g.vlen(g.sub(e['pts'][j], path['p'][0])))
            hy.append([(p, e['s'][k] + (b - b0), T - e['s'][k] + (b - b0), 1)
                       for p, b in zip(path['p'], path['b'])])
    return {'T': T, 'pts': pts, 'hyphae': hy}      # hyphae: list of paths of (pos, sA, sB, level)


def visitor_anchors(H, zone, spacing):
    """Visitor start points: a grid across the interaction zone, which lies beyond the
    canvas edge on the visitors' side (z from +H.z to +H.z + zone depth), spacing m apart,
    near the top of the volume (y = 0.8 H.y: at the visitors' feet). zone = (width, depth)
    in metres; the zone is centred on the canvas in x."""
    zw, zd = zone
    nx, nz = max(1, round(zw / spacing)), max(1, round(zd / spacing))
    return [(-zw / 2 + (i + 0.5) * zw / nx, 0.8 * H[1], H[2] + (j + 0.5) * zd / nz)
            for j in range(nz) for i in range(nx)]


def feet_ring(g, R=0.3):
    """A ring of mycelium around a visitor's feet, in local coordinates: the person at the
    origin, the ring's FRONT at -z (it gets turned toward the person's branch at runtime).
    It starts at the back (+z) and grows around both sides (two half-rings, births = arc
    length / VEL0) until the halves meet at the front, where the visitor branch takes over.
    Main path drawn like the links (push_edge: 3 lines), side hyphae + twigs (sprout + grow)
    and a few small flower heads. Returns L, D, PT, PD (flat, like build_net) and the birth
    at the front (T_front)."""
    L, D, AN, PT, PD, seeds = [], [], [], [], [], []
    A = {'E': [], 'S': [], 'B': [], 'H': [], 'ei': 0}
    ph = [g.rnd() * 6.283 for _ in range(4)]
    amp = (g.rr(0.05, 0.12), g.rr(0.03, 0.08))
    t_front = 0.0
    for side in (1, -1):
        pts = []
        n = max(8, int(math.pi * R / 0.03))
        for i in range(n + 1):
            th = math.pi * i / n                                  # 0 back .. pi front
            r = R * (1 + amp[0] * math.sin(2 * th + ph[0]) + amp[1] * math.sin(3 * th + ph[1]))
            y = 0.04 * math.sin(2 * th + ph[2]) + 0.02 * math.sin(5 * th + ph[3])
            pts.append((side * r * math.sin(th), y, r * math.cos(th)))
        sarc = [0.0]
        for i in range(1, len(pts)):
            sarc.append(sarc[-1] + g.vlen(g.sub(pts[i], pts[i - 1])) / VEL0)
        e = {'pts': pts, 's': sarc, 'T': sarc[-1]}
        t_front = max(t_front, sarc[-1])
        g.push_edge(e, lambda s: s, g.rnd(), L, D, AN)
        g.sprout(e, lambda s: s, seeds, A)
        for k in range(2):                                        # a couple of flower heads
            i = int(len(pts) * g.rr(0.2, 0.8))
            p = pts[i]
            out = g.norm((p[0], 0.0, p[2]))
            g.umbel(p, g.norm(g.add(out, (0, 0.6, 0))), sarc[i], PT, PD, L, D, AN)
    sub = g.grow(seeds, budget=6000)
    L, D, PT, PD = L + sub['L'], D + sub['D'], PT + sub['PT'], PD + sub['PD']
    return {'L': L, 'D': D, 'PT': PT, 'PD': PD, 'T_front': t_front, 'R': R}


def feet_rings(seed, settings=None, n=6, scale=1.0):
    """n ring variants (radius 0.27-0.34 m x scale), from their own generator (a roomy container
    around the origin), so they never change the web. scale: venue network.feet_ring_scale
    (3 Dec, Halim: rings 1.5 x bigger on the PoC)."""
    g = Gen(seed + 104729, (1.5, 1.0, 1.5), settings)
    g.init_noise()
    return [feet_ring(g, R=g.rr(0.27, 0.34) * scale) for _ in range(n)]


def build_venue_net(seed, H, keystones, settings=None, zone=None, visitor_spacing=0.33,
                    visitor_reach=1.2):
    """The PoC / show network: keystones (id, (x, y, z) in generator coords) are fixed hubs,
    and every keystone pair gets its own strand, baked separately from the idle web.
    Visitor strands (ids V000, V001, ...; zone = (width, depth) of the interaction zone):
    from every point of a grid across the zone (visitor_anchors) to the hub nearest to
    where it enters the canvas, but at least visitor_reach m inside, so a branch grows
    from a person's feet across the edge into the web. They use their own generator whose
    volume also covers the zone (the web's generator walls would push them back), and are
    baked last, so the web and the keystone strands don't change."""
    g = Gen(seed, H, settings)
    g.init_noise()
    net = g.build_net(fixed=[k[1] for k in keystones])
    strands = {}
    for i in range(len(keystones)):
        for j in range(i + 1, len(keystones)):
            strands[(keystones[i][0], keystones[j][0])] = pair_strand(g, keystones[i][1], keystones[j][1])
    hubs = net['v2']['hubs']
    anchors = visitor_anchors(H, zone, visitor_spacing) if zone else []
    if anchors:
        zd = zone[1]
        gv = Gen(seed + 7919, (H[0], H[1], H[2] + zd), settings)    # volume incl. the zone
        gv.init_noise()
        for i, A in enumerate(anchors):
            edge = (A[0], 0.0, H[2])                                  # where it enters the canvas
            far = [k for k in range(len(hubs)) if gv.vlen(gv.sub(hubs[k], edge)) >= visitor_reach]
            h = min(far or range(len(hubs)), key=lambda k: gv.vlen(gv.sub(hubs[k], edge)))
            strands[('V%03d' % i, 'H%02d' % h)] = pair_strand(gv, A, hubs[h])
    net['keystones'] = keystones
    net['strands'] = strands
    net['visitor_anchors'] = anchors
    return net


def summary(net):
    v = net['v2']
    return {'nodes': v['N'], 'links': len(v['tr']), 'root': v['root'], 'maxBirth': net['maxBirth'],
            'lineVerts': len(net['L']) // 3, 'dots': len(net['PT']) // 3, 'hyphaePaths': len(v['hy']),
            'hub0': v['hubs'][0], 'hubLast': v['hubs'][-1]}


if __name__ == '__main__':
    import argparse
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=123)
    ap.add_argument('--shape', default='wall', choices=sorted(SHAPES))
    a = ap.parse_args()
    t0 = time.perf_counter()
    net = build_net(a.seed, a.shape)
    s = summary(net)
    s['seconds'] = round(time.perf_counter() - t0, 2)
    for k, v in s.items():
        print(f'{k}: {v}')
    sys.exit(0)
