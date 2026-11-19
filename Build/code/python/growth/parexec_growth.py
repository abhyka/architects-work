"""parexec_growth.py - /growth/parexec_growth (parameterexecuteDAT)

Rebuilds the network when a setting that shapes it from the start changes,
and on the Reset button. Live settings (Speed, Core Size, Edge Reach, Explorers)
need no rebuild; GrowthExt picks them up every tick.
"""

REBUILD = ('Mode', 'Seed', 'Maxnodes', 'Canvasw', 'Canvash')


def onValueChange(par, prev):
    if par.name in REBUILD:
        parent.Growth.Reset()
    return


def onPulse(par):
    if par.name == 'Reset':
        parent.Growth.Reset()
    elif par.name == 'Capturebg':
        # Webcam mode: grab the current camera frame as the "empty room".
        # null_bg is a locked null; unlock it for a few frames so it takes a new image.
        bg = parent.Growth.op('null_bg')
        if bg is not None:
            bg.lock = False
            run("op.Growth.op('null_bg').lock = True", delayFrames=3)
    return
