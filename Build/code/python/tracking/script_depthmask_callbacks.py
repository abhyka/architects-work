"""script_depthmask_callbacks.py - /tracking/script_depthmask_callbacks (Script TOP)

Debug view of the Kinect depth source: which cells count as a person, and blob centres.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Tracking.OnCookDepthMask(scriptOp)
    except td.tdError:
        pass
    return
