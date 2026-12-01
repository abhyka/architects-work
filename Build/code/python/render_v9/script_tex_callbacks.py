"""script_tex_callbacks.py - /render_v9/script_<name> (Script TOPs, one per v9 data texture)

Uploads one array of the loaded v9 network (V9Ext.OnCookTex). They only cook when a network is
loaded, so no per-frame cost.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.RenderV9.OnCookTex(scriptOp)
    except td.tdError:              # the extension is still starting; V9Ext cooks us right after
        pass
    return
