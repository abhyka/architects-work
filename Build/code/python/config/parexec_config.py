"""parexec_config.py - /config/parexec_config (parameterexecuteDAT)

Reload: reload the venue tables. Placestones: open the keystone editor (container_stones) in its
own window, filled with the current positions (drag a stone; release saves + bakes).
"""


def onPulse(par):
    if par.name == 'Reload':
        parent.Config.Reload()
    elif par.name == 'Placestones':
        ed = parent.Config.op('container_stones')
        ed.op('chopexec_stones').module.Load()
        ed.openViewer(unique=True, borders=True)
    return
