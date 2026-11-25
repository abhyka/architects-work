"""script_tex_callbacks.py - /growth/script_<name> (Script TOPs, one per network texture)

Uploads one array of the loaded network as a float texture (GrowthExt.OnCookTex). They only
cook when a network is loaded, so no per-frame cost.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Growth.OnCookTex(scriptOp)
    except td.tdError:
        pass
    return
