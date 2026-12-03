"""network_v9.py - v9 · Adaptive network, generated in Python for ANY floor size.

Port of the study's init8 + buildNet in v9 mode (reference/volumetric-mycelium.html#v9,
__dbg.export9()), on top of network_gen.Gen (same random numbers and noise as the browser).
Writes the same .npz layout as the study's export (docs/td-port-plan-v9.md, section 1), so the
TD side does not care where a network came from.

Adjustable (Halim, 28 Nov: "make it adjustable, filling the volume with enough seed to create a
new network if dimensions change"):
  - the volume comes from the floor size (width x depth) and a height,
  - the NODE COUNT follows the floor area at a fixed density (the study's 40 nodes on 7 x 7 m =
    0.816 nodes / m2), so a smaller or bigger floor gets the same spacing, not the same count,
  - keystones are fixed nodes at given positions (the venue's pedestals), placed first; the
    other nodes fill the volume around them with the study's best-candidate rule.
Without keystone positions it picks them like the study (six nodes spread far apart).

  # the study's network (parity check): floor 7 x 7 x 2 m, 40 nodes, keystones picked
  python3 network_v9.py --seed 1201 --size 7 7 2 --nodes 40
  # a venue: size + keystones from config/venue_<name>.json, nodes from the density
  python3 network_v9.py --venue poc --seeds 1-10
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from network_gen import Gen  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
V9 = dict(nodes=40, conn=0.35, branch=0.55, twigs=0.45, umbel=0.5, fscale=1.6, gens=2, hyl=1.6)
DENSITY = 40 / 49.0                      # nodes per m2 of floor (the study: 40 on 7 x 7 m)
OFF = (0, 0.006, -0.006, 0.013, -0.013)  # the five strands of a link (centre, inner, outer pairs)
SPREAD = (0, 0.045, -0.045, 0.09, -0.09)  # 'branches' (29 Nov): strand offset at the middle, x link length


KS_STRANDS = 15                            # 30 Nov: keystone links get many fine strands


def _ks_off(cp, ei, t, L, spread):
    """Halim, 30 Nov ('not thicker but more dense, constantly forming and dissolving'): the
    strands of a keystone link: 0 at both stones, widest in the middle at an amount of its own
    (2-7 % of the link length either side, at most 20 cm), each with its own wobble."""
    if cp == 0:
        return 0.0
    h = (math.sin(ei * 7.31 + cp * 19.17) * 43758.5453) % 1.0
    side = 1.0 if cp % 2 else -1.0
    a = side * min(0.2, (0.02 + 0.05 * h) * spread * L)
    ph = (math.sin(ei * 12.9898 + cp * 78.233) * 43758.5453) % 1.0 * 2 * math.pi
    return a * math.sin(math.pi * t) * (1 + 0.45 * math.sin(2 * math.pi * t * (1 + h) + ph))


def _branch_off(cp, ei, t, L, spread):
    """Halim, 29 Nov: the strands of a link as separate branches between the same two nodes, not
    a bundle (which read as one bold line). Offset across the link: 0 at both nodes, widest in the
    middle (spread x link length), plus a small wobble of its own per strand."""
    a = SPREAD[cp] * spread * L
    if not a:
        return 0.0
    ph = (math.sin(ei * 12.9898 + cp * 78.233) * 43758.5453) % 1.0 * 2 * math.pi
    return a * math.sin(math.pi * t) * (1 + 0.35 * math.sin(2 * math.pi * t + ph))


def node_count(width, depth, density=DENSITY, keystones=0):
    return max(int(round(density * width * depth)), keystones + 2)


def build_v9(seed, H, nodes=None, keystones=None, settings=None, density=DENSITY, spread=None, ks_links=False):
    """H: half sizes (x, y, z) in metres, y up. keystones: list of (x, y, z) or None.
    spread: None = the study's tight strand bundle (bit for bit); a number = strands fan out into
    separate branches (1 = SPREAD as is).
    Returns the export9 arrays as Python lists + meta."""
    S = dict(V9, **(settings or {}))
    if nodes is None:
        nodes = node_count(2 * H[0], 2 * H[2], density, len(keystones or []))
    S['nodes'] = int(nodes)
    g = Gen(seed, H, S)
    g.init_noise()
    nt = g.build_net(fixed=keystones, v9=True, ks_pairs=bool(ks_links and keystones))
    n2 = nt['v2']
    tr, A, N, hubs = n2['tr'], n2['A'], n2['N'], n2['hubs']
    vlen = g.vlen
    if keystones:
        ks = list(range(len(keystones)))          # fixed nodes come first
    else:                                         # the study: six hubs spread far apart
        ks = [0]
        while len(ks) < min(6, N):
            bi, bd = -1, -1
            for i in range(N):
                if i in ks:
                    continue
                m = min(vlen(g.sub(hubs[k], hubs[i])) for k in ks)
                if m > bd:
                    bd, bi = m, i
            ks.append(bi)
    Lp, Dp, Ep = [], [], []
    ksl = set(getattr(g, 'ks_links', []))
    for ei, e in enumerate(tr):                    # links rebuilt as five close strands
        sd = g.rnd()
        pts, s = e['pts'], e['s']
        if spread:                                 # branches: offset per point along a smooth normal
            m = len(pts)
            L = sum(vlen(g.sub(pts[i + 1], pts[i])) for i in range(m - 1))
            T = s[-1] or 1.0
            nrm = []
            for i in range(m):
                d = g.norm(g.sub(pts[min(i + 1, m - 1)], pts[max(i - 1, 0)]))
                nrm.append(g.norm(g.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))))
            onks = ei in ksl
            for i in range(m - 1):
                for cp in range(KS_STRANDS if onks else len(OFF)):
                    q = []
                    for j in (i, i + 1):
                        o = (_ks_off if onks else _branch_off)(cp, ei, s[j] / T, L, spread)
                        q.extend(g.add(pts[j], g.mul(nrm[j], o)))
                    Lp.extend(q)
                    Dp.extend((0, 0, sd, 0, 0, 0, sd, 0))
                    Ep.extend((ei, s[i], -1, cp, ei, s[i + 1], -1, cp))
            continue
        for i in range(len(pts) - 1):
            p, np_ = pts[i], pts[i + 1]
            d = g.norm(g.sub(np_, p))
            ax = g.norm(g.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
            for cp, o in enumerate(OFF):
                a = g.mul(ax, o)
                Lp.extend((p[0] + a[0], p[1] + a[1], p[2] + a[2], np_[0] + a[0], np_[1] + a[1], np_[2] + a[2]))
                Dp.extend((0, 0, sd, 0, 0, 0, sd, 0))
                Ep.extend((ei, s[i], -1, cp, ei, s[i + 1], -1, cp))
    L, D, AN = nt['L'], nt['D'], n2['AN']
    nv = len(L) // 3
    for v in range(n2['nE'], nv):                  # hyphae, twigs, flowers from the v2 build
        an = AN[v]
        if an < 0:
            continue
        b, h = D[v * 4], A['H'][an]
        Lp.extend(L[v * 3:v * 3 + 3])
        Dp.extend(D[v * 4:v * 4 + 4])
        Ep.extend((-(h + 1) if h >= 0 else A['E'][an], 0 if h >= 0 else A['S'][an], max(0, b - A['B'][an]), 0))
    Pp, PDp, PEp = [], [], []
    for i in range(N):
        Pp.extend(hubs[i])
        PDp.extend((0, 3.4 if i in ks else 2.4, g.rnd(), 1))
        PEp.extend((-(i + 1), 0, -1, 0))
    PT, PD, PA = nt['PT'], nt['PD'], n2['PA']
    for k in range(N, len(PT) // 3):
        an = PA[k - N] if k - N < len(PA) else -1
        if an < 0:
            continue
        h, b = A['H'][an], PD[k * 4]
        Pp.extend(PT[k * 3:k * 3 + 3])
        PDp.extend((PD[k * 4], PD[k * 4 + 1], PD[k * 4 + 2], 1))
        PEp.extend((-(h + 1) if h >= 0 else A['E'][an], 0 if h >= 0 else A['S'][an], max(0, b - A['B'][an]), 0))
    md = [0.0] * len(tr)
    for v in range(len(Ep) // 4):
        i, dl = int(Ep[v * 4]), Ep[v * 4 + 2]
        if i >= 0 and dl >= 0:
            md[i] = max(md[i], dl)
    meta = dict(seed=int(seed), version=9, H=list(H), params={k: S[k] for k in ('nodes', 'branch', 'twigs', 'umbel', 'fscale', 'gens', 'hyl', 'fill') if k in S},
                density=density, fixed_keystones=bool(keystones), spread=spread)
    meta['ks_links'] = list(getattr(g, 'ks_links', []))
    return dict(meta=meta, keystones=ks, ks_links=meta['ks_links'], nodes=[list(h) for h in hubs],
                edges=[(e['a'], e['b']) for e in tr], edge_T=[e['T'] for e in tr], edge_maxdel=md,
                line_pos=Lp, line_attr=Dp, line_edge=Ep, pt_pos=Pp, pt_attr=PDp, pt_edge=PEp)


def save_npz(net, path):
    import numpy as np
    f32 = np.float32
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path,
                        line_pos=np.asarray(net['line_pos'], f32).reshape(-1, 3), line_attr=np.asarray(net['line_attr'], f32).reshape(-1, 4),
                        line_edge=np.asarray(net['line_edge'], f32).reshape(-1, 4), pt_pos=np.asarray(net['pt_pos'], f32).reshape(-1, 3),
                        pt_attr=np.asarray(net['pt_attr'], f32).reshape(-1, 4), pt_edge=np.asarray(net['pt_edge'], f32).reshape(-1, 4),
                        nodes=np.asarray(net['nodes'], f32), keystones=np.asarray(net['keystones'], np.int32),
                        edges=np.asarray(net['edges'], np.int32).reshape(-1, 2), edge_T=np.asarray(net['edge_T'], f32),
                        edge_maxdel=np.asarray(net['edge_maxdel'], f32),
                        ks_links=np.asarray(net.get('ks_links', []), np.int32), meta=json.dumps(net['meta']))


def venue_v9(venue, height=None):
    """Floor size and keystones from config/venue_<venue>.json (main canvas), centred on the
    origin like the study (x across, y up, z depth). Network block 'v9' may set height /
    density; defaults 2 m and the study's density."""
    v = json.load(open(os.path.join(ROOT, 'config', 'venue_%s.json' % venue)))
    c = next(s for s in v['surfaces'] if s['name'] == 'main_canvas')
    v9 = v.get('network', {}).get('v9', {})
    h = height or v9.get('height', 2.0)
    H = (c['w'] / 2, h / 2, c['h'] / 2)
    ks = [(k['x'] - c['x'] - c['w'] / 2, 0.0, k['y'] - c['y'] - c['h'] / 2) for k in v.get('keystones', [])]
    return H, ks, v9.get('density', DENSITY), v9.get('spread'), v9.get('ks_links', False)


def _seeds(txt):
    out = []
    for part in txt.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    return out


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--venue')
    ap.add_argument('--size', nargs=3, type=float, metavar=('W', 'D', 'HEIGHT'))
    ap.add_argument('--nodes', type=int)
    ap.add_argument('--density', type=float)
    ap.add_argument('--density-scale', type=float, default=1.0, help='x the density (render_v9 Density, 3 Dec)')
    ap.add_argument('--fill', type=float, help='nodes placed up to this share of the half size from the centre (render_v9 Fill, 3 Dec; omit = the study, .86 / .82)')
    ap.add_argument('--seed', type=int)
    ap.add_argument('--seeds', default='')
    ap.add_argument('--spread', type=float, help='strands as separate branches (1 = default spread; omit = study bundle)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'code', 'data', 'networks', 'v9'))
    a = ap.parse_args()
    seeds = _seeds(a.seeds) if a.seeds else [a.seed or 1201]
    if a.venue:
        H, ks, dens, spread, kl = venue_v9(a.venue, a.size[2] if a.size else None)
        sub, name = a.venue, '%s_seed%d.npz'
    else:
        W, Dp, Ht = a.size or (7, 7, 2)
        H, ks, dens, sub, spread, kl = (W / 2, Ht / 2, Dp / 2), None, DENSITY, '', None, False
        name = 'v9_%gx%g_seed%%d.npz' % (W, Dp)
        name = name.replace('%%', '%')
    dens = (a.density or dens) * a.density_scale
    spread = a.spread if a.spread is not None else spread
    for sd in seeds:
        t0 = time.time()
        net = build_v9(sd, H, nodes=a.nodes, keystones=ks, density=dens, spread=spread, ks_links=kl,
                       settings={'fill': a.fill} if a.fill else None)
        path = os.path.join(a.out, sub, (name % (a.venue, sd)) if a.venue else (name % sd))
        save_npz(net, path)
        print('%s  nodes %d  keystones %s  edges %d (keystone links %s)  segs %d  pts %d  %.1fs' % (
            os.path.relpath(path, ROOT), len(net['nodes']), net['keystones'], len(net['edges']), net['ks_links'],
            len(net['line_pos']) // 6, len(net['pt_pos']) // 3, time.time() - t0))
