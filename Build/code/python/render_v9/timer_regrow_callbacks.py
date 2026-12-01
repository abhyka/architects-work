"""timer_regrow_callbacks - /render_v9/timer_regrow (Timer CHOP)

P7: after Regrow Every minutes of IDLE time (the timer only plays while op.State is idle and
Regrow Every > 0), the network dies back and the next one of the bank grows; then the timer
starts again. Time in other states does not count: the timer pauses and continues when the floor
is idle again. chopexec_regrow keeps the timer cooking.
"""


def onDone(timerOp, segment, interrupt):
    parent.RenderV9.Regrow()
    run("op(%r).par.start.pulse()" % timerOp.path, delayFrames=10)
    return
