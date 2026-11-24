"""depthblobs.py - /tracking/depthblobs

People from a DEPTH image (Kinect), as plain numpy (no TD calls, testable on its own).
TrackingExt._depth() uses it for Source = Kinect (depth).

  foreground()  which pixels are a person: valid depth inside [dmin, dmax] AND at least
                `thresh` metres NEARER than the empty-room background (no background yet:
                everything valid in the band counts)
  pool()        shrink the mask k x k (a cell is on when enough of its pixels are), so a
                few noisy pixels don't make blobs and the grouping stays cheap
  find()        group touching cells into blobs; every blob big enough gives its centre
                (u, v: 0..1 across / down the image, top-left origin), its median depth z
                (metres) and its size
  merge()       blobs closer than a distance on the floor are ONE person (a body split in
                two by a depth dropout, an arm reaching out); size-weighted centre
  Matcher       keeps blob keys stable between frames: each blob takes the key of the
                nearest person from the last frame (within max_dist metres), else a new key;
                remembers when each key was first seen, so a blob only becomes a person once
                it has lasted `confirm` seconds (flicker never does)

Depth images arrive as metres, 0 = no reading (too close / too far / shadow).
"""

from collections import deque

import numpy as np


def foreground(d, bg, dmin, dmax, thresh):
    valid = (d > dmin) & (d < dmax)
    if bg is None or bg.shape != d.shape:
        return valid
    # where the background had no reading, anything valid now counts as foreground
    nearer = np.where(bg > 0, (bg - d) > thresh, True)
    return valid & nearer


def pool(mask, k=2, need=2):
    H, W = mask.shape
    H2, W2 = H // k, W // k
    m = mask[:H2 * k, :W2 * k].reshape(H2, k, W2, k).sum(axis=(1, 3))
    return m >= need


def find(d, bg, dmin, dmax, thresh, min_frac, k=2):
    """Blobs as dicts u, v, z, size (size = share of the image)."""
    fg = foreground(d, bg, dmin, dmax, thresh)
    cells = pool(fg, k)
    H, W = cells.shape
    seen = np.zeros_like(cells)
    min_cells = max(1, int(round(min_frac * H * W)))
    out = []
    for r0, c0 in zip(*np.nonzero(cells)):
        if seen[r0, c0]:
            continue
        q = deque([(r0, c0)])
        seen[r0, c0] = True
        rs, cs = [], []
        while q:
            r, c = q.popleft()
            rs.append(r)
            cs.append(c)
            for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if 0 <= rr < H and 0 <= cc < W and cells[rr, cc] and not seen[rr, cc]:
                    seen[rr, cc] = True
                    q.append((rr, cc))
        if len(rs) < min_cells:
            continue
        rs, cs = np.array(rs), np.array(cs)
        # depth of the blob: median of its foreground pixels in full resolution
        sub = d[rs.min() * k:(rs.max() + 1) * k, cs.min() * k:(cs.max() + 1) * k]
        fsub = fg[rs.min() * k:(rs.max() + 1) * k, cs.min() * k:(cs.max() + 1) * k]
        z = float(np.median(sub[fsub])) if fsub.any() else 0.0
        out.append({'u': float((cs.mean() + 0.5) / W), 'v': float((rs.mean() + 0.5) / H), 'z': z,
                    'size': len(rs) / float(H * W)})
    return out, fg, cells


def merge(items, dist):
    """items: list of dicts with x, y (floor metres) and size. Greedy: the biggest blob
    absorbs every blob within `dist` of it. Returns merged dicts (x, y, size, z, u, v)."""
    left = sorted(items, key=lambda b: -b['size'])
    out = []
    while left:
        a = left.pop(0)
        group = [a] + [b for b in left if np.hypot(b['x'] - a['x'], b['y'] - a['y']) <= dist]
        left = [b for b in left if b not in group]
        w = np.array([b['size'] for b in group], np.float64)
        w = w / w.sum()
        m = dict(a)
        for k in ('x', 'y', 'u', 'v', 'z'):
            m[k] = float(sum(wi * b[k] for wi, b in zip(w, group)))
        m['size'] = float(sum(b['size'] for b in group))
        m['parts'] = len(group)
        out.append(m)
    return out


class Matcher:
    """Stable keys for blobs that have no identity of their own. A person who drops out
    for a moment (shadow, dark clothes) is remembered for `keep` seconds, so they come
    back with the same key instead of a new one."""

    def __init__(self):
        self.last = {}          # key -> (x, y, time last seen)
        self.first = {}         # key -> start of its current unbroken run of frames
        self.ok = set()         # keys that are confirmed people (stay so while the key lives)
        self.n = 0

    def match(self, pts, max_dist, now, keep=0.5):
        """pts: list of (x, y) metres -> list of keys, same order."""
        self.last = {k: v for k, v in self.last.items() if now - v[2] <= keep}
        self.first = {k: t for k, t in self.first.items() if k in self.last}
        self.ok &= set(self.last)
        keys = [None] * len(pts)
        pairs = sorted(((float(np.hypot(x - lx, y - ly)), i, k)
                        for i, (x, y) in enumerate(pts) for k, (lx, ly, _) in self.last.items()),
                       key=lambda t: t[0])
        used = set()
        for dist, i, k in pairs:                      # greedy: closest pairs first
            if dist > max_dist:
                break
            if keys[i] is None and k not in used:
                keys[i] = k
                used.add(k)
        for i in range(len(pts)):
            if keys[i] is None:
                self.n += 1
                keys[i] = 'd%d' % self.n
        for k, (x, y) in zip(keys, pts):
            prev = self.last.get(k)
            # not confirmed yet and it had a gap: its run starts again (flicker never adds up)
            if k not in self.ok and (prev is None or now - prev[2] > self.GAP):
                self.first[k] = now
            self.last[k] = (x, y, now)
        return keys

    GAP = 0.1               # seconds without a blob that break an unconfirmed run

    def confirmed(self, key, now, confirm):
        """True once the key has been seen without a break for `confirm` seconds; then it
        stays a person while it lives (a short dropout doesn't demote it)."""
        if key in self.ok:
            return True
        if now - self.first.get(key, now) >= confirm:
            self.ok.add(key)
            return True
        return False
