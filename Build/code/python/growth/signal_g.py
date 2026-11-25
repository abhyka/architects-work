"""signal_g.py - signal distances for a baked network (port of the prototype's computeG).

A signal is a wave that starts at one or more hubs and runs along the grown network. For
it the renderer needs, for every line vertex and every dot, how far that point is from the
source along the network (in birth units, the same unit as growth): G. The prototype does
this on the CPU once per signal (dijkstra over the hubs, then a formula per vertex) and
uploads it; we do the same with numpy, vectorised.

  g = SignalG(arrays)              # arrays = the .npz dict (bake_bank.py)
  dS = g.hub_dist([hub])           # dijkstra from one hub (or several)
  G_lines, G_dots = g.compute(dS)  # (segments, 2) start / end, (dots,)

Check: a signal from the root hub gives G == birth everywhere (growth itself is a signal
from the root), see test().
"""

import heapq

import numpy as np

FAR = 1e4      # unreachable (the prototype's isFinite fallback)
NEVER = -1e4   # not part of any signal (prototype: -1e4)


class SignalG:

    def __init__(self, a):
        self.n_hubs = len(a['hubs'])
        self.edges = np.asarray(a['edges'], np.int64).reshape(-1, 2)
        self.edge_T = np.asarray(a['edge_T'], np.float64)
        self.adj = [[] for _ in range(self.n_hubs)]
        for (ea, eb), T in zip(self.edges, self.edge_T):
            self.adj[ea].append((int(eb), float(T)))
            self.adj[eb].append((int(ea), float(T)))
        # per vertex (2 per line segment): birth, and how to get G
        self.birth = np.stack([a['lines_a'][:, 3], a['lines_b'][:, 3]], axis=1).reshape(-1).astype(np.float64)
        self.v_edge = np.asarray(a['v_edge'], np.int64)        # link vertices (the first nE)
        self.v_s = np.asarray(a['v_s'], np.float64)
        self.v_an = np.asarray(a['v_an'], np.int64)            # every vertex: anchor or -1
        self.an_e = np.asarray(a['an_e'], np.int64)
        self.an_s = np.asarray(a['an_s'], np.float64)
        self.an_b = np.asarray(a['an_b'], np.float64)
        self.an_h = np.asarray(a['an_h'], np.int64)
        self.n_dots = len(a['dots_a'])

    def hub_dist(self, sources):
        """dijkstra over the hub graph from the source hubs (birth units along the links).
        sources: hub indices (start at 0) or a dict {hub: start distance} (a beat sprout
        reaches its hubs after T birth units, as the prototype's touchNet)."""
        d = [np.inf] * self.n_hubs
        q = []
        items = sources.items() if isinstance(sources, dict) else ((s, 0.0) for s in sources)
        for s, d0 in items:
            if d0 < d[s]:
                d[s] = float(d0)
                q.append((float(d0), s))
        heapq.heapify(q)
        while q:
            du, u = heapq.heappop(q)
            if du > d[u]:
                continue
            for v, w in self.adj[u]:
                if du + w < d[v]:
                    d[v] = du + w
                    heapq.heappush(q, (d[v], v))
        return np.where(np.isfinite(d), d, FAR)

    def compute(self, dS):
        dS = np.asarray(dS, np.float64)
        ea, eb = self.edges[:, 0], self.edges[:, 1]
        # anchors: hubs take the hub distance, link anchors the nearer end along the link
        e = np.maximum(self.an_e, 0)
        gA = np.where(self.an_h >= 0, dS[np.maximum(self.an_h, 0)],
                      np.minimum(dS[ea[e]] + self.an_s, dS[eb[e]] + self.edge_T[e] - self.an_s))
        nE = len(self.v_edge)
        G = np.full(len(self.birth), NEVER)
        ve = self.v_edge
        G[:nE] = np.minimum(dS[ea[ve]] + self.v_s, dS[eb[ve]] + self.edge_T[ve] - self.v_s)
        an = self.v_an[nE:]
        ok = an >= 0
        Gh = np.full(len(an), NEVER)
        Gh[ok] = gA[an[ok]] + (self.birth[nE:][ok] - self.an_b[an[ok]])
        G[nE:] = Gh
        GD = np.full(self.n_dots, NEVER)
        GD[:self.n_hubs] = dS
        return G.reshape(-1, 2), GD


def test(path):
    a = dict(np.load(path))
    g = SignalG(a)
    root = int(a['root'])
    G, GD = g.compute(g.hub_dist([root]))
    err = np.abs(G.reshape(-1) - g.birth).max()
    dots_err = np.abs(GD[:g.n_hubs] - (a['dots_a'][:g.n_hubs, 3] - 0.1)).max()
    return err, dots_err


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        print(p, 'max |G - birth| lines %.2e  hub dots %.2e' % test(p))
