"""parexec_network.py - /network/parexec_network (parameterexecuteDAT)

Reset clears all connections.
"""


def onPulse(par):
    if par.name == 'Reset':
        parent.Network.Reset()
    return
