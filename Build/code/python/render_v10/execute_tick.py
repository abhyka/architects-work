"""execute_tick.py - /render_v10/execute_tick (executeDAT): steps the v10 state once per frame."""


def onFrameStart(frame):
    parent.RenderV10.Tick()
    return
