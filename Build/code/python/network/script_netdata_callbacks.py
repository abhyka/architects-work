"""script_netdata_callbacks.py - /network/script_netdata_callbacks (Script TOP)

Hands the keystone / connection data image from NetworkExt to the network shader.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Network.OnCook(scriptOp)
    except td.tdError:
        # the extension is re-initializing (project load / code edit); next tick cooks again
        pass
    return
