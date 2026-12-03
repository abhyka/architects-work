"""GrowthExt.py - /growth/GrowthExt (extension on the growth COMP, op.Growth)

The NEW growth core (docs/td-port-plan-v2-v4.md, P2): loads one pre-baked network
(code/data/networks/<venue>/<seed>.npz, written by bake_bank.py) and hands it to the GPU as
float textures for render_feet (the feet projection) (3 Dec: the v2 main-canvas renderer and v4 were
removed, so only the strand / ring textures are made; every array stays in the .npz).

Every array of (n, 4) rows becomes a texture 1024 texels wide, one row per 1024 items, item
i at texel (i % 1024, i // 1024) - in GLSL: texelFetch(tex, ivec2(i % 1024, i / 1024), 0).
Padding after the last item: birth / sA = 1e9, so it never becomes visible.

  null_out_strand_a / _b / _c   keystone pair strands (x y z sA; x y z sA; sB0 sB1 index level)
  null_out_ring_a / _b / _c     feet ring variants (local; x y z birth; level seed kind variant)
  null_out_ring_dots_a / _c     feet ring flower dots
  null_out_net (table)          key, value: file, seed, counts, max_birth, H, canvas, strand pairs

Coordinates: generator frame (container centred on the origin, x across, y up, z = depth
from the back wall); meta canvas converts to floor metres.

Custom pars (Growth page): Venue (follows op.Config), Seed, Load, Next (the next file in
the bank), Bake (bakes the bank for this venue with bake_bank.py).
Promoted: Load(seed=None), Next(), Arrays, Info, Counts.
"""

import os

import numpy as np

TEX = ('strand_a', 'strand_b', 'strand_c', 'ring_a', 'ring_b', 'ring_c', 'ring_dots_a', 'ring_dots_c')
PAD_BIRTH = {'strand_a': 3, 'strand_b': 3,
             'ring_a': 3, 'ring_b': 3, 'ring_dots_a': 3}
WIDTH = 1024


class GrowthExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.arrays = {}
        self.info = {}
        self.images = {}

    def onInitTD(self):
        if not self.Bank():                        # a fresh checkout (another Mac): the .npz bank
            self.BakeBank()                        # is git-ignored, so bake it here first
        self.Load()

    # ------------------------------------------------------------ promoted

    @property
    def Arrays(self):
        return self.arrays

    @property
    def Info(self):
        return dict(self.info)

    @property
    def Counts(self):
        return {k: len(self.arrays.get(k, ())) for k in TEX}

    def Folder(self):
        return os.path.join(project.folder, 'code', 'data', 'networks', self.ownerComp.par.Venue.eval())

    def Bank(self):
        f = self.Folder()
        if not os.path.isdir(f):
            return []
        return sorted(int(n[:-4]) for n in os.listdir(f) if n.endswith('.npz') and n[:-4].isdigit())

    def Load(self, seed=None):
        p = self.ownerComp.par
        seed = int(p.Seed.eval()) if seed is None else int(seed)
        path = os.path.join(self.Folder(), '%d.npz' % seed)
        if not os.path.exists(path):
            self.arrays, self.images = {}, {}
            self.info = {'file': 'missing: ' + os.path.relpath(path, project.folder) + ' (press Bake)'}
            self._writeInfo()
            self._cookTextures()
            return False
        z = np.load(path)
        self.arrays = {k: z[k] for k in z.files}
        self.images = {k: self._image(k, self.arrays.get(k)) for k in TEX}
        a = self.arrays
        self.info = {
            'file': os.path.relpath(path, project.folder),
            'seed': int(a['meta_seed']),
            'venue': str(a['meta_venue']),
            'max_birth': round(float(a['max_birth']), 3),
            'hubs': len(a['hubs']), 'links': len(a['edges']),
            'line_segments': len(a['lines_a']), 'dots': len(a['dots_a']), 'skeleton_points': len(a['pts']),
            'strands': len(a['strand_T']), 'strand_segments': len(a['strand_a']),
            'ring_variants': len(a.get('ring_meta', ())),
            'ring_block_seg': int(a['ring_block'][0]) if 'ring_block' in a else 0,
            'ring_block_dot': int(a['ring_block'][1]) if 'ring_block' in a else 0,
            'strand_pairs': ' '.join('%s-%s' % tuple(x) for x in a['strand_pairs']),
            'strand_T': ' '.join('%.2f' % t for t in a['strand_T']),
            'H': ' '.join('%.3f' % v for v in a['meta_H']),
            'canvas': ' '.join('%.3f' % v for v in a['meta_canvas']),
        }
        if int(p.Seed.eval()) != seed:
            p.Seed = seed
        self._writeInfo()
        self._cookTextures()
        ce = getattr(self.ownerComp.ext, 'ClockExt', None)
        if ce is not None:
            ce.OnLoad()               # restart the clock on the new network
        return True

    def Next(self):
        bank = self.Bank()
        if not bank:
            return self.Load()
        cur = int(self.ownerComp.par.Seed.eval())
        later = [s for s in bank if s > cur]
        return self.Load(later[0] if later else bank[0])

    def BakeBank(self, seeds='1-20'):
        """Runs bake_bank.py with TouchDesigner's own Python (a few seconds for 20 networks)."""
        import subprocess
        import sys
        script = os.path.join(project.folder, 'code', 'python', 'growth', 'bake_bank.py')
        r = subprocess.run([sys.executable, script, '--venue', self.ownerComp.par.Venue.eval(), '--seeds', seeds],
                           capture_output=True, text=True, timeout=600)
        print(r.stdout[-2000:], r.stderr[-2000:])
        return r.returncode == 0

    def OnCookTex(self, scriptOp):
        name = scriptOp.name[len('script_'):]
        img = self.images.get(name)
        if img is None:
            img = np.zeros((1, WIDTH, 4), np.float32)
            if name in PAD_BIRTH:
                img[..., PAD_BIRTH[name]] = 1e9
        scriptOp.copyNumpyArray(img)

    # ------------------------------------------------------------ helpers

    @staticmethod
    def _image(name, arr):
        if arr is None:
            arr = np.zeros((0, 4), np.float32)
        n = len(arr)
        rows = max(1, -(-n // WIDTH))
        img = np.zeros((rows * WIDTH, 4), np.float32)
        if name in PAD_BIRTH:
            img[:, PAD_BIRTH[name]] = 1e9
        img[:n] = arr
        return np.ascontiguousarray(img.reshape(rows, WIDTH, 4), dtype=np.float32)

    def _cookTextures(self):
        for k in TEX:
            t = self.ownerComp.op('script_' + k)
            if t is not None:
                t.cook(force=True)

    def _writeInfo(self):
        t = self.ownerComp.op('table_net')
        if t is None:
            return
        t.clear()
        t.appendRow(['key', 'value'])
        for k, v in self.info.items():
            t.appendRow([k, v])
