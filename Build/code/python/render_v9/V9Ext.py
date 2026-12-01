"""V9Ext.py - /render_v9/V9Ext (extension on the render_v9 COMP, op.RenderV9)

v9 · Adaptive network, phase P1 (docs/td-port-plan-v9.md): the LOADER. Reads one network .npz
(code/python/growth/network_v9.py or the study's export9) and uploads it as float data textures,
once per network, through Script TOPs (script_<name>, OnCookTex). Nothing here runs per frame.

Textures (RGBA32F, 1024 wide, texel i = row i // 1024, column i % 1024, row 0 at the bottom):
  seg_p0  per segment   start x, y, z, level (0 link, 1 hypha, 2 sub-hypha, 2.5 flower ray, 3 twig)
  seg_p1  per segment   end x, y, z, seed (0-1, per branch)
  seg_e   per segment   link id (>= 0 link, < 0 node -id-1), strand copy 0-4, s at start, s at end
  seg_d   per segment   delay at start, delay at end (-1 = the link strand itself), birth, kind
  pt_p    per point     x, y, z, size level (2.4 node, 3.4 keystone, ~0.7-1.6 flower)
  pt_e    per point     link id, s, delay, seed
  nodes   per node      x, y, z, is keystone (0/1)
  edges   per link      a, b, T (birth units), max hypha delay
Coordinates as in the file: metres, floor centre at the origin, y up.

Custom pars (page V9): Network (file, relative to the project folder), Load (pulse).
P7: Bank (folder of .npz networks, listed by folder_bank), Bank Index (Network = that file),
Regrow (pulse: V9StateExt.Regrow), Regrow Every (min, 0 = off; timer_regrow runs only while the
experience state is idle).
Promoted: Load(path=None), NextNetwork(), CookTextures(), Info (dict: counts, H, seed), Arrays (numpy arrays).
"""

import json
import os

import numpy as np

W = 1024
NAMES = ('seg_p0', 'seg_p1', 'seg_e', 'seg_d', 'pt_p', 'pt_e', 'nodes', 'edges')


class V9Ext:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.Arrays = {}
        self.Info = {}
        try:
            self.Load(cook=False)                  # the Script TOPs can't call the extension yet
            run("op(%r).CookTextures()" % ownerComp.path, delayFrames=1)
        except Exception as e:                     # no file yet: stay empty, say why
            self.Info = {'error': str(e)}
            self._writeInfo()

    # ------------------------------------------------------------ promoted

    def Load(self, path=None, cook=True):
        path = path or self.ownerComp.par.Network.eval()
        full = path if os.path.isabs(path) else os.path.join(project.folder, path)
        d = np.load(full)
        f32 = np.float32
        lp, la, le = d['line_pos'].astype(f32), d['line_attr'].astype(f32), d['line_edge'].astype(f32)
        a, b = lp[0::2], lp[1::2]                  # every 2 vertices = one segment
        la0, la1, le0, le1 = la[0::2], la[1::2], le[0::2], le[1::2]
        n = len(a)
        A = {}
        A['seg_p0'] = np.column_stack([a, la0[:, 1]])
        A['seg_p1'] = np.column_stack([b, la0[:, 2]])
        A['seg_e'] = np.column_stack([le0[:, 0], le0[:, 3], le0[:, 1], le1[:, 1]])
        A['seg_d'] = np.column_stack([le0[:, 2], le1[:, 2], la0[:, 0], la0[:, 3]])
        pp, pa, pe = d['pt_pos'].astype(f32), d['pt_attr'].astype(f32), d['pt_edge'].astype(f32)
        A['pt_p'] = np.column_stack([pp, pa[:, 1]])
        A['pt_e'] = np.column_stack([pe[:, 0], pe[:, 1], pe[:, 2], pa[:, 2]])
        nodes = d['nodes'].astype(f32)
        ks = np.zeros(len(nodes), f32)
        ks[d['keystones']] = 1
        A['nodes'] = np.column_stack([nodes, ks])
        ed = d['edges'].astype(f32)
        A['edges'] = np.column_stack([ed, d['edge_T'].astype(f32), d['edge_maxdel'].astype(f32)])
        self.Arrays = {k: np.ascontiguousarray(v, dtype=f32) for k, v in A.items()}
        meta = json.loads(str(d['meta']))
        self.Info = {'file': path, 'seed': meta.get('seed'), 'H': meta.get('H'), 'segments': n,
                     'points': len(pp), 'nodes': len(nodes), 'edges': len(ed),
                     'keystones': [int(k) for k in d['keystones']], 'nodes_param': meta.get('params', {}).get('nodes'),
                     'ks_links': [int(k) for k in d['ks_links']] if 'ks_links' in d.files else []}
        self._writeInfo()
        if cook:
            self.CookTextures()
            try:                                   # P3: a new network starts from scratch
                self.ownerComp.ext.V9StateExt.Reset()
            except Exception:
                pass
            for name in ('script_edge_state', 'script_edge_signal', 'script_node_state', 'script_edge_reach'):
                s = self.ownerComp.op(name)        # state textures sized for the new network in
                if s is not None:                  # the same frame (29 Nov: Vulkan device lost)
                    s.cook(force=True)
        return self.Info

    def NextNetwork(self):
        """P7: the next network of the bank (folder Bank, folder_bank DAT): Bank Index + 1; the
        Network par follows it (expression) and parexec_v9 loads it."""
        self.ownerComp.par.Bankindex = int(self.ownerComp.par.Bankindex.eval()) + 1

    def CookTextures(self):
        for k in NAMES:
            s = self.ownerComp.op('script_' + k)
            if s is not None:
                s.cook(force=True)

    # ------------------------------------------------------------ Script TOPs

    def OnCookTex(self, scriptOp):
        k = scriptOp.name[len('script_'):]
        arr = self.Arrays.get(k)
        if arr is None or len(arr) == 0:
            scriptOp.copyNumpyArray(np.zeros((1, 1, 4), np.float32))
            return
        n = len(arr)
        w = min(W, n)
        rows = (n + w - 1) // w
        img = np.zeros((rows * w, 4), np.float32)
        img[:n] = arr
        scriptOp.copyNumpyArray(img.reshape(rows, w, 4))

    # ------------------------------------------------------------ helpers

    def _writeInfo(self):
        t = self.ownerComp.op('table_info')
        if t is None:
            return
        t.clear()
        for k, v in self.Info.items():
            t.appendRow([k, json.dumps(v) if isinstance(v, (list, dict)) else v])
        H = self.Info.get('H') or [1, 1, 1]
        for k, v in zip(('hx', 'hy', 'hz'), H):    # TD expressions read these cells (DAT cells are
            t.appendRow([k, v])                     # dependency-tracked, Python attributes are not)
