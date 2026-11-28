"""parexec_v9.py - /render_v9/parexec_v9 (parameterexecuteDAT)

Load (pulse) or a new Network file loads that network into the data textures.
"""


def onPulse(par):
    if par.name == 'Load':
        parent.RenderV9.Load()
    return


def onValueChange(par, prev):
    if par.name == 'Network':
        parent.RenderV9.Load()
    return
