"""parexec_state.py - /state/parexec_state (parameterexecuteDAT)

Reset puts the state machine back to idle.
"""


def onPulse(par):
    if par.name == 'Reset':
        parent.State.Reset()
    return
