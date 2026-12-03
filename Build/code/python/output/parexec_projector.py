"""parexec_projector - /output/parexec_projector

Projector page of the output COMP: Open on Display opens window_projector (borderless, filling
display Display, no cursor, always on top; Esc closes it); Close closes it.
"""


def onPulse(par):
    w = op('window_projector')
    if par.name == 'Projopen':
        w.par.winopen.pulse()
    elif par.name == 'Projclose':
        w.par.winclose.pulse()
    return
