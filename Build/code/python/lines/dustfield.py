"""dustfield.py - /lines/dustfield

DUST look (lines Style = Dust): turns a growth skeleton (GrowthExt segs / LayerSegs) into a
small FLOW FIELD texture for the particle simulation (glsl_dust_sim). Plain numpy.

Every branch segment is sampled about every 0.7 cells; each sample adds to its grid cell:
  r, g = branch direction (root -> tip) x weight     (summed; the shader normalises)
  b    = weight (how much branch is in this cell: 0.4 for fine hairs .. 1.0 for trunks)
  a    = 1 (unused)
Seed-head stems (kind 2) count as branches, so dust also runs out along them; seed dots
(kind 1) are skipped. Image rows are bottom-up like every TD image (row 0 = growth y0).
"""

import numpy as np


def build(segs, w_m, h_m, y0_m, res_w, res_h):
    out = np.zeros((res_h, res_w, 4), np.float32)
    out[..., 3] = 1.0
    if segs is None:
        return out
    n = int((segs[1, :, 0] >= 0).sum())
    if n == 0:
        return out
    S = segs[0, :n]
    kind = segs[1, :n, 2]
    keep = (kind < 0.5) | (kind > 1.5)
    S = S[keep]
    s = 0.5 * (segs[1, :n, 0] + segs[1, :n, 1])[keep]
    dx, dy = S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]
    L = np.hypot(dx, dy)
    ok = L > 1e-6
    S, s, dx, dy, L = S[ok], s[ok], dx[ok], dy[ok], L[ok]
    if len(L) == 0:
        return out
    cell = w_m / float(res_w)
    ns = np.maximum(1, np.ceil(L / (cell * 0.7))).astype(np.int64)
    idx = np.repeat(np.arange(len(L)), ns)
    start = np.repeat(np.cumsum(ns) - ns, ns)
    t = (np.arange(len(idx)) - start + 0.5) / np.repeat(ns, ns)
    px = S[idx, 0] + dx[idx] * t
    py = S[idx, 1] + dy[idx] * t
    col = np.floor(px / cell).astype(np.int64)
    row = np.floor((py - y0_m) / (h_m / float(res_h))).astype(np.int64)
    inb = (col >= 0) & (col < res_w) & (row >= 0) & (row < res_h)
    col, row, idx = col[inb], row[inb], idx[inb]
    wt = (0.4 + 0.6 * np.clip(s[idx], 0.0, 1.0)).astype(np.float32)
    ux, uy = (dx / L)[idx], (dy / L)[idx]
    np.add.at(out[..., 0], (row, col), ux * wt)
    np.add.at(out[..., 1], (row, col), uy * wt)
    np.add.at(out[..., 2], (row, col), wt)
    return out
