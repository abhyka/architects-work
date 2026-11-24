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
  Matcher       keeps blob keys stable between frames: each blob takes the key of the
                nearest person from the last frame (within max_dist metres), else a new key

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


class Matcher:
    """Stable keys for blobs that have no identity of their own. A person who drops out
    for a moment (shadow, dark clothes) is remembered for `keep` seconds, so they come
    back with the same key instead of a new one."""

    def __init__(self):
        self.last = {}          # key -> (x, y, time last seen)
        self.n = 0

    def match(self, pts, max_dist, now, keep=0.5):
        """pts: list of (x, y) metres -> list of keys, same order."""
        self.last = {k: v for k, v in self.last.items() if now - v[2] <= keep}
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
            self.last[k] = (x, y, now)
        return keys
