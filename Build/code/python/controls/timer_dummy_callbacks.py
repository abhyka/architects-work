"""timer_dummy_callbacks.py - /controls/timer_dummy_callbacks (Timer CHOP callbacks)

Dummy Run (3 Dec): timer_dummy steps through table_dummy (one row per phase: empty -> arrive ->
touch -> leave, with its length in s, walkers and touches per minute). When the last phase is
done, the visit starts over, as long as Dummy Run is on.
"""


def onDone(timerOp, segment, interrupt):
    if op.Controls.par.Dummy.eval() and not interrupt:
        run("op(%r).par.start.pulse()" % timerOp.path, delayFrames=1)
    return
