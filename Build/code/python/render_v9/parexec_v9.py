"""parexec_v9.py - /render_v9/parexec_v9 (parameterexecuteDAT)

Load (pulse) or a new Network file loads that network into the data textures; Reset (pulse)
restarts the v9 state (everything off, keystones alive).
"""


def onPulse(par):
    if par.name == 'Load':
        parent.RenderV9.Load()
    elif par.name == 'Reset':
        parent.RenderV9.Reset()
    return


def onValueChange(par, prev):
    if par.name == 'Network':
        parent.RenderV9.Load()
    return
