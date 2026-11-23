"""StateExt.py - /state/StateExt (extension on the state COMP, op.State)

Experience states: the installation's mood, read by visuals and LEDs. ALL rules live
here. Inputs: people (op.Tracking), touches (op.Touch), connections (op.Network).

Checked in this order every frame; the first that fits is the candidate:
  network      at least one keystone PAIR has joined (strength >= Join Level)
  interacting  at least one keystone is touched (no pair joined yet)
  leaving      nobody touching, but connections are still shrinking back
               - or everything just went quiet, for Idle Delay seconds
  approaching  people in the tracked area, nobody touching
  idle         nobody there, no touches, no connections

A candidate must stay the same for Debounce seconds before the state changes, so it
doesn't flicker when a hand lifts for a moment or a person drops out of tracking.

Output (docs/contracts.md): null_out_state  key, value
  state, index (0 idle .. 4 leaving), previous, since (s in this state),
  people, touched, connections

Promoted: Tick() (every frame), State, Reset().
"""

STATES = ['idle', 'approaching', 'interacting', 'network', 'leaving']


class StateExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.Reset()

    # ------------------------------------------------------------ promoted

    def Reset(self):
        self.state = 'idle'
        self.previous = 'idle'
        self.since = 0.0
        self.candidate = 'idle'
        self.cand_time = 0.0
        self.quiet_time = 999.0          # seconds since anything happened (people/touch/connection)
        self.counts = (0, 0, 0)
        self._write()

    @property
    def State(self):
        return self.state

    def Tick(self):
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        join = float(p.Joinlevel.eval())
        idle_delay = float(p.Idledelay.eval())
        debounce = float(p.Debounce.eval())

        people = max(op.Tracking.op('null_out_people').numRows - 1, 0)
        touched = sum(1 for r in op.Touch.op('null_out_touch').rows()[1:] if r[1].val == '1')
        conns = op.Network.op('null_out_connections').rows()[1:]
        n_conn = len(conns)
        joined = any(r[2].val == 'pair' and float(r[3].val) >= join for r in conns)
        self.counts = (people, touched, n_conn)

        busy = people > 0 or touched > 0 or n_conn > 0
        self.quiet_time = 0.0 if busy else self.quiet_time + dt

        if joined:
            cand = 'network'
        elif touched > 0:
            cand = 'interacting'
        elif n_conn > 0:
            cand = 'leaving'
        elif people > 0:
            cand = 'approaching'
        elif self.state != 'idle' and self.quiet_time < idle_delay:
            cand = 'leaving'
        else:
            cand = 'idle'

        # debounce: the candidate has to hold for a moment before it becomes the state
        if cand != self.candidate:
            self.candidate, self.cand_time = cand, 0.0
        else:
            self.cand_time += dt
        if cand != self.state and self.cand_time >= debounce:
            self.previous, self.state, self.since = self.state, cand, 0.0
        else:
            self.since += dt
        self._write()

    # ------------------------------------------------------------ output

    def _write(self):
        t = self.ownerComp.op('table_state')
        if t is None:
            return
        people, touched, n_conn = self.counts
        t.clear()
        t.appendRow(['key', 'value'])
        for k, v in (('state', self.state), ('index', STATES.index(self.state)), ('previous', self.previous),
                     ('since', round(self.since, 2)), ('people', people), ('touched', touched),
                     ('connections', n_conn)):
            t.appendRow([k, v])
