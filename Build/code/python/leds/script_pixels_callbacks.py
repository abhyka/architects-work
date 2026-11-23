"""script_pixels_callbacks.py - /leds/script_pixels_callbacks (Script CHOP)

LED colours as CHOP channels r, g, b, one sample per LED in led_map order.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Leds.OnCookPixels(scriptOp)
    except td.tdError:
        pass
    return
