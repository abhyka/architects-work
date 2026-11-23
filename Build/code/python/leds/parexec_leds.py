"""parexec_leds.py - /leds/parexec_leds (parameterexecuteDAT)

Rebuild re-reads the venue and rebuilds the LED map (it also rebuilds by itself when
the venue or the layout pars change).
"""


def onPulse(par):
    if par.name == 'Rebuild':
        parent.Leds.Rebuild()
    return
