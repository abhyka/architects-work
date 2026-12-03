"""parexec_v9.py - /render_v9/parexec_v9 (parameterexecuteDAT)

Load (pulse) or a new Network file loads that network into the data textures; Reset (pulse)
restarts the v9 state (everything off, keystones alive); Regrow (pulse) lets the network die back
and loads the next one of the bank; Bake (pulse) bakes the bank's networks on this Mac.
"""


def onPulse(par):
    if par.name == 'Load':
        parent.RenderV9.Load()
    elif par.name == 'Regrow':
        parent.RenderV9.Regrow()
    elif par.name == 'Reset':
        parent.RenderV9.Reset()
    elif par.name == 'Bake':
        parent.RenderV9.Bake()
    return


def onValueChange(par, prev):
    if par.name == 'Network':
        parent.RenderV9.Load()
    return
