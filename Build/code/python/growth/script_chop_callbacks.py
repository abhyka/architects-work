"""script_chop_callbacks.py - /growth/script_clock + script_strands (Script CHOPs)

Write the clock (one sample) and the strand clocks (one sample per keystone pair strand)
from ClockExt. ClockExt.Tick cooks them once per frame.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Growth.OnCookChop(scriptOp)
    except td.tdError:
        pass
    return
