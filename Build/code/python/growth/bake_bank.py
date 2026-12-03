"""bake_bank.py - pre-bake networks for a venue into .npz files (P2 of the port plan).

  python3 bake_bank.py --venue poc --seeds 1-20      # -> code/data/networks/poc/<seed>.npz

Every file is one network from network_gen.build_venue_net with the venue's container
(main canvas + "network" thickness), its keystones as fixed hubs and its "network"
settings. Deterministic: the same venue + seed always gives the same file, so the .npz
files are not committed (git-ignored); this script + the seed list rebuild them.

Coordinates stay in the GENERATOR frame (metres, container centred on the origin, x across
the canvas, y up = thickness, z = depth from the back wall). meta_canvas (x, y, w, h of the
main canvas in floor metres) converts: floor x = cx + w/2 + X, floor y = cy + h/2 + Z.

Arrays (all float32 unless noted; "(n, 4)" rows become RGBA texels in TouchDesigner):
  lines_a / lines_b (n, 4)   v2 line segments: start / end x, y, z, birth
  lines_c          (n, 4)    level (0 link .. 2.5 flower stem), seed, kind, anchor (int as float)
  dots_a           (m, 4)    flower dots + hub dots: x, y, z, birth
  dots_c           (m, 4)    size, seed, kind, 0
  pts              (N, 4)    skeleton points (v4): links first, then hyphae: x, y, z, birth
  info             (N, 4)    path start index, path length, weight (1 link, 0.55 hypha), G (= birth)
  hubs (H, 3), dR (H,), edges (E, 2) int32, edge_T (E,), edge_offset (E,) int32
  hy_anchor        (P, 2)    per hypha path: nearest link point index, birth at its start
  strand_a / strand_b (s, 4) strands as segments: x, y, z, sA (birth-units from A); the main
                             strand (level 0) is stored 3x per segment (offsets 0, +6, -6 mm)
  strand_c         (s, 4)    sB at start, sB at end, strand index, level (0 strand, 1 hypha)
  strand_pairs     (k, 2) str, strand_T (k,)
  keystones        (K, 3) generator positions; keystone_ids (K,) str
  ring_a / ring_b / ring_c   feet ring variants (local: person at 0, front = -z): x y z birth /
                             x y z birth / level seed kind variant; variant v at v * ring_block[0]
  ring_dots_a / _c           ring flower dots: x y z birth / size seed kind variant (block ring_block[1])
  field_a / field_b (nz, ny, nx, 4)  v4 attraction field (bakeField): vector to the nearest
                             skeleton point + its birth / flow direction + weight
  ring_meta        (n, 4)    per variant: birth at the front, radius, max birth, segments
  visitor_anchors  (V, 3)    visitor start points, a grid across the interaction zone (z > H.z);
                             their strands are strand_pairs ('V000', 'H<hub>') ... after the
                             keystone pairs
  meta_H (3,), meta_canvas (4,), meta_seed, meta_venue, meta_settings (json str), max_birth
"""

import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)

from network_gen import build_venue_net, feet_rings   # noqa: E402
from preview_net import venue_setup, venue_network  # noqa: E402


def pack(net, H, canvas, venue, seed, settings):
    f32 = np.float32
    L = np.asarray(net['L'], f32).reshape(-1, 2, 3)
    D = np.asarray(net['D'], f32).reshape(-1, 2, 4)
    AN = np.asarray(net['v2']['AN'], f32).reshape(-1, 2)
    n = len(L)
    out = {}
    out['lines_a'] = np.concatenate([L[:, 0], D[:, 0, :1]], axis=1)
    out['lines_b'] = np.concatenate([L[:, 1], D[:, 1, :1]], axis=1)
    out['lines_c'] = np.stack([D[:, 0, 1], D[:, 0, 2], D[:, 0, 3], AN[:, 0]], axis=1)
    PT = np.asarray(net['PT'], f32).reshape(-1, 3)
    PD = np.asarray(net['PD'], f32).reshape(-1, 4)
    out['dots_a'] = np.concatenate([PT, PD[:, :1]], axis=1)
    out['dots_c'] = np.stack([PD[:, 1], PD[:, 2], PD[:, 3], np.zeros(len(PD), f32)], axis=1)

    # skeleton for the particle renderer (as the prototype's bakeBound): links, then hyphae
    v = net['v2']
    pts, info, hy_anchor = [], [], []
    for pa in net['paths']:
        st = len(pts)
        for q, b in zip(pa['p'], pa['b']):
            pts.append((q[0], q[1], q[2], b))
            info.append((st, len(pa['p']), 1.0, b))
    n_edge = len(pts)
    edge_pts = np.asarray(pts, f32)[:, :3] if pts else np.zeros((0, 3), f32)
    for pa in v['hy']:
        if len(pa['p']) < 3:
            continue
        st = len(pts)
        q0 = np.asarray(pa['p'][0], f32)
        best = int(np.argmin(((edge_pts - q0) ** 2).sum(axis=1))) if n_edge else -1
        hy_anchor.append((best, pa['b'][0]))
        for q, b in zip(pa['p'], pa['b']):
            pts.append((q[0], q[1], q[2], b))
            info.append((st, len(pa['p']), 0.55, b))
    out['pts'] = np.asarray(pts, f32).reshape(-1, 4)
    out['info'] = np.asarray(info, f32).reshape(-1, 4)
    out['hy_anchor'] = np.asarray(hy_anchor, f32).reshape(-1, 2)
    out['hubs'] = np.asarray(v['hubs'], f32)
    out['dR'] = np.asarray(v['dR'], f32)
    out['edges'] = np.asarray([(e['a'], e['b']) for e in v['tr']], np.int32).reshape(-1, 2)
    out['edge_T'] = np.asarray([e['T'] for e in v['tr']], f32)
    offs, o = [], 0
    for pa in net['paths']:
        offs.append(o)
        o += len(pa['p'])
    out['edge_offset'] = np.asarray(offs, np.int32)


    # keystone pair strands as segments (main strand level 0, its hyphae level 1)
    sa, sb, sc, pairs, Ts = [], [], [], [], []
    for k, (key, s) in enumerate(sorted(net['strands'].items())):
        pairs.append(key)
        Ts.append(s['T'])
        for pi, path in enumerate([s['pts']] + s['hyphae']):
            for (p0, a0, b0, lv), (p1, a1, b1, _) in zip(path[:-1], path[1:]):
                # the main strand is drawn like the web's links (network_gen.push_edge): three
                # lines 6 mm apart, which reads as one thicker, brighter strand
                offs = (0.0, 0.006, -0.006) if pi == 0 else (0.0,)
                ax = _side(p0, p1) if pi == 0 else (0.0, 0.0, 0.0)
                for o in offs:
                    sa.append((p0[0] + ax[0] * o, p0[1] + ax[1] * o, p0[2] + ax[2] * o, a0))
                    sb.append((p1[0] + ax[0] * o, p1[1] + ax[1] * o, p1[2] + ax[2] * o, a1))
                    sc.append((b0, b1, k, lv))
    out['strand_a'] = np.asarray(sa, f32).reshape(-1, 4)
    out['strand_b'] = np.asarray(sb, f32).reshape(-1, 4)
    out['strand_c'] = np.asarray(sc, f32).reshape(-1, 4)
    out['strand_pairs'] = np.asarray(pairs, dtype='<U16').reshape(-1, 2)
    out['strand_T'] = np.asarray(Ts, f32)
    out['keystones'] = np.asarray([k[1] for k in net['keystones']], f32).reshape(-1, 3)
    out['keystone_ids'] = np.asarray([k[0] for k in net['keystones']], dtype='<U16')
    out['visitor_anchors'] = np.asarray(net.get('visitor_anchors', []), f32).reshape(-1, 3)

    # feet rings (network_gen.feet_ring): variants in local coordinates, each in a fixed block
    # of ring_block segments / ring_dot_block dots (padding birth 1e9), so the shader finds
    # variant v at v * block
    rings = net.get('rings', [])
    if rings:
        nseg = [len(r['L']) // 6 for r in rings]
        ndot = [len(r['PT']) // 3 for r in rings]
        rb = int(-(-max(nseg) // 256) * 256)
        db = int(-(-max(ndot) // 32) * 32)
        ra = np.zeros((len(rings) * rb, 4), f32); ra[:, 3] = 1e9
        rbb = ra.copy()
        rc = np.zeros((len(rings) * rb, 4), f32)
        da_ = np.zeros((len(rings) * db, 4), f32); da_[:, 3] = 1e9
        dc_ = np.zeros((len(rings) * db, 4), f32)
        meta = []
        for v, r in enumerate(rings):
            Lr = np.asarray(r['L'], f32).reshape(-1, 2, 3)
            Dr = np.asarray(r['D'], f32).reshape(-1, 2, 4)
            o = v * rb
            ra[o:o + len(Lr)] = np.concatenate([Lr[:, 0], Dr[:, 0, :1]], axis=1)
            rbb[o:o + len(Lr)] = np.concatenate([Lr[:, 1], Dr[:, 1, :1]], axis=1)
            rc[o:o + len(Lr)] = np.stack([Dr[:, 0, 1], Dr[:, 0, 2], Dr[:, 0, 3], np.full(len(Lr), v, f32)], axis=1)
            P = np.asarray(r['PT'], f32).reshape(-1, 3)
            Q = np.asarray(r['PD'], f32).reshape(-1, 4)
            o = v * db
            da_[o:o + len(P)] = np.concatenate([P, Q[:, :1]], axis=1)
            dc_[o:o + len(P)] = np.stack([Q[:, 1], Q[:, 2], Q[:, 3], np.full(len(P), v, f32)], axis=1)
            meta.append((r['T_front'], r['R'], float(Dr[:, :, 0].max()), len(Lr)))
        out['ring_a'], out['ring_b'], out['ring_c'] = ra, rbb, rc
        out['ring_dots_a'], out['ring_dots_c'] = da_, dc_
        out['ring_meta'] = np.asarray(meta, f32)          # T_front, R, max birth, segments
        out['ring_block'] = np.asarray((rb, db), np.int32)

    fa, fb = field(net, H, seed=seed)
    out['field_a'], out['field_b'] = fa, fb           # (nz, ny, nx, 4): v4 free particles

    out['meta_H'] = np.asarray(H, f32)
    out['meta_canvas'] = np.asarray(canvas, f32)
    out['meta_seed'] = np.int64(seed)
    out['meta_venue'] = np.asarray(venue)
    out['meta_settings'] = np.asarray(json.dumps(settings))
    out['max_birth'] = np.float32(net['maxBirth'])
    return out


def field(net, H, cs=0.065, seed=0):
    """The prototype's bakeField() for v4's free particles: a 3D grid over the container
    (cell cs m) where every cell holds the vector to the nearest skeleton point and that
    point's birth (field_a: dx dy dz birth) and the skeleton's flow direction + weight
    (field_b: tx ty tz w; links w 1, hyphae w 0.6, every 2nd hypha point). Returned as
    (nz, ny, nx, 4) float32 arrays.
    Flow direction (25 Nov, "currents"): the prototype points it along the growth, but a link
    grows from both ends, so two currents met head-on in its middle and particles piled up.
    Now every link flows one way along its whole length (a random direction per link,
    seeded), hyphae flow outward from their base."""
    pts, tan, bir = [], [], []
    rng = np.random.default_rng(int(seed) * 31 + 7)

    def add(pa, w, step, sign):
        p, b = pa['p'], pa['b']
        for i in range(0, len(p), step):
            i0, i1 = max(0, i - 1), min(len(p) - 1, i + 1)
            t = np.subtract(p[i1], p[i0])
            t = sign * t / (np.linalg.norm(t) or 1.0)
            pts.append(p[i]); tan.append((t[0], t[1], t[2], w)); bir.append(b[i])
    for pa in net['paths']:
        add(pa, 1.0, 1, 1.0 if rng.random() < 0.5 else -1.0)
    for pa in net['v2'].get('hy', []):
        add(pa, 0.6, 2, 1.0)
    P = np.asarray(pts, np.float32)
    nx = int(np.ceil(2 * H[0] / cs)); ny = max(4, int(np.ceil(2 * H[1] / cs))); nz = int(np.ceil(2 * H[2] / cs))
    gx = -H[0] + (np.arange(nx) + .5) * 2 * H[0] / nx
    gy = -H[1] + (np.arange(ny) + .5) * 2 * H[1] / ny
    gz = -H[2] + (np.arange(nz) + .5) * 2 * H[2] / nz
    C = np.stack(np.meshgrid(gz, gy, gx, indexing='ij'), -1)[..., ::-1].reshape(-1, 3).astype(np.float32)
    best = np.empty(len(C), np.int64)
    pp = (P ** 2).sum(1)
    for s in range(0, len(C), 4096):
        c = C[s:s + 4096]
        d = pp[None, :] - 2 * c @ P.T
        best[s:s + 4096] = d.argmin(1)
    A = np.concatenate([P[best] - C, np.asarray(bir, np.float32)[best, None]], 1)
    B = np.asarray(tan, np.float32)[best]
    return A.reshape(nz, ny, nx, 4).astype(np.float32), B.reshape(nz, ny, nx, 4).astype(np.float32)


def _side(p0, p1):
    """Unit vector across a segment (as network_gen.push_edge: cross with up, or x when the
    segment is near vertical)."""
    d = np.subtract(p1, p0)
    d = d / (np.linalg.norm(d) or 1.0)
    up = (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)
    ax = np.cross(d, up)
    return tuple(ax / (np.linalg.norm(ax) or 1.0))


def bake(venue, seed):
    H, ks = venue_setup(venue)
    settings = {k: v for k, v in venue_network(venue).items() if k not in ('thickness', 'visitor_spacing', 'visitor_reach', 'feet_rings', 'feet_ring_scale')}
    v = json.load(open(os.path.join(ROOT, 'config', 'venue_%s.json' % venue)))
    c = next(s for s in v['surfaces'] if s['name'] == 'main_canvas')
    nw = v.get('network', {})
    t = v.get('tracked_area') or next(x for x in v['surfaces'] if x['name'] == 'tracked_area')
    net = build_venue_net(seed, H, [(k[0], k[1]) for k in ks], settings, zone=(t['w'], t['h']),
                          visitor_spacing=float(nw.get('visitor_spacing', 0.33)),
                          visitor_reach=float(nw.get('visitor_reach', 1.2)))
    net['rings'] = feet_rings(seed, settings, n=int(nw.get('feet_rings', 6)),
                              scale=float(nw.get('feet_ring_scale', 1.0)))
    return pack(net, H, (c['x'], c['y'], c['w'], c['h']), venue, seed, settings)


def parse_seeds(text):
    out = []
    for part in text.split(','):
        if '-' in part:
            a, b = part.split('-')
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--venue', default='poc')
    ap.add_argument('--seeds', default='1-20')
    a = ap.parse_args()
    folder = os.path.join(ROOT, 'code', 'data', 'networks', a.venue)
    os.makedirs(folder, exist_ok=True)
    t0 = time.perf_counter()
    for seed in parse_seeds(a.seeds):
        t1 = time.perf_counter()
        arrs = bake(a.venue, seed)
        path = os.path.join(folder, '%d.npz' % seed)
        np.savez_compressed(path, **arrs)
        print('%s  segs %d  dots %d  pts %d  strands %d (%d segs)  max_birth %.2f  %.1fs  %d KB' % (
            os.path.relpath(path, ROOT), len(arrs['lines_a']), len(arrs['dots_a']), len(arrs['pts']),
            len(arrs['strand_T']), len(arrs['strand_a']), float(arrs['max_birth']),
            time.perf_counter() - t1, os.path.getsize(path) // 1024))
    print('done in %.1fs' % (time.perf_counter() - t0))
