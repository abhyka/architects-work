"""parexec_config.py - /config/parexec_config (parameterexecuteDAT)

Reload the venue tables when Reload is pressed.
"""


def onPulse(par):
    if par.name == 'Reload':
        parent.Config.Reload()
    return
