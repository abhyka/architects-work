"""GrowthExt.py - /growth/GrowthExt (extension on the growth COMP)

Runs a SPACE COLONIZATION network on top of the shared network base. Mode picks which:
  colonize   algo_colonize  - dense core + explorers reaching for the edges (main direction)
  keystones  algo_keystones - EXPERIMENT: four keystones connected by feathery veins
  webcam     algo_webcam    - EXPERIMENT: the network grows into what the camera sees
                              (reads null_density, a small 0..1 image, ~10x a second)
and keeps its latest skeleton ready for drawing.

  Tick()     called every frame by execute_tick; steps the network at Steprate Hz
  Reset()    rebuilds the network from scratch (Seed, Maxnodes, canvas size)
  segs       latest skeleton as a (2, MAX_SEGMENTS, 4) float array (see network.export);
             /lines reads it every frame to draw the branches
  Stats      dict with node/tip/segment/food counts and the last step time in ms

Custom parameters (page Growth): Play, Reset, Speed, Steprate, Maxnodes, Seed,
Canvasw, Canvash, and live: Coresize, Edgereach, Explore (canvas-relative:
0 = centre, 1 = canvas edge). Page Lines: the /lines look, bound.
"""

import time

MAX_SEGMENTS = 16384


class GrowthExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.net = None
        self.segs = None
        self.acc = 0.0
        self.stepMs = 0.0
        # The first network is built in onInitTD, once the extension is fully attached.

    def onInitTD(self):
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        p = self.ownerComp.par
        mode = p.Mode.eval()
        dat = {'keystones': 'algo_keystones', 'webcam': 'algo_webcam'}.get(mode, 'algo_colonize')
        Algo = self.ownerComp.op(dat).module.Algo
        # the experiments are much finer, so they get a bigger node budget
        maxn = int(p.Maxnodes.eval())
        if mode in ('keystones', 'webcam'):
            maxn = max(maxn, 12000)
        self.net = Algo(p.Canvasw.eval(), p.Canvash.eval(), maxn, int(p.Seed.eval()))
        self._pushLive()
        self.acc = 0.0
        self._export()

    def Tick(self):
        p = self.ownerComp.par
        if self.net is None or not p.Play.eval():
            return
        self._pushLive()
        self._feedDensity()
        dt = 1.0 / max(float(p.Steprate.eval()), 1.0)
        self.acc += absTime.stepSeconds
        steps = 0
        t0 = time.perf_counter()
        while self.acc >= dt and steps < 3:          # catch up at most 3 steps per frame
            self.net.step(dt * float(p.Speed.eval()))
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
        return s

    # ------------------------------------------------------------ internal

    def _pushLive(self):
        """Settings that can change while it runs (no reset needed)."""
        p = self.ownerComp.par
        self.net.core_r = float(p.Coresize.eval())
        self.net.edge_r = max(float(p.Edgereach.eval()), self.net.core_r + 0.05)
        self.net.explore = float(p.Explore.eval())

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

    def _export(self):
        self.segs = self.net.export(MAX_SEGMENTS)
