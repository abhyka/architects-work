"""preview_net.py - top-view PNG previews of a baked network (no TouchDesigner needed).

  python3 preview_net.py --venue poc --seed 123 --out net.png
  python3 preview_net.py --venue poc --sheet "nodes=18|nodes=26|nodes=40" --out sheet.png

Uses network_gen.build_venue_net with the venue's main canvas as the container, its
keystones as fixed hubs and its "network" settings (venue JSON) as the defaults; --set /
--sheet override them. Idle web white (trunks brighter than hyphae / twigs, flowers as
dots), keystone pair strands in the accent blue, keystones as circles of their size.
Plain numpy + zlib (writes PNG itself), so it runs with TouchDesigner's Python too.
"""

import argparse
import json
import os
import struct
import zlib

import numpy as np

from network_gen import build_venue_net

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
ACCENT = np.array((0.31, 0.55, 1.0), np.float32)


def venue_network(venue):
    """The venue's generator settings ("network" in its JSON), without the note / thickness."""
    v = json.load(open(os.path.join(ROOT, 'config', 'venue_%s.json' % venue)))
    n = dict(v.get('network', {}))
    n.pop('note', None)
    return n


def venue_setup(venue, thickness=None):
    v = json.load(open(os.path.join(ROOT, 'config', 'venue_%s.json' % venue)))
    c = next(s for s in v['surfaces'] if s['name'] == 'main_canvas')
    if thickness is None:
        thickness = v.get('network', {}).get('thickness', 1.2)
    H = (c['w'] / 2, thickness / 2, c['h'] / 2)
    ks = [(k['id'], (k['x'] - c['x'] - c['w'] / 2, 0.0, k['y'] - c['y'] - c['h'] / 2), k.get('size', 0.25))
          for k in v.get('keystones', [])]
    return H, ks


def render(net, H, ks, W=600, strands=True):
    """Top view (x across, z down the image = depth from the back wall)."""
    sx = W / (2 * H[0])
    Hh = int(round(2 * H[2] * sx))
    img = np.zeros((Hh, W, 3), np.float32)

    def to_px(x, z):
        return ((np.asarray(x) + H[0]) * sx, (np.asarray(z) + H[2]) * sx)

    def segs(a, b, col, w):
        """a, b: (n, 2) x/z; splats every segment as dots ~0.5 px apart."""
        a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
        ln = np.hypot(*(b - a).T) * sx
        k = np.maximum(2, np.ceil(ln * 2)).astype(int)
        idx = np.repeat(np.arange(len(a)), k)
        t = (np.arange(len(idx)) - np.repeat(np.cumsum(k) - k, k)) / np.repeat(k - 1, k)
        p = a[idx] + (b[idx] - a[idx]) * t[:, None]
        x, y = to_px(p[:, 0], p[:, 1])
        x, y = x.astype(int), y.astype(int)
        m = (x >= 0) & (x < W) & (y >= 0) & (y < Hh)
        ww = np.asarray(w, np.float32)
        ww = ww[idx][m] if ww.ndim else np.full(m.sum(), float(ww), np.float32)
        np.add.at(img, (y[m], x[m]), ww[:, None] * col[None, :] * (sx / 150.0))

    L = np.asarray(net['L'], np.float32).reshape(-1, 2, 3)
    D = np.asarray(net['D'], np.float32).reshape(-1, 2, 4)
    lv = D[:, 0, 1]
    w = np.where(lv < 0.5, 0.33, np.where(lv < 1.5, 0.22, np.where(lv < 2.2, 0.14, np.where(lv < 2.7, 0.2, 0.1))))
    segs(L[:, 0][:, [0, 2]], L[:, 1][:, [0, 2]], np.ones(3, np.float32), w)
    PT = np.asarray(net['PT'], np.float32).reshape(-1, 3)
    x, y = to_px(PT[:, 0], PT[:, 2])
    x, y = x.astype(int), y.astype(int)
    m = (x >= 0) & (x < W) & (y >= 0) & (y < Hh)
    np.add.at(img, (y[m], x[m]), np.full((m.sum(), 3), 0.9, np.float32))
    if strands:
        for s in net.get('strands', {}).values():
            P = np.array([q[0] for q in s['pts']], np.float32)
            segs(P[:-1][:, [0, 2]], P[1:][:, [0, 2]], ACCENT, 1.4)
            if s['hyphae']:                    # flat list of points (several paths): dots
                Q = np.array([q[0] for q in s['hyphae']], np.float32)
                x, y = to_px(Q[:, 0], Q[:, 2])
                x, y = x.astype(int), y.astype(int)
                m = (x >= 0) & (x < W) & (y >= 0) & (y < Hh)
                np.add.at(img, (y[m], x[m]), np.tile(ACCENT * 0.6, (m.sum(), 1)))
    th = np.linspace(0, 2 * np.pi, 240)
    for _kid, p, r in ks:
        x, y = to_px(p[0] + r * np.cos(th), p[2] + r * np.sin(th))
        img[np.clip(y.astype(int), 0, Hh - 1), np.clip(x.astype(int), 0, W - 1)] = 0.8
    return 1.0 - np.exp(-img * 1.6)


def write_png(path, rgb):
    a = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    h, w = a.shape[:2]
    raw = b''.join(b'\x00' + a[i].tobytes() for i in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def parse(spec):
    out = {}
    for part in filter(None, spec.split(',')):
        k, v = part.split('=')
        out[k.strip()] = float(v) if '.' in v else int(v)
    return out


def sheet(venue, seed, specs, W=420, cols=3, thickness=None):
    H, ks = venue_setup(venue, thickness)
    k3 = [(k[0], k[1]) for k in ks]
    base = {k: v for k, v in venue_network(venue).items() if k != 'thickness'}
    tiles = []
    for spec in specs:
        net = build_venue_net(seed, H, k3, dict(base, **parse(spec)))
        tiles.append(render(net, H, ks, W))
    th, tw = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    gap = 8
    out = np.full((rows * (th + gap) + gap, cols * (tw + gap) + gap, 3), 0.12, np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        out[gap + r * (th + gap):gap + r * (th + gap) + th, gap + c * (tw + gap):gap + c * (tw + gap) + tw] = t
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--venue', default='poc')
    ap.add_argument('--seed', type=int, default=123)
    ap.add_argument('--set', default='', help='e.g. "nodes=24,conn=0.25"')
    ap.add_argument('--sheet', default='', help='variants separated by |')
    ap.add_argument('--cols', type=int, default=3)
    ap.add_argument('--out', default='net.png')
    a = ap.parse_args()
    if a.sheet:
        write_png(a.out, sheet(a.venue, a.seed, a.sheet.split('|'), cols=a.cols))
    else:
        H, ks = venue_setup(a.venue)
        base = {k: v for k, v in venue_network(a.venue).items() if k != 'thickness'}
        net = build_venue_net(a.seed, H, [(k[0], k[1]) for k in ks], dict(base, **parse(a.set)))
        write_png(a.out, render(net, H, ks))
    print(a.out)
