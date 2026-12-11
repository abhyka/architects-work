"""parexec_controls.py - /controls/parexec_controls (parameterexecuteDAT)

The control panel (op.Controls): every value / toggle / menu is BOUND to the real parameter in
its COMP (edit either, both change; the value is stored in the original). Pulses can't be bound,
so they are forwarded here: table_pulses lists control -> "<comp path> <par name>".
"""


def onPulse(par):
    row = op('table_pulses').row(par.name)
    if row:
        path, name = row[1].val.split(' ')
        getattr(op(path).par, name).pulse()
    return


# Dummy Run (3 Dec, Halim: "a dummy run on the whole project"): simulated visitors and keystone
# touches drive everything (states, main canvas, feet projection). On: tracking Source -> stub
# (walkers come in, wander, leave), touch Random on; how many walkers and touches per phase come
# from table_dummy through timer_dummy -> null_dummy (tracking Walkers / touch Randomrate read it).
# Off: the real inputs come back as they were (stored on this COMP).
# Visitors Only (10 Dec, jury scale model): Dummy Run simulates the visitors but leaves touch
# Random off, so the keystones are touched for real (boards, keyboard 1-4).

def onValueChange(par, prev):
    if par.name == 'Dummyvisitorsonly':
        if parent().par.Dummy.eval():
            op.Touch.par.Random = not par.eval()
        return
    if par.name != 'Dummy':
        return
    tr, to, me = op.Tracking, op.Touch, parent()
    tm = me.op('timer_dummy')
    if par.eval():
        me.store('dummy_prev', dict(source=tr.par.Source.eval(), random=to.par.Random.eval()))
        tr.par.Source = 'stub'
        to.par.Random = not me.par.Dummyvisitorsonly.eval()
        tm.par.initialize.pulse()
        run("op(%r).par.start.pulse()" % tm.path, delayFrames=2)
    else:
        prevs = me.fetch('dummy_prev', dict(source='depth', random=False))
        tr.par.Source = prevs['source']
        to.par.Random = prevs['random']
        tm.par.initialize.pulse()
    return
