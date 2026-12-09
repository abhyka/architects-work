"""execute_rec - keeps the recorders (moviefileout_loop = main canvas, moviefileout_zone = interaction
zone) cooking while Record is on (a TOP with nothing downstream only cooks when something views it, so
nothing would be written)."""


def onFrameStart(frame):
    for n in ('moviefileout_loop', 'moviefileout_zone'):
        m = op(n)
        if m is not None and m.par.record.eval():
            m.cook(force=True)
    return
