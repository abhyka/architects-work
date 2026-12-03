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
