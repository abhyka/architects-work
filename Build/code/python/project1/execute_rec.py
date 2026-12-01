"""execute_rec - keeps moviefileout_loop cooking while Record is on (a TOP with nothing
downstream only cooks when something views it, so nothing would be written)."""


def onFrameStart(frame):
    m = op('moviefileout_loop')
    if m is not None and m.par.record.eval():
        m.cook(force=True)
    return
