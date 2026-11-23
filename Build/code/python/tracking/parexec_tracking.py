"""parexec_tracking.py - /tracking/parexec_tracking (parameterexecuteDAT)

Reset: clear all people. Capture Background: grab the current camera frame as the
empty floor for the Blob Track background subtraction (null_bg is a locked null;
unlock it for a few frames so it takes a new image). Switching Source clears people
so ids from the old source don't linger.
"""


def onValueChange(par, prev):
    if par.name == 'Source':
        parent.Tracking.Reset()
    return


def onPulse(par):
    if par.name == 'Reset':
        parent.Tracking.Reset()
    elif par.name == 'Capturebg':
        bg = parent.Tracking.op('null_bg')
        if bg is not None:
            bg.lock = False
            run("op.Tracking.op('null_bg').lock = True", delayFrames=3)
    return
