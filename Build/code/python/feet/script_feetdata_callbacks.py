"""script_feetdata_callbacks.py - /feet/script_feetdata_callbacks (Script TOP)

Hands the per-person data image from FeetExt to the texture the feet shader reads.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Feet.OnCook(scriptOp)
    except td.tdError:
        # the extension is re-initializing (project load / code edit); next tick cooks again
        pass
    return
