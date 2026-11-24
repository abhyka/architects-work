"""GrowthExt.py - /growth/GrowthExt (extension on the growth COMP)

Runs a SPACE COLONIZATION network on top of the shared network base. Mode picks which:
  reactive   algo_reactive  - the idle network of colonize PLUS growth that follows the F4
                              keystone connections (op.Network): grows, joins, retracts,
                              PLUS a visitor branch per tracked person (op.Tracking): from
                              the canvas edge in front of them toward the core, growing while
                              they stay (Visitors page), retracting when they leave
  colonize   algo_colonize  - dense core + explorers reaching for the edges (idle only)
  keystones  algo_keystones - EXPERIMENT: four keystones connected by feathery veins
  webcam     algo_webcam    - EXPERIMENT: the network grows into what the camera sees
                              (reads null_density, a small 0..1 image, ~10x a second)
and keeps its latest skeleton ready for drawing.

  Tick()     called every frame by execute_tick; steps the network at Steprate Hz
  Reset()    rebuilds the network from scratch (Seed, Maxnodes, canvas size)
  segs       latest skeleton as a (2, MAX_SEGMENTS, 4) float array (see network.export);
             /lines reads it every frame to draw the branches
  LayerSegs  the same for the BACK LAYERS (fake depth, Depth page): Layers extra quiet idle
             networks (algo_colonize, not interactive) behind the main one, each off-centre
             with its own seed, Layer Nodes budget and Layer Speed, so the canvas reads as
             a deep web; /lines draws them dimmer, softer and slower
  Stats      dict with node/tip/segment/food counts and the last step time in ms

Custom parameters (page Growth): Play, Reset, Speed, Steprate, Maxnodes, Seed,
Canvasw, Canvash, and live: Coresize, Edgereach, Explore (canvas-relative:
0 = centre, 1 = canvas edge). Page Lines: the /lines look, bound.
"""

import math
import time

MAX_SEGMENTS = 16384


class GrowthExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.net = None
        self.segs = None
        self.acc = 0.0
        self.stepMs = 0.0
        self.visitors = {}      # person id -> {'x': edge x (growth m), 'gen': n, 'strength': s}
        self.retiring = []      # visitor branches whose person left / moved on: [key, x, strength]
        self._gen = 0
        self.layers = []
        self.layer_segs = []
        # The first network is built in onInitTD, once the extension is fully attached.

    def onInitTD(self):
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        p = self.ownerComp.par
        mode = p.Mode.eval()
        dat = {'keystones': 'algo_keystones', 'webcam': 'algo_webcam',
               'reactive': 'algo_reactive'}.get(mode, 'algo_colonize')
        Algo = self.ownerComp.op(dat).module.Algo
        # the experiments are much finer, so they get a bigger node budget
        maxn = int(p.Maxnodes.eval())
        if mode in ('keystones', 'webcam'):
            maxn = max(maxn, 12000)
        self.net = Algo(p.Canvasw.eval(), p.Canvash.eval(), maxn, int(p.Seed.eval()))
        self.visitors, self.retiring = {}, []
        self._buildLayers()
        self._pushLive()
        self.acc = 0.0
        self._export()

    def Tick(self):
        p = self.ownerComp.par
        if self.net is None or not p.Play.eval():
            return
        self._pushLive()
        self._feedDensity()
        self._feedLinks()
        dt = 1.0 / max(float(p.Steprate.eval()), 1.0)
        self.acc += absTime.stepSeconds
        steps = 0
        t0 = time.perf_counter()
        while self.acc >= dt and steps < 3:          # catch up at most 3 steps per frame
            self.net.step(dt * float(p.Speed.eval()))
            for L in self.layers:                    # back layers: slower, quieter
                L.step(dt * float(p.Speed.eval()) * float(p.Layerspeed.eval()))
            self.acc -= dt
            steps += 1
        if steps:
            self.stepMs = (time.perf_counter() - t0) * 1000.0 / steps
            self._export()
        if self.acc > dt:                            # fell behind: drop the backlog
            self.acc = 0.0

    @property
    def Stats(self):
        s = self.net.stats() if self.net else {}
        s['stepMs'] = round(self.stepMs, 2)
        s['layers'] = [int(L.count) for L in getattr(self, 'layers', [])]
        return s

    @property
    def LayerSegs(self):
        return self.layer_segs

    # ------------------------------------------------------------ depth layers

    # back-layer core centres (canvas-relative), so they spread over the canvas
    LAYER_CENTRES = [(0.28, 0.66), (0.72, 0.34)]

    def _buildLayers(self):
        p = self.ownerComp.par
        self.layers = []
        self.layer_segs = []
        n = int(p.Layers.eval()) if hasattr(p, 'Layers') else 0
        Algo = self.ownerComp.op('algo_colonize').module.Algo
        w, h = float(p.Canvasw.eval()), float(p.Canvash.eval())
        for i in range(min(n, len(self.LAYER_CENTRES))):
            L = Algo(w, h, int(p.Layernodes.eval()), int(p.Seed.eval()) + 101 * (i + 1))
            fx, fy = self.LAYER_CENTRES[i]
            L.cx, L.cy = fx * w, fy * h                # off-centre core
            self.layers.append(L)

    def _pushLayers(self):
        p = self.ownerComp.par
        for L in self.layers:
            L.core_r = float(p.Layercore.eval())
            L.edge_r = max(float(p.Edgereach.eval()), L.core_r + 0.05)
            L.explore = float(p.Explore.eval())
            L.smooth = int(p.Smooth.eval()) if hasattr(p, 'Smooth') else 0
            L.seed_heads = float(p.Seedheads.eval()) * 0.5 if hasattr(p, 'Seedheads') else 0.0
            L.seed_size = float(p.Seedsize.eval()) if hasattr(p, 'Seedsize') else 1.0

    # ------------------------------------------------------------ internal

    def _pushLive(self):
        """Settings that can change while it runs (no reset needed)."""
        p = self.ownerComp.par
        self.net.core_r = float(p.Coresize.eval())
        self.net.edge_r = max(float(p.Edgereach.eval()), self.net.core_r + 0.05)
        self.net.explore = float(p.Explore.eval())
        # look (display only, Look page): smoothing, seed heads
        if hasattr(p, 'Smooth'):
            self.net.smooth = int(p.Smooth.eval())
            self.net.seed_heads = float(p.Seedheads.eval())
            self.net.seed_size = float(p.Seedsize.eval())
        # reactive: how fast and feathery the connection / visitor branches are (Visitors page),
        # and how far below the canvas they may grow (the tracked area in front of it)
        if hasattr(p, 'Branchspeed'):
            self.net.branch_speed = float(p.Branchspeed.eval())
            self.net.ymin = -self._trackedDepth()
        if hasattr(p, 'Fronddensity'):
            self.net.frond_density = float(p.Fronddensity.eval())
            self.net.frond_len = float(p.Frondlength.eval())
        if hasattr(p, 'Layers'):
            if len(getattr(self, 'layers', [])) != int(p.Layers.eval()):
                self._buildLayers()                  # layer count changed: rebuild the back layers
            self._pushLayers()

    def _feedDensity(self):
        """Webcam mode: hand the small density image (null_density, row 0 = bottom) to the
        algorithm about 10 times a second. Reading a GPU image back costs a little, so not
        every frame, and the image is tiny (about 96 x 41)."""
        if not hasattr(self.net, 'set_density'):
            return
        if absTime.frame % 6 != 0:
            return
        d = self.ownerComp.op('null_density')
        if d is None:
            return
        self.net.set_density(d.numpyArray()[..., 0])

    def _feedLinks(self):
        """Reactive mode: hand F4's connections to the algorithm, in growth metres
        (origin bottom-left of the canvas, y up; floor y runs from the back wall down)."""
        if not hasattr(self.net, 'set_links'):
            return
        surf = op.Config.Surface('main_canvas')
        sx, sy, sh = surf['x'], surf['y'], surf['h']
        keys = {}
        t = op.Config.op('null_out_keystones')
        for i in range(1, t.numRows):
            keys[t[i, 'id'].val] = (float(t[i, 'x'].val) - sx, sh - (float(t[i, 'y'].val) - sy))
        links = []
        c = op.Network.op('null_out_connections')
        for i in range(1, c.numRows):
            a, b, kind = c[i, 'a'].val, c[i, 'b'].val, c[i, 'kind'].val
            if a in keys and b in keys:
                links.append({'key': (a, b, kind), 'A': keys[a], 'B': keys[b], 'kind': kind,
                              'strength': float(c[i, 'strength'].val)})
        links += self._visitorLinks(surf)
        self.net.set_links(links)

    def _visitorLinks(self, surf):
        """One 'visit' link per tracked person: from their FEET (the tracked area lies below the
        canvas in growth coordinates, y < 0) toward the canvas centre. Strength grows by
        Visitor Grow per second up to Visitor Reach while they stay; walking more than Follow
        away starts a new branch at their feet and lets the old one retract; when they leave,
        their branch shrinks at Visitor Shrink."""
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        w, h = float(p.Canvasw.eval()), float(p.Canvash.eval())
        on = bool(p.Visitors.eval())
        grow, shrink = float(p.Visitorgrow.eval()), float(p.Visitorshrink.eval())
        cap, follow = float(p.Visitorreach.eval()), float(p.Visitorfollow.eval())
        ymin = -self._trackedDepth()
        people = {}
        t = op.Tracking.op('null_out_people')
        if on and t is not None:
            for i in range(1, t.numRows):
                x = float(t[i, 'x'].val) - surf['x']
                y = surf['h'] - (float(t[i, 'y'].val) - surf['y'])       # floor -> growth metres
                people[t[i, 'id'].val] = (min(max(x, 0.1), w - 0.1), min(max(y, ymin + 0.1), h - 0.1))
        # people who left, or walked on: their branch retires and retracts
        for pid in list(self.visitors):
            v = self.visitors[pid]
            if pid not in people or math.hypot(people[pid][0] - v['x'], people[pid][1] - v['y']) > follow:
                self.retiring.append([('P%s' % pid, 'core', 'v%d' % v['gen']), (v['x'], v['y']), v['strength']])
                del self.visitors[pid]
        for pid, (x, y) in people.items():
            v = self.visitors.get(pid)
            if v is None:
                self._gen += 1
                v = self.visitors[pid] = {'x': x, 'y': y, 'gen': self._gen, 'strength': 0.0}
            v['strength'] = min(cap, v['strength'] + grow * dt)
        for r in self.retiring:
            r[2] -= shrink * dt
        self.retiring = [r for r in self.retiring if r[2] > 0.0]
        centre = (w * 0.5, h * 0.5)
        links = [{'key': ('P%s' % pid, 'core', 'v%d' % v['gen']), 'A': (v['x'], v['y']), 'B': centre,
                  'kind': 'visit', 'strength': v['strength']} for pid, v in self.visitors.items()]
        links += [{'key': key, 'A': A, 'B': centre, 'kind': 'visit', 'strength': s}
                  for key, A, s in self.retiring]
        return links

    @property
    def TrackedDepth(self):
        """How far the growth area reaches below the canvas (the tracked area), metres.
        /lines renders that strip with its second camera for the tracked-area output."""
        return self._trackedDepth()

    def _trackedDepth(self):
        """Depth of the tracked area right in front of the canvas (metres), 0 if none."""
        t = op.Config.op('null_out_surfaces')
        for i in range(1, t.numRows):
            if t[i, 'name'].val == 'tracked_area':
                return float(t[i, 'h'].val)
        return 0.0

    @property
    def Visitors(self):
        """Current visitor branches: person id -> strength (for checks and the test view)."""
        return {pid: round(v['strength'], 2) for pid, v in self.visitors.items()}

    def _export(self):
        self.segs = self.net.export(MAX_SEGMENTS)
        self.layer_segs = [L.export(MAX_SEGMENTS // 2) for L in getattr(self, 'layers', [])]
