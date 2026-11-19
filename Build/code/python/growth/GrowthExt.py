"""GrowthExt.py - /growth/GrowthExt (extension on the growth COMP)

Runs one growth algorithm and hands its skeleton to the GPU.

  Tick()     called every frame by execute_tick; steps the algorithm at Steprate Hz
  Reset()    rebuilds the network from scratch (Algorithm, Seed, Maxnodes, canvas size)
  OnCook()   called by script_segments' onCook; copies the segment array into the texture
  Stats      dict with node/tip/segment counts and the last step time in ms

Custom parameters (page Growth): Algorithm, Play, Reset, Speed, Steprate, Maxnodes,
Seed, Canvasw, Canvash.
Output: null_out_field, the guide field the particles read (same format as the fake one).
"""

import time

import numpy as np

MAX_SEGMENTS = 4096


class GrowthExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.net = None
        self.segs = None
        self.acc = 0.0
        self.stepMs = 0.0
        # Don't build the network here: Reset() cooks script_segments, whose callback
        # calls back into this extension, and TD forbids using an extension while it is
        # still initializing. onInitTD runs right after, once the extension is attached.

    def onInitTD(self):
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        p = self.ownerComp.par
        name = 'algo_hyphae' if p.Algorithm.eval() == 'hyphae' else 'algo_colonize'
        algoDat = self.ownerComp.op(name)
        algoDat.module          # make sure the latest code from disk is compiled
        Algo = algoDat.module.Algo
        self.net = Algo(p.Canvasw.eval(), p.Canvash.eval(), int(p.Maxnodes.eval()), int(p.Seed.eval()))
        self.acc = 0.0
        self._export()

    def Tick(self):
        p = self.ownerComp.par
        if self.net is None or not p.Play.eval():
            return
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

    def OnCook(self, scriptOp):
        if self.segs is not None:
            scriptOp.copyNumpyArray(self.segs)

    @property
    def Stats(self):
        s = self.net.stats() if self.net else {}
        s['stepMs'] = round(self.stepMs, 2)
        return s

    # ------------------------------------------------------------ internal

    def _export(self):
        self.segs = self.net.export(MAX_SEGMENTS)
        self.ownerComp.op('script_segments').cook(force=True)
