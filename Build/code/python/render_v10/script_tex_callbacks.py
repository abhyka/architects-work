"""script_tex_callbacks.py - /render_v10/script_<name> (Script TOPs, one per v10 data texture)

Uploads one array of the loaded network (V10Ext.OnCookTex). They only cook when a network is
loaded, so no per-frame cost.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.RenderV10.OnCookTex(scriptOp)
    except td.tdError:              # the extension is still starting; V10Ext cooks us right after
        pass
    return
