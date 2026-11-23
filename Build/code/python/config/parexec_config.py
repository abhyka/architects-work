"""parexec_config.py - /config/parexec_config (parameterexecuteDAT)

Reload the venue tables when Version changes or Reload is pressed.
"""


def onValueChange(par, prev):
    if par.name == 'Version':
        parent.Config.Reload()
    return


def onPulse(par):
    if par.name == 'Reload':
        parent.Config.Reload()
    return
