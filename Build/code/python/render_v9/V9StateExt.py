"""V9StateExt.py - /render_v9/V9StateExt (second extension on render_v9, op.RenderV9)

v9 phase P3 (docs/td-port-plan-v9.md, section 2): the adaptive network's STATE, a port of the
study's init8 / sim8 / explore8 / dijk8 / signal8 (reference/volumetric-mycelium.html#v9). The
network geometry never changes; only these small arrays do, and the shaders read them.

Per link (E ~ 30-120): state off / grow / on / shrink / die; ga, gb = grown length from end a /
b (birth units); w = strength; h = hyphae clock; age / life (Lifetime x U(0.6, 1.4)); df = die-back
front from the end it grew from. Per node: x = alive clock, hit = touch flash, G = signal distance.
  - links grow out from living nodes (exploration every 0.5 s while live links < 1.1 x nodes,
    else every U(1.5, 3) s), keystones are always alive
  - strength decays with half-life Memory; an 'on' link below 0.07 shrinks back into its nodes
  - a fully grown link lives Lifetime x U(0.6, 1.4) s, then dies back root to tip
  - simulated visitors every U(1.1, 2.2) / Traffic s: a route between two nodes (60 % keystones),
    cost T / (0.15 + w); when the signal front passes a link's midpoint the link gets +0.24
    (visitor route), +0.35 (touch route), +0.03 (flood) -> busy routes become the main veins
Writes every frame (Script TOPs, RGBA32F, 1 px high, via OnCookState):
  edge_state   E      ga, gb, w, h
  edge_signal  E      Ga, Gb, T, df (signed: + from end a, - from end b, 0 = not dying)
  node_state   nodes  x, isKeystone, hit, G
and the signal uniform (time since the signal x 1.6 = front, amplitude) in table_signal.
Per-frame Python on purpose (the plan): a few hundred floats; route finding and strengthening
are graph logic TD nodes can't express.

Custom pars (page State): Running, Speed (1), Memory (45 s), Lifetime (45 s), Traffic (1), Reset.
P4 (29 Nov): keystone TOUCH (study: touch8). With Touch Input on, Tick reads op.Touch's
null_out_touch (K1, K2, ... in config order = the network's keystones in that order) and, when a
stone goes from released to touched: the stone flashes (hit = 1); if another stone was touched
within the last 5 s the route between the two lights up and is reinforced (gain 1, +.35 per
link), otherwise a signal floods the whole network from the stone (gain 1).
Touch Hold (s, not in the study): after a touch the simulated visitors pause, so the touch's wave
runs its full course instead of being replaced by the next visitor route within ~1.5 s (one wave
at a time, as in the study). 0 = the study's behaviour.
Promoted: Reset(), Tick(), Touch(node), TouchKeystone(k), OnCookState(scriptOp).
"""

import math
import random

import numpy as np


class V9StateExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.rng = random.Random()
        self.E, self.nodes, self.ks, self.adj, self.sig = [], [], [], [], None
        self.T = self.idleT = self.expT = 0.0
        # the loaded network lives in V9Ext, which can't be read while extensions start
        run("op(%r).Reset()" % ownerComp.path, delayFrames=1)

    # ------------------------------------------------------------ setup

    def Reset(self):
        A = self.ownerComp.ext.V9Ext.Arrays
        ed = A.get('edges')
        nd = A.get('nodes')
        self.E = []
        self.nodes = []
        self.ks = []
        self.adj = []
        self.T = 0.0
        self.sig = None
        self.idleT = 0.0
        self.expT = 0.0
        self.ksT = []                  # recent keystone touches: (node, time)
        self.touched = set()           # touch ids held last frame
        info = self.ownerComp.ext.V9Ext.Info
        self.ksOrder = [int(k) for k in info.get('keystones', [])]
        if ed is None or nd is None:
            return
        n = len(nd)
        self.ks = [i for i in range(n) if nd[i, 3] > 0.5]
        for i in range(len(ed)):
            a, b, T, md = int(ed[i, 0]), int(ed[i, 1]), float(ed[i, 2]), float(ed[i, 3])
            self.E.append(dict(a=a, b=b, T=T, md=md, ga=0.0, gb=0.0, w=0.0, h=0.0, state='off',
                               frm=a, age=0.0, life=0.0, df=0.0, Ga=1e4, Gb=1e4))
        self.adj = [[] for _ in range(n)]
        for k, e in enumerate(self.E):
            self.adj[e['a']].append(k)
            self.adj[e['b']].append(k)
        self.nodes = [dict(x=(0.01 if i in self.ks else -1.0), hit=0.0, G=1e4) for i in range(n)]

    # ------------------------------------------------------------ rules (study: sim8 etc.)

    def _nodeOn(self, i):
        if i in self.ks:
            return True
        for k in self.adj[i]:
            e = self.E[k]
            if e['state'] in ('on', 'die') or (e['state'] == 'grow' and e['frm'] == i):
                return True
        return False

    def _explore(self, near=None):
        c = [e for e in self.E if e['state'] == 'off' and (self._nodeOn(e['a']) or self._nodeOn(e['b']))
             and (near is None or e['a'] == near or e['b'] == near)]
        if not c:
            return
        e = c[self.rng.randrange(len(c))]
        e['state'] = 'grow'
        e['w'] = 0.2
        e['h'] = 0.0
        e['frm'] = e['a'] if self._nodeOn(e['a']) else e['b']
        if e['frm'] == e['a']:
            e['ga'] = max(e['ga'], 0.0)
        else:
            e['gb'] = max(e['gb'], 0.0)

    def _dijk(self, src, cost):
        n = len(self.nodes)
        d = [math.inf] * n
        pv = [-1] * n
        done = [False] * n
        d[src] = 0.0
        while True:
            u, b = -1, math.inf
            for i in range(n):
                if not done[i] and d[i] < b:
                    b, u = d[i], i
            if u < 0:
                break
            done[u] = True
            for k in self.adj[u]:
                e = self.E[k]
                if e['state'] != 'on':
                    continue
                v = e['b'] if e['a'] == u else e['a']
                c = cost(e)
                if d[u] + c < d[v]:
                    d[v] = d[u] + c
                    pv[v] = k
        return d, pv

    def _signal(self, kind, src, dst, gain):
        E = self.E
        passes = []
        if kind == 'flood':
            d, _ = self._dijk(src, lambda e: e['T'])
            for k, e in enumerate(E):
                on = e['state'] == 'on'
                e['Ga'] = d[e['a']] if on and math.isfinite(d[e['a']]) else 1e4
                e['Gb'] = d[e['b']] if on and math.isfinite(d[e['b']]) else 1e4
                if on and math.isfinite(d[e['a']]):
                    passes.append([k, min(d[e['a']], d[e['b']]) + e['T'] * 0.5, 0.03])
            for i, nd in enumerate(self.nodes):
                nd['G'] = d[i] if math.isfinite(d[i]) else 1e4
        else:
            d, pv = self._dijk(src, lambda e: e['T'] / (0.15 + e['w']))
            if not math.isfinite(d[dst]):
                return False
            for e in E:
                e['Ga'] = e['Gb'] = 1e4
            for nd in self.nodes:
                nd['G'] = 1e4
            v, chain = dst, []
            while v != src:
                k = pv[v]
                e = E[k]
                u = e['b'] if e['a'] == v else e['a']
                chain.append((k, u))
                v = u
            chain.reverse()
            off = 0.0
            self.nodes[src]['G'] = 0.0
            for k, u in chain:
                e = E[k]
                if u == e['a']:
                    e['Ga'], e['Gb'] = off, 1e4
                else:
                    e['Gb'], e['Ga'] = off, 1e4
                passes.append([k, off + e['T'] * 0.5, 0.35 if gain > 0.8 else 0.24])
                off += e['T']
                self.nodes[e['b'] if u == e['a'] else e['a']]['G'] = off
        self.sig = dict(t0=self.T, gain=gain, passes=passes)
        return True

    def Tick(self):
        p = self.ownerComp.par
        if not p.Running.eval() or not self.E:
            return
        dt = min(max(absTime.stepSeconds, 1e-4), 0.05)
        self.T += dt
        if p.Touchinput.eval():
            self._touchInput()
        rate = float(p.Speed.eval())
        dec = math.log(2) / max(float(p.Memory.eval()), 0.1)
        life9 = float(p.Lifetime.eval())
        rr = self.rng.uniform
        for e in self.E:
            st = e['state']
            if st == 'grow':
                if e['frm'] == e['a']:
                    e['ga'] += dt * rate
                else:
                    e['gb'] += dt * rate
                if e['ga'] + e['gb'] >= e['T']:
                    e['state'] = 'on'
                    e['age'] = 0.0
                    e['life'] = 0.0
                    if e['frm'] == e['a']:
                        e['ga'] = e['T']
                    else:
                        e['gb'] = e['T']
            elif st == 'on':
                e['w'] -= e['w'] * dec * dt
                e['h'] = min(8.0, e['h'] + dt * rate)
                if e['w'] < 0.07:
                    e['state'] = 'shrink'
                e['age'] += dt
                if not e['life']:
                    e['life'] = life9 * rr(0.6, 1.4)
                if e['age'] > e['life']:
                    e['state'] = 'die'
                    e['df'] = 0.0
            elif st == 'die':
                e['df'] += dt * rate * 1.1
                if e['df'] > e['T'] + e['md'] + 0.3:
                    e.update(state='off', ga=0.0, gb=0.0, w=0.0, h=0.0, df=0.0, age=0.0, life=0.0)
            elif st == 'shrink':
                e['h'] = max(-1.0, e['h'] - dt * 3)
                if e['h'] <= 0:
                    e['ga'] = max(0.0, e['ga'] - dt * rate * 1.4)
                    e['gb'] = max(0.0, e['gb'] - dt * rate * 1.4)
                    if e['ga'] <= 0 and e['gb'] <= 0:
                        e.update(state='off', w=0.0, age=0.0, life=0.0)
        for i, nd in enumerate(self.nodes):
            on = self._nodeOn(i) and (i in self.ks or any(
                (self.E[k]['a'] == i and self.E[k]['ga'] >= self.E[k]['T'] - 0.01) or
                (self.E[k]['b'] == i and self.E[k]['gb'] >= self.E[k]['T'] - 0.01) or
                (self.E[k]['frm'] == i and self.E[k]['state'] != 'off') for k in self.adj[i]))
            nd['x'] = min(10.0, max(nd['x'], 0.0) + dt) if on else max(-1.0, nd['x'] - dt * 2)
            nd['hit'] = max(0.0, nd['hit'] - dt * 0.5)
        live = sum(1 for e in self.E if e['state'] in ('on', 'grow'))
        self.expT -= dt
        if self.expT <= 0:
            self.expT = 0.5 if live < len(self.nodes) * 1.1 else rr(1.5, 3)
            self._explore()
        self.idleT -= dt
        if self.idleT <= 0:
            self.idleT = rr(1.1, 2.2) / max(0.05, float(p.Traffic.eval()))
            n = len(self.nodes)

            def pick():
                return self.ks[self.rng.randrange(len(self.ks))] if (self.ks and self.rng.random() < 0.6) else self.rng.randrange(n)
            for _ in range(6):
                a, b = pick(), pick()
                if a != b and self._signal('path', a, b, 0.5):
                    break
        if self.sig:
            f = (self.T - self.sig['t0']) * 1.6
            keep = []
            for k, at, amt in self.sig['passes']:
                if f < at:
                    keep.append([k, at, amt])
                    continue
                e = self.E[k]
                if e['state'] == 'on':
                    e['w'] = min(1.0, e['w'] + amt)
            self.sig['passes'] = keep
        self._writeSignal()
        for name in ('script_edge_state', 'script_edge_signal', 'script_node_state'):
            s = self.ownerComp.op(name)
            if s is not None:
                s.cook(force=True)

    def Touch(self, node):
        """A touch on keystone NODE (study: touch8): flash; route to a keystone touched in the
        last 5 s, else flood from this one."""
        if not (0 <= node < len(self.nodes)):
            return
        self.nodes[node]['hit'] = 1.0
        self.idleT = max(self.idleT, float(self.ownerComp.par.Touchhold.eval()))
        self.ksT = [(k, t) for k, t in self.ksT if self.T - t < 5 and k != node]
        if self.ksT:
            k, _ = self.ksT.pop()
            if self._signal('path', k, node, 1.0):
                self.ksT = []
                return
        self._signal('flood', node, 0, 1.0)
        self.ksT.append((node, self.T))

    def TouchKeystone(self, k):
        """Touch the k-th keystone (0 = K1) of this network."""
        if 0 <= k < len(self.ksOrder):
            self.Touch(self.ksOrder[k])

    def _touchInput(self):
        t = getattr(op, 'Touch', None)
        t = t.op('null_out_touch') if t is not None else None
        if t is None:
            return
        now = set()
        for i, row in enumerate(t.rows()[1:]):
            if row[1].val == '1':
                now.add(i)
                if i not in self.touched:
                    self.TouchKeystone(i)
        self.touched = now

    # ------------------------------------------------------------ outputs

    def _writeSignal(self):
        t = self.ownerComp.op('table_signal')
        if t is None:
            return
        st2 = self.T - self.sig['t0'] if self.sig else -1
        vals = [st2 * 1.6, st2 * 1.6 - 1.8, st2 * 1.6 - 3.6, math.exp(-st2 * 0.07) * self.sig['gain']] if st2 >= 0 else [0, 0, 0, 0]
        if t.numRows != 2:
            t.clear()
            t.appendRow(['f0', 'f1', 'f2', 'amp'])
            t.appendRow(vals)
        else:
            for c, v in enumerate(vals):
                t[1, c] = round(v, 4)

    def OnCookState(self, scriptOp):
        name = scriptOp.name[len('script_'):]
        if name == 'node_state':
            rows = [(nd['x'], 1.0 if i in self.ks else 0.0, nd['hit'], nd['G']) for i, nd in enumerate(self.nodes)]
        elif name == 'edge_state':
            rows = [(e['ga'], e['gb'], e['w'], e['h']) for e in self.E]
        else:
            rows = [(e['Ga'], e['Gb'], e['T'],
                     ((1 if e['frm'] == e['a'] else -1) * (e['df'] + 0.001)) if e['state'] == 'die' else 0.0) for e in self.E]
        if not rows:
            rows = [(0, 0, 0, 0)]
        scriptOp.copyNumpyArray(np.asarray(rows, np.float32).reshape(1, -1, 4))
