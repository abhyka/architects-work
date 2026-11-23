"""parexec_leds.py - /leds/parexec_leds (parameterexecuteDAT)

Signal Now starts a dark signal on the corridor right away.
Rebuild re-reads the venue and rebuilds the LED map (it also rebuilds by itself when
the venue or the layout pars change).
"""


def onPulse(par):
    if par.name == 'Rebuild':
        parent.Leds.Rebuild()
    elif par.name == 'Signalnow':
        parent.Leds.SignalNow()
    return
