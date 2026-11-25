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
  root, v_edge, v_s, v_an, an_e, an_s, an_b, an_h   signal distances (signal_g.py)
  strand_a / strand_b (s, 4) keystone pair strands as segments: x, y, z, sA (birth-units from A)
  strand_c         (s, 4)    sB at start, sB at end, strand index, level (0 strand, 1 hypha)
  strand_pairs     (k, 2) str, strand_T (k,)
  keystones        (K, 3) generator positions; keystone_ids (K,) str
  beat_a / beat_b  (b, 4)    beat sprout segments: start / end x, y, z, birth (from its point)
  beat_c           (b, 4)    level, seed, kind, sprout index
  beat_dots_a / _c (d, 4)    beat sprout dots: x, y, z, birth / size, seed, kind, sprout index
  beat_pt          (B, 4)    per sprout: point x, y, z, max birth
  beat_conn        (B, 6)    per sprout: up to 3 (hub, T) it reaches (hub -1 = none)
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

from network_gen import build_venue_net          # noqa: E402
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

    # signal distances (signal_g.py, the prototype's computeG): per vertex, how to find G
    out['root'] = np.int64(v['root'])
    out['v_edge'] = np.asarray(v['VE'], np.int32)          # link vertices (first nE): link index
    out['v_s'] = np.asarray(v['VS'], f32)                  # ... and arc length along it
    out['v_an'] = np.asarray(net['v2']['AN'], np.int32)     # every vertex: anchor index or -1
    A = v['A']
    out['an_e'] = np.asarray(A['E'], np.int32)              # anchor: link (-1 = hub anchor)
    out['an_s'] = np.asarray(A['S'], f32)                   # ... arc length on that link
    out['an_b'] = np.asarray(A['B'], f32)                   # ... birth at the anchor
    out['an_h'] = np.asarray(A['H'], np.int32)              # ... hub index (-1 = link anchor)

    # keystone pair strands as segments (main strand level 0, its hyphae level 1)
    sa, sb, sc, pairs, Ts = [], [], [], [], []
    for k, (key, s) in enumerate(sorted(net['strands'].items())):
        pairs.append(key)
        Ts.append(s['T'])
        for path in [s['pts']] + s['hyphae']:
            for (p0, a0, b0, lv), (p1, a1, b1, _) in zip(path[:-1], path[1:]):
                sa.append((p0[0], p0[1], p0[2], a0))
                sb.append((p1[0], p1[1], p1[2], a1))
                sc.append((b0, b1, k, lv))
    out['strand_a'] = np.asarray(sa, f32).reshape(-1, 4)
    out['strand_b'] = np.asarray(sb, f32).reshape(-1, 4)
    out['strand_c'] = np.asarray(sc, f32).reshape(-1, 4)
    out['strand_pairs'] = np.asarray(pairs, dtype='<U16').reshape(-1, 2)
    out['strand_T'] = np.asarray(Ts, f32)
    out['keystones'] = np.asarray([k[1] for k in net['keystones']], f32).reshape(-1, 3)
    out['keystone_ids'] = np.asarray([k[0] for k in net['keystones']], dtype='<U16')

    # beat sprouts (network_gen.beat_sprout): one new start per music beat, as segments + dots
    ba, bb, bc, da, dc, bpt, bconn = [], [], [], [], [], [], []
    for k, b in enumerate(net.get('beats', [])):
        Lb = np.asarray(b['L'], f32).reshape(-1, 2, 3)
        Db = np.asarray(b['D'], f32).reshape(-1, 2, 4)
        ba.append(np.concatenate([Lb[:, 0], Db[:, 0, :1]], axis=1))
        bb.append(np.concatenate([Lb[:, 1], Db[:, 1, :1]], axis=1))
        bc.append(np.stack([Db[:, 0, 1], Db[:, 0, 2], Db[:, 0, 3], np.full(len(Db), k, f32)], axis=1))
        P = np.asarray(b['PT'], f32).reshape(-1, 3)
        Q = np.asarray(b['PD'], f32).reshape(-1, 4)
        da.append(np.concatenate([P, Q[:, :1]], axis=1))
        dc.append(np.stack([Q[:, 1], Q[:, 2], Q[:, 3], np.full(len(Q), k, f32)], axis=1))
        bpt.append((*b['pt'], b['maxBirth']))
        c = (list(b['conn']) + [(-1, 0.0)] * 3)[:3]
        bconn.append([x for h, T in c for x in (h, T)])
    cat = lambda xs: np.concatenate(xs).astype(f32) if xs else np.zeros((0, 4), f32)
    out['beat_a'], out['beat_b'], out['beat_c'] = cat(ba), cat(bb), cat(bc)
    out['beat_dots_a'], out['beat_dots_c'] = cat(da), cat(dc)
    out['beat_pt'] = np.asarray(bpt, f32).reshape(-1, 4)
    out['beat_conn'] = np.asarray(bconn, f32).reshape(-1, 6)

    out['meta_H'] = np.asarray(H, f32)
    out['meta_canvas'] = np.asarray(canvas, f32)
    out['meta_seed'] = np.int64(seed)
    out['meta_venue'] = np.asarray(venue)
    out['meta_settings'] = np.asarray(json.dumps(settings))
    out['max_birth'] = np.float32(net['maxBirth'])
    return out


def bake(venue, seed):
    H, ks = venue_setup(venue)
    settings = {k: v for k, v in venue_network(venue).items() if k != 'thickness'}
    v = json.load(open(os.path.join(ROOT, 'config', 'venue_%s.json' % venue)))
    c = next(s for s in v['surfaces'] if s['name'] == 'main_canvas')
    net = build_venue_net(seed, H, [(k[0], k[1]) for k in ks], settings)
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
