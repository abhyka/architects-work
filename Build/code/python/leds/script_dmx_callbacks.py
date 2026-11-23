"""script_dmx_callbacks.py - /leds/script_dmx_callbacks (Script CHOP)

Packs null_out_pixels into Art-Net universes for dmxout_artnet (one channel per universe).
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Leds.OnCookDmx(scriptOp)
    except td.tdError:
        pass
    return
