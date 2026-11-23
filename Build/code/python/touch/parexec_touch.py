"""parexec_touch.py - /touch/parexec_touch (parameterexecuteDAT)

Reset clears all touches (held times back to 0).
"""


def onPulse(par):
    if par.name == 'Reset':
        parent.Touch.Reset()
    return
