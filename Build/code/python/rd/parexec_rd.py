"""parexec_rd.py - /rd/parexec_rd (parameterexecuteDAT)

Reset on the rd COMP: wipe the reaction-diffusion back to empty (all food, no B).
The pattern then re-seeds itself wherever the growth network lets it live.
"""


def onPulse(par):
    if par.name == 'Reset':
        me.parent().op('feedback_rd').par.resetpulse.pulse()
    return
