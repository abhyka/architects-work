"""parexec_growth.py - /growth/parexec_growth (parameterexecuteDAT)

Rebuilds the network when a setting that shapes it from the start changes,
and on the Reset button. Live settings (Speed, Core Size, Edge Reach, Explorers)
need no rebuild; GrowthExt picks them up every tick.
"""

REBUILD = ('Seed', 'Maxnodes', 'Canvasw', 'Canvash')


def onValueChange(par, prev):
    if par.name in REBUILD:
        parent.Growth.Reset()
    return


def onPulse(par):
    if par.name == 'Reset':
        parent.Growth.Reset()
    return
