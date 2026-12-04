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
  edge_state   E      ga, gb, w (shown: follows w over ~.35 s), h
  edge_signal  E      Ga, Gb, T, df (signed: + from end a, - from end b, 0 = not dying)
  node_state   nodes  x, isKeystone, hit, G
  edge_reach   E      ra, rb (30 Nov: reach fronts from end a / b for strands 1-4), keystone link 0/1, 0
and the signal uniform (time since the signal x 1.6 = front, amplitude) in table_signal.
Per-frame Python on purpose (the plan): a few hundred floats; route finding and strengthening
are graph logic TD nodes can't express.

Custom pars (page State): Running, Speed (1), Memory (45 s), Lifetime (45 s), Traffic (1), Reset.
Explore (1, not in the study): scales how often a new link is tried (2 = twice as often).
Memory / Traffic / Explore follow the experience state (op.State) through the Mood nodes in
render_v9 (table_mood, one row per state; main canvas only, approaching = idle there).
P4 (29 Nov): keystone TOUCH (study: touch8). With Touch Input on, Tick reads op.Touch's
null_out_touch (K1, K2, ... in config order = the network's keystones in that order) and, when a
stone goes from released to touched: the stone flashes (hit = 1); if other stones are held at
the same time, a network forms between them (Connect, below); otherwise a ripple floods the
network from the stone and branches grow halfway toward every other stone (Reach), shrinking back
when the stone is released (Release). Halim, 29 Nov; the study lit a route for two stones within 5 s.
Touch Hold (s, not in the study): after a touch the simulated visitors pause, so the touch's wave
runs its full course instead of being replaced by the next visitor route within ~1.5 s (one wave
at a time, as in the study). 0 = the study's behaviour.
Flicker fixes (29 Nov, not in the study): the shown strength eases toward w (a visitor route
adds +.24 in one frame, which popped whole links with their hyphae on), and a new signal waits
until the current wave has faded out over .25 s, then fades in over .2 s (no hard cut).
P7 (29 Nov): Regrow() - every living link dies back (wither), then V9Ext.NextNetwork() loads
the next network of the bank, which grows from the keystones. A touch cancels a wither.
Connect / Reach / Release (29 Nov, Halim): one stone -> halfway toward all others; several held
together -> a network forms between them, then lights.
3 Dec (Halim: "the connection shrinks to one side"): a keystone link grown from both stones is
whole from both ends when they meet (was: whole from one end, so it died back one-sided), stays
while both stones are held, and when its life ends retracts into both stones (shrink) instead of
dying back from one root. Reach strands on a shrinking link retract instead of vanishing.
Promoted: Reset(), Regrow(), Connect(a, b), Reach(a), Release(node), ReleaseKeystone(k), Tick(), Touch(node), TouchKeystone(k), OnCookState(scriptOp).
"""

import math
import random

import numpy as np


class V9StateExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.rng = random.Random()
        self.E, self.nodes, self.ks, self.adj, self.sig, self.pend = [], [], [], [], None, None
        self.T = self.idleT = self.expT = 0.0
        # the loaded network lives in V9Ext, which can't be read while extensions start
        run("op(%r).Reset()" % ownerComp.path, delayFrames=1)

    # ------------------------------------------------------------ setup

    def Reset(self):
        A = self.ownerComp.ext.V9Ext.Arrays
        ed = A.get('edges')
        nd = A.get('nodes')
        self.E = []
        self.kl = {}                   # keystone pair -> its direct link (30 Nov)
        self.nodes = []
        self.ks = []
        self.adj = []
        self.T = 0.0
        self.sig = None
        self.pend = None               # next signal, waiting for the current wave to fade out
        self.fadeT = 0.0
        self.idleT = 0.0
        self.expT = 0.0
        self.ksT = []                  # recent keystone touches: (node, time)
        self.Events = []               # debugging: (time, what, detail), last 200
        self.touched = set()           # touch ids held last frame
        self.wither = False            # P7: the network is dying back before the next one loads
        self.form = []                 # Connect: links waiting to start growing (time, link, from node)
        self.conns = []                # Connect: routes forming between two stones (lit once grown)
        self.heldN = set()             # keystone nodes held right now
        self.touchT = {}               # keystone node -> time of its last touch
        self.relQ = []                 # (time, node): releases waiting for the minimum hold
        info = self.ownerComp.ext.V9Ext.Info
        self.ksOrder = [int(k) for k in info.get('keystones', [])]
        if ed is None or nd is None:
            return
        n = len(nd)
        self.ks = [i for i in range(n) if nd[i, 3] > 0.5]
        ksl = set(info.get('ks_links', []))           # 30 Nov: a link per keystone pair, touch only
        for i in range(len(ed)):
            a, b, T, md = int(ed[i, 0]), int(ed[i, 1]), float(ed[i, 2]), float(ed[i, 3])
            self.E.append(dict(a=a, b=b, T=T, md=md, ga=0.0, gb=0.0, w=0.0, h=0.0, state='off',
                               frm=a, age=0.0, life=0.0, df=0.0, Ga=1e4, Gb=1e4, wd=0.0))
        self.kl = {}
        for k in ksl:
            if k < len(self.E):
                e = self.E[k]
                e['ks'] = True
                self.kl[(min(e['a'], e['b']), max(e['a'], e['b']))] = k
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
        c = [e for e in self.E if e['state'] == 'off' and not e.get('q') and not e.get('ks') and (self._nodeOn(e['a']) or self._nodeOn(e['b']))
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

    def _dijk(self, src, cost, every=False):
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
                if e['state'] != 'on' and not every:
                    continue
                v = e['b'] if e['a'] == u else e['a']
                c = cost(e)
                if d[u] + c < d[v]:
                    d[v] = d[u] + c
                    pv[v] = k
        return d, pv

    def _signal(self, kind, src, dst, gain):
        """Plan a signal (study: signal8). Its distances and reinforcement passes are applied by
        _applySignal: at once when no wave is showing, else after the current wave has faded out
        over FADE s (no hard cut from one blue wave to the next)."""
        E = self.E
        passes = []
        Ga, Gb = [1e4] * len(E), [1e4] * len(E)
        G = [1e4] * len(self.nodes)
        if kind == 'flood':
            d, _ = self._dijk(src, lambda e: e['T'])
            for k, e in enumerate(E):
                on = e['state'] == 'on'
                if on and math.isfinite(d[e['a']]):
                    Ga[k] = d[e['a']]
                    passes.append([k, min(d[e['a']], d[e['b']]) + e['T'] * 0.5, 0.03])
                if on and math.isfinite(d[e['b']]):
                    Gb[k] = d[e['b']]
            G = [d[i] if math.isfinite(d[i]) else 1e4 for i in range(len(self.nodes))]
        else:
            d, pv = self._dijk(src, lambda e: e['T'] / (0.15 + e['w']))
            if not math.isfinite(d[dst]):
                return False
            v, chain = dst, []
            while v != src:
                k = pv[v]
                e = E[k]
                u = e['b'] if e['a'] == v else e['a']
                chain.append((k, u))
                v = u
            chain.reverse()
            off = 0.0
            G[src] = 0.0
            for k, u in chain:
                e = E[k]
                if u == e['a']:
                    Ga[k] = off
                else:
                    Gb[k] = off
                passes.append([k, off + e['T'] * 0.5, 0.35 if gain > 0.8 else 0.24])
                off += e['T']
                G[e['b'] if u == e['a'] else e['a']] = off
        new = dict(gain=gain, passes=passes, Ga=Ga, Gb=Gb, G=G)
        self._event('signal', '%s %d-%d' % (kind, src, dst))
        if self.sig is None:
            self._applySignal(new)
        else:
            if self.pend is None:
                self.fadeT = self.T
            self.pend = new
        return True

    FADE = 0.25

    def _applySignal(self, new):
        for k, e in enumerate(self.E):
            e['Ga'], e['Gb'] = new['Ga'][k], new['Gb'][k]
        for i, nd in enumerate(self.nodes):
            nd['G'] = new['G'][i]
        self.sig = dict(t0=self.T, gain=new['gain'], passes=new['passes'])
        self.pend = None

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
        for k, e in enumerate(self.E):
            st = e['state']
            if st == 'grow':
                cap = e.get('cap')                 # Reach: stop at the halfway point and wait
                gr = dt * rate * e.get('spd', 1.0)  # touch growth runs at Touch Speed
                if e.get('both'):                  # Connect on a keystone link: from both stones
                    e['ga'] += gr
                    e['gb'] += gr
                elif e['frm'] == e['a']:
                    e['ga'] = e['ga'] + gr if cap is None else min(cap, e['ga'] + gr)
                    if e.get('rch') is not None:   # 4 Dec: reaching from a while b's half (left
                        e['gb'] = max(0.0, e['gb'] - dt * rate * 1.4)   # by a released b) keeps shrinking
                else:
                    e['gb'] = e['gb'] + gr if cap is None else min(cap, e['gb'] + gr)
                    if e.get('rch') is not None:
                        e['ga'] = max(0.0, e['ga'] - dt * rate * 1.4)
                if e['ga'] + e['gb'] >= e['T']:
                    e.pop('spd', None)
                    e.pop('cap', None)
                    e['state'] = 'on'
                    e['age'] = 0.0
                    e['life'] = 0.0
                    if e.pop('both', None):           # met in the middle: whole from both stones
                        e['ga'] = e['gb'] = e['T']    # (3 Dec: was whole from one side only)
                        e['mid'] = True               # -> later retracts into both stones
                    elif e['frm'] == e['a']:
                        e['ga'] = e['T']
                    else:
                        e['gb'] = e['T']
            elif st == 'on':
                e['w'] -= e['w'] * dec * dt
                e['h'] = min(8.0, e['h'] + dt * rate)
                if e['w'] < 0.07:
                    e['state'] = 'shrink'
                e['age'] += dt
                if e.get('ks') and e['a'] in self.heldN and e['b'] in self.heldN:
                    e['age'] = 0.0                # 3 Dec: both stones still held -> stays
                    e['w'] = max(e['w'], 0.6)
                if not e['life']:
                    e['life'] = life9 * rr(0.6, 1.4)
                if e['age'] > e['life']:
                    if e.get('mid'):              # grown from both stones: back into both
                        e['state'] = 'shrink'
                    else:
                        e['state'] = 'die'
                        e['df'] = 0.0
            elif st == 'die':
                e['df'] += dt * rate * 1.1
                if e['df'] > e['T'] + e['md'] + 0.3:
                    e.update(state='off', ga=0.0, gb=0.0, w=0.0, wd=0.0, h=0.0, df=0.0, age=0.0, life=0.0)
                    e.pop('mid', None)
            elif st == 'shrink':
                if e.get('mid'):                   # each half only needs to reach the middle
                    e['ga'] = min(e['ga'], e['T'] * 0.5 + 0.06)
                    e['gb'] = min(e['gb'], e['T'] * 0.5 + 0.06)
                e['h'] = max(-1.0, e['h'] - dt * 3)
                if e['h'] <= 0:
                    e['ga'] = max(0.0, e['ga'] - dt * rate * 1.4)
                    e['gb'] = max(0.0, e['gb'] - dt * rate * 1.4)
                    if e['ga'] <= 0 and e['gb'] <= 0:
                        e.update(state='off', w=0.0, age=0.0, life=0.0)
                        e.pop('mid', None)
        for i, nd in enumerate(self.nodes):
            on = self._nodeOn(i) and (i in self.ks or any(
                (self.E[k]['a'] == i and self.E[k]['ga'] >= self.E[k]['T'] - 0.01) or
                (self.E[k]['b'] == i and self.E[k]['gb'] >= self.E[k]['T'] - 0.01) or
                (self.E[k]['frm'] == i and self.E[k]['state'] != 'off') for k in self.adj[i]))
            was = nd['x'] > 0
            nd['x'] = min(10.0, max(nd['x'], 0.0) + dt) if on else max(-1.0, nd['x'] - dt * 2)
            if was != (nd['x'] > 0):
                self._event('node on' if nd['x'] > 0 else 'node off', i)
            nd['hit'] = max(0.0, nd['hit'] - dt * 0.5)
        if self.wither:                            # P7: no new links or visitors while dying back;
            if all(e['state'] == 'off' for e in self.E):   # floor empty -> next network
                self.wither = False
                self._event('wither done', '')
                run("op(%r).NextNetwork()" % self.ownerComp.path, delayFrames=1)
            self.expT = self.idleT = 1.0
        if self.relQ:                              # releases after the minimum hold
            due = [q for q in self.relQ if q[0] <= self.T]
            self.relQ = [q for q in self.relQ if q[0] > self.T]
            for _, node in due:
                if node not in self.heldN:         # touched again meanwhile: keep reaching
                    self._release(node)
        if self.form:                              # Connect: links whose turn has come start growing
            due = [f for f in self.form if f[0] <= self.T]
            self.form = [f for f in self.form if f[0] > self.T]
            for _, k, frm, cap, owner in due:
                self._startForm(k, frm, cap, owner)
        for c in list(self.conns):                 # a formed route lights up
            if all(self.E[k]['state'] == 'on' for k in c['links']):
                self.conns.remove(c)
                self._event('connected', '%d-%d' % (c['a'], c['b']))
                self._signal('path', c['a'], c['b'], 1.0)
            elif self.T - c['t0'] > 60:
                self.conns.remove(c)
        live = sum(1 for e in self.E if e['state'] in ('on', 'grow'))
        self.expT -= dt
        if self.expT <= 0:
            self.expT = (0.5 if live < len(self.nodes) * 1.1 else rr(1.5, 3)) / max(0.05, float(p.Explore.eval()))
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
        if self.pend is not None and self.T - self.fadeT >= self.FADE:
            self._applySignal(self.pend)
        rs = dt * rate * self._touchSpeed()        # reach fronts move toward their targets
        for e in self.E:
            if 'rta' in e and self.T >= e.get('rst', 0.0):
                for cur, tgt in (('ra', 'rta'), ('rb', 'rtb')):
                    c, t = e.get(cur, 0.0), e[tgt]
                    if c != t:
                        e[cur] = min(t, c + rs) if c < t else max(t, c - rs * 1.5)
                if e['state'] == 'shrink':         # 3 Dec: retract with the link (was cut in one frame)
                    e['rta'] = e['rtb'] = 0.0
                elif e['state'] == 'off':
                    e['ra'] = e['rb'] = e['rta'] = e['rtb'] = 0.0
        kw = 1.0 - math.exp(-dt / 0.35)            # shown strength follows w over ~.35 s (no pops)
        for e in self.E:
            e['wd'] += (e['w'] - e['wd']) * kw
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
        for name in ('script_edge_state', 'script_edge_signal', 'script_node_state', 'script_edge_reach'):
            s = self.ownerComp.op(name)
            if s is not None:
                s.cook(force=True)

    def Connect(self, a, b):
        k = self.kl.get((min(a, b), max(a, b)))
        if k is not None:                          # keystone link: straight between the stones
            e = self.E[k]
            self.form = [f for f in self.form if f[1] != k]
            if e['state'] != 'on':
                self._ksGrow(k, a, None, None, both=True)
            e['w'] = max(e['w'], 0.6)
            e.pop('rch', None)
            self.conns = [c for c in self.conns if c['links'] != [k]]
            self.conns.append(dict(a=a, b=b, links=[k], t0=self.T))
            self._event('connect', '%d-%d (keystone link %d)' % (a, b, k))
            return True
        return self._connectRoute(a, b)

    def _ksGrow(self, k, frm, cap, owner, both=False):
        """Grow keystone link k from stone frm (cap = up to how far from frm; both = from both
        stones at once, Connect). A dying / shrinking link turns around from what is visible."""
        e = self.E[k]
        st = e['state']
        if st == 'off':
            e.update(state='grow', frm=frm, ga=0.0, gb=0.0, h=0.0)
        elif st == 'die':
            T, df = e['T'], e['df']
            if e['frm'] == e['a']:
                e.update(state='grow', frm=e['b'], ga=0.0, gb=max(0.0, T - df), df=0.0)
            else:
                e.update(state='grow', frm=e['a'], gb=0.0, ga=max(0.0, T - df), df=0.0)
        elif st in ('shrink', 'grow'):
            e.update(state='grow', h=max(e['h'], 0.0))
        if not both:
            e.pop('mid', None)
            if st != 'die':
                e['frm'] = frm
        if both:
            e['both'] = True
            e.pop('cap', None)
        elif cap is not None:
            e['cap'] = cap
        if owner is not None:
            e['rch'] = owner
        e['spd'] = self._touchSpeed()
        e['w'] = max(e['w'], 0.35)

    def _connectRoute(self, a, b):
        """Halim, 29 Nov: two stones touched together FORM a network between them (the study only
        lit a route that already existed). A route over every link of the baked network, grown or
        not (grown links count .6 of their length, so existing paths are reused); its links grow one
        after the other from both stones toward the middle (Speed), start at strength .6 (3 branches),
        dying / shrinking links turn around and grow back, grown links are reinforced. When the whole
        route has grown, the route signal runs along it (gain 1, +.35 -> up to 5 branches)."""
        d, pv = self._dijk(a, lambda e: e['T'] * (0.6 if e['state'] == 'on' else 1.0), every=True)
        if not math.isfinite(d[b]):
            return False
        v, chain = b, []
        while v != a:
            k = pv[v]
            e = self.E[k]
            u = e['b'] if e['a'] == v else e['a']
            chain.append((k, u, v))                # u = the end toward a, v = the end toward b
            v = u
        chain.reverse()
        rate = max(0.05, float(self.ownerComp.par.Speed.eval())) * self._touchSpeed()
        mine = {k for k, _, _ in chain}
        self.form = [f for f in self.form if f[1] not in mine]   # the route takes over reach links
        n = len(chain)
        half = (n + 1) // 2
        t = 0.0
        for k, u, v in chain[:half]:               # from stone a toward the middle
            self.form.append((self.T + t, k, u, None, None))
            self.E[k]['q'] = True
            t += self.E[k]['T'] / rate
        t = 0.0
        for k, u, v in reversed(chain[half:]):     # from stone b toward the middle
            self.form.append((self.T + t, k, v, None, None))
            self.E[k]['q'] = True
            t += self.E[k]['T'] / rate
        self.conns.append(dict(a=a, b=b, links=[k for k, _, _ in chain], t0=self.T))
        self._event('connect', '%d-%d (%d links)' % (a, b, n))
        return True

    def _startForm(self, k, frm, cap=None, owner=None):
        """Start growing link k from node frm (Connect: cap None, owner None; Reach: cap = how far
        to grow, owner = the touched stone). A Connect takes over a reaching link: no cap, no owner."""
        e = self.E[k]
        e.pop('q', None)
        e.pop('mid', None)
        st = e['state']
        if owner is None:
            e.pop('cap', None)
            e.pop('rch', None)
        else:
            if st == 'on' or (st == 'grow' and e.get('rch') is None):
                return                             # already there / growing for another reason
            e['rch'] = owner
            e['cap'] = cap
        if st == 'off':
            e.update(state='grow', frm=frm, ga=0.0, gb=0.0, h=0.0)
        elif st == 'die':                          # keep what is still visible, grow it back
            T, df = e['T'], e['df']
            if e['frm'] == e['a']:                 # died from a: s > df visible = grown from b
                e.update(state='grow', frm=e['b'], ga=0.0, gb=max(0.0, T - df), df=0.0)
            else:
                e.update(state='grow', frm=e['a'], gb=0.0, ga=max(0.0, T - df), df=0.0)
        elif st == 'shrink':
            e.update(state='grow', frm=e['a'] if e['ga'] >= e['gb'] else e['b'], h=max(e['h'], 0.0))
        e['w'] = max(e['w'], 0.6 if owner is None else 0.35)
        if e['state'] == 'grow':
            e['spd'] = self._touchSpeed()
        if e['state'] == 'on':
            e['age'] = 0.0

    def _touchSpeed(self):
        p = getattr(self.ownerComp.par, 'Touchspeed', None)
        return max(0.1, float(p.eval())) if p is not None else 1.0

    def Reach(self, a):
        if self.kl:                                # keystone links: halfway straight to every stone
            n = 0
            for b in self.ks:
                k = self.kl.get((min(a, b), max(a, b)))
                if b == a or k is None:
                    continue
                e = self.E[k]
                half = 0.5 * e['T']
                if e['state'] == 'on':             # already there: new branches along it
                    key = 'rta' if a == e['a'] else 'rtb'
                    e[key] = max(e.get(key, 0.0), half)
                    e['rst'] = self.T
                    e['rown'] = a
                elif e['state'] == 'grow' and e.get('both'):
                    continue                       # already connecting
                else:
                    self._ksGrow(k, a, half, a)
                n += 1
            self._event('reach', '%d (%d keystone links)' % (a, n))
            return
        self._reachRoute(a)

    def _reachRoute(self, a):
        """Halim, 29 Nov: ONE stone touched (nobody else touching) -> branches grow from it
        halfway toward every other keystone (along a route over every link, as Connect), one link
        after the other at Speed; the link with the halfway point grows only up to it and waits.
        Strength .35 (2-3 branches). They stay while the stone is held and shrink back on release.
        30 Nov: on links of the route that already exist, new branches (strands 1-4) grow out along
        them from the stone's side (reach fronts ra / rb, texture edge_reach), up to the halfway
        point; missing links grow; all one after the other at Touch Speed x Speed, starting at once."""
        rate = max(0.05, float(self.ownerComp.par.Speed.eval())) * self._touchSpeed()
        d, pv = self._dijk(a, lambda e: e['T'] * (0.6 if e['state'] == 'on' else 1.0), every=True)
        taken = {f[1] for f in self.form}
        n = m = 0
        for b in self.ks:
            if b == a or not math.isfinite(d[b]):
                continue
            v, chain = b, []
            while v != a:
                k = pv[v]
                e = self.E[k]
                u = e['b'] if e['a'] == v else e['a']
                chain.append((k, u))
                v = u
            chain.reverse()
            half = 0.5 * sum(self.E[k]['T'] for k, _ in chain)
            cum = 0.0                              # route length so far
            wait = 0.0                             # growing time so far (grown links cost none)
            for k, u in chain:
                e = self.E[k]
                T = e['T']
                if e['state'] == 'on':             # already there: new branches grow along it
                    amt = T if cum + T <= half else max(0.0, half - cum)
                    key = 'rta' if u == e['a'] else 'rtb'
                    if amt > e.get(key, 0.0):
                        e[key] = amt
                        e['rst'] = min(e.get('rst', 1e9), self.T + wait / rate) if e.get('rown') == a else self.T + wait / rate
                        e['rown'] = a
                        m += 1
                    wait += amt
                elif k not in taken:
                    cap = None if cum + T <= half else max(0.0, half - cum)
                    self.form.append((self.T + wait / rate, k, u, cap, a))
                    e['q'] = True
                    taken.add(k)
                    n += 1
                    wait += T if cap is None else cap
                cum += T
                if cum >= half:
                    break
        self._event('reach', '%d (%d grow, %d along)' % (a, n, m))

    def Release(self, node):
        """The stone is let go: its reaching branches (not taken over by a Connect) shrink back,
        but not before Reach Hold s after the touch (a quick tap still shows its reach)."""
        self.heldN.discard(node)
        hold = float(getattr(self.ownerComp.par, 'Reachhold', None).eval()) if hasattr(self.ownerComp.par, 'Reachhold') else 0.0
        due = self.touchT.get(node, -1e9) + hold
        if self.T < due:
            self.relQ.append((due, node))
            return
        self._release(node)

    def _release(self, node):
        self.form = [f for f in self.form if f[4] != node]
        n = 0
        for e in self.E:
            if e.get('rown') == node:              # reach branches along existing links retract
                e['rta'] = e['rtb'] = 0.0
                e['rst'] = 0.0
                e.pop('rown', None)
            if e.get('rch') == node:
                e.pop('rch', None)
                e.pop('cap', None)
                e.pop('q', None)
                e.pop('spd', None)
                if e['state'] in ('grow', 'on'):
                    e['state'] = 'shrink'
                    n += 1
        self._event('release', '%d (%d links)' % (node, n))

    def ReleaseKeystone(self, k):
        if 0 <= k < len(self.ksOrder):
            self.Release(self.ksOrder[k])

    def Regrow(self):
        """P7: every growing or living link dies back from its root (the normal die-back); when
        nothing is left, the next network of the bank loads and grows from the keystones."""
        self.wither = True
        for e in self.E:
            e['rta'] = e['rtb'] = 0.0
            e.pop('rown', None)
            if e['state'] in ('on', 'grow'):
                e['state'] = 'die'
                e['df'] = 0.0
                e['wk'] = True                     # died for the regrow (a touch revives it)
        self._event('wither', '')

    def _event(self, what, detail):
        self.Events.append((round(self.T, 3), what, detail))
        del self.Events[:-200]

    def Touch(self, node):
        """A touch on keystone NODE: flash; if other stones are held right now, a network forms
        between them (Connect); else a ripple (flood) and branches grow halfway toward every other
        stone (Reach). Halim, 29 Nov (replaces the study's 5 s route rule)."""
        if not (0 <= node < len(self.nodes)):
            return
        self.nodes[node]['hit'] = 1.0
        if self.wither:                            # someone is here: keep this network, regrow later
            self.wither = False
            n = 0
            for e in self.E:                       # 30 Nov: links dying for the regrow grow back
                if e.pop('wk', None) and e['state'] == 'die':
                    T, df = e['T'], e['df']
                    if e['frm'] == e['a']:
                        e.update(state='grow', frm=e['b'], ga=0.0, gb=max(0.0, T - df), df=0.0)
                    else:
                        e.update(state='grow', frm=e['a'], gb=0.0, ga=max(0.0, T - df), df=0.0)
                    n += 1
            self._event('wither cancelled', '%d (%d links grow back)' % (node, n))
        t = self.ownerComp.op('timer_regrow')       # 30 Nov: a touch restarts the idle count
        if t is not None:
            t.par.initialize.pulse()
            run("op(%r).par.start.pulse()" % t.path, delayFrames=10)
        self.idleT = max(self.idleT, float(self.ownerComp.par.Touchhold.eval()))
        others = [k for k in self.heldN if k != node]
        self.heldN.add(node)
        self.touchT[node] = self.T
        self.relQ = [q for q in self.relQ if q[1] != node]
        if others:                                 # several stones held: a network between them
            for k in others:
                self.Connect(k, node)
            return
        self._signal('flood', node, 0, 1.0)        # one stone: ripple + halfway to every other stone
        self.Reach(node)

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
        for i in self.touched - now:
            self.ReleaseKeystone(i)
        self.touched = now

    # ------------------------------------------------------------ outputs

    def _writeSignal(self):
        t = self.ownerComp.op('table_signal')
        if t is None:
            return
        st2 = self.T - self.sig['t0'] if self.sig else -1
        fade = min(1.0, st2 / 0.2) if st2 >= 0 else 0.0
        if self.pend is not None:
            fade *= max(0.0, 1.0 - (self.T - self.fadeT) / self.FADE)
        vals = [st2 * 1.6, st2 * 1.6 - 1.8, st2 * 1.6 - 3.6, math.exp(-st2 * 0.07) * self.sig['gain'] * fade] if st2 >= 0 else [0, 0, 0, 0]
        vals.append(self.T)                        # 30 Nov: the clock for the keystone strands' loop
        if t.numRows != 2 or t.numCols != 5:
            t.clear()
            t.appendRow(['f0', 'f1', 'f2', 'amp', 't'])
            t.appendRow(vals)
        else:
            for c, v in enumerate(vals):
                t[1, c] = round(v, 4)

    def OnCookState(self, scriptOp):
        name = scriptOp.name[len('script_'):]
        if name == 'node_state':
            rows = [(nd['x'], 1.0 if i in self.ks else 0.0, nd['hit'], nd['G']) for i, nd in enumerate(self.nodes)]
        elif name == 'edge_state':
            rows = [(e['ga'], e['gb'], e['wd'], e['h']) for e in self.E]
        elif name == 'edge_reach':                 # reach fronts from end a / b (birth units)
            rows = [(e.get('ra', 0.0), e.get('rb', 0.0), 1.0 if e.get('ks') else 0.0, 0.0) for e in self.E]
        else:
            rows = [(e['Ga'], e['Gb'], e['T'],
                     ((1 if e['frm'] == e['a'] else -1) * (e['df'] + 0.001)) if e['state'] == 'die' else 0.0) for e in self.E]
        if not rows:
            rows = [(0, 0, 0, 0)]
        scriptOp.copyNumpyArray(np.asarray(rows, np.float32).reshape(1, -1, 4))
