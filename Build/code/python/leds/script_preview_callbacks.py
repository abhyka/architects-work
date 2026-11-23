"""script_preview_callbacks.py - /leds/script_preview_callbacks (Script TOP)

Top-down preview: every LED as a dot in its current colour.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Leds.OnCookPreview(scriptOp)
    except td.tdError:
        pass
    return
