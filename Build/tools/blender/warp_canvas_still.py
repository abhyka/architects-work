"""Warp a top-down canvas frame from a TD recording onto the venue's keystone layout (15 Dec 2026).

The recording's four stone hubs (found as the brightest spot near GUESS) are mapped onto the
venue_poc.json keystones, so the lit stones in the frame sit under the Blender stones.
  Blender --background --factory-startup --python warp_canvas_still.py -- <frame.png> <out.png>
Used for media/stills/v10/blender_states/canvas_two_stones_held.jpg (frame 18 s of
media/renders/v10_clear_connections/clear_connections_now_24s.mp4).
"""
import bpy, numpy as np, sys
argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
DST = [(0.87/4, 0.62/2.5), (2.4/4, 0.69/2.5), (1.34/4, 1.85/2.5), (3.12/4, 1.8/2.5)]   # venue_poc K1..K4 (= Blender stones)
GUESS = [(0.15, 0.14), (0.80, 0.22), (0.24, 0.78), (0.80, 0.80)]                      # K1..K4 in the old recording
img = bpy.data.images.load(SRC); W, H = img.size
a = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]                 # rows top-down
lum = a[..., :3].mean(-1)
# box blur (r=12) via integral image, then the brightest point near each guess = the stone's hub
r = 12; ii = np.pad(lum, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
def box(y0, y1, x0, x1): return ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]
ys, xs = np.mgrid[r:H - r - 1, r:W - r - 1]
bl = np.zeros_like(lum); bl[r:H - r - 1, r:W - r - 1] = box(ys - r, ys + r + 1, xs - r, xs + r + 1)
SRCP = []
for gx, gy in GUESS:
    cx, cy, R = int(gx * W), int(gy * H), int(0.08 * W)
    win = bl[max(cy - R, 0):cy + R, max(cx - R, 0):cx + R]
    y, x = np.unravel_index(win.argmax(), win.shape)
    SRCP.append(((x + max(cx - R, 0)) / W, (y + max(cy - R, 0)) / H))
print('WARP src stones', [tuple(round(v, 3) for v in p) for p in SRCP])
def homog(P, Q):                       # H maps P -> Q
    A, b = [], []
    for (x, y), (u, v) in zip(P, Q):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.array(A), np.array(b)); return np.append(h, 1).reshape(3, 3)
Hm = homog(DST, SRCP)                  # output (= Blender layout) -> source
OW, OH = 2240, 1280                    # 7 : 4, like the Blender canvas plane
oy, ox = np.mgrid[0:OH, 0:OW]
pts = np.stack([(ox + .5) / OW, (oy + .5) / OH, np.ones_like(ox, dtype=float)], -1) @ Hm.T
sx = np.clip(pts[..., 0] / pts[..., 2] * W - .5, 0, W - 1.001); sy = np.clip(pts[..., 1] / pts[..., 2] * H - .5, 0, H - 1.001)
x0, y0 = sx.astype(int), sy.astype(int); fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
out = (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
# outside the source frame: black
inside = (pts[..., 0] / pts[..., 2] >= 0) & (pts[..., 0] / pts[..., 2] <= 1) & (pts[..., 1] / pts[..., 2] >= 0) & (pts[..., 1] / pts[..., 2] <= 1)
out[~inside] = (0, 0, 0, 1)
# feather the source frame's border so it doesn't show as a hard edge on the floor
nu, nv = pts[..., 0] / pts[..., 2], pts[..., 1] / pts[..., 2]
f = np.clip(np.minimum.reduce([nu, 1 - nu, nv, 1 - nv]) / 0.08, 0, 1)
f = (f * f * (3 - 2 * f))[..., None]
out[..., :3] *= f
o = bpy.data.images.new('warped', OW, OH); o.pixels[:] = out[::-1].ravel()
o.filepath_raw = OUT; o.file_format = 'PNG'; o.save()
print('WARP saved', OUT, OW, OH)
