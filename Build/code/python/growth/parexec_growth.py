"""parexec_growth.py - /growth/parexec_growth (parameterexecuteDAT)

Load / Next / Bake buttons, and a new network when Seed or Venue changes.
"""


def onValueChange(par, prev):
    if par.name in ('Seed', 'Venue'):
        parent.Growth.Load()
    return


def onPulse(par):
    if par.name == 'Load':
        parent.Growth.Load()
    elif par.name == 'Next':
        parent.Growth.Next()
    elif par.name == 'Bake':
        if parent.Growth.BakeBank():
            parent.Growth.Load()
    return
