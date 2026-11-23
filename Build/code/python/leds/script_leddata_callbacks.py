"""script_leddata_callbacks.py - /leds/script_leddata_callbacks (Script TOP)

Hands the LED data image (positions as canvas uv + touch pulse) to the sampling shader.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Leds.OnCook(scriptOp)
    except td.tdError:
        # the extension is re-initializing (project load / code edit); next tick cooks again
        pass
    return
