"""script_tex_callbacks.py - /render_v10/script_<name> (Script TOPs, one per v10 data texture)

Uploads one array of the loaded network (V10Ext.OnCookTex). They only cook when a network is
loaded, so no per-frame cost.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    # The extension can be missing for a moment (file opened, V10Ext reloaded); then skip this
    # cook (V10Ext cooks us again once it is ready). getattr only covers 'not there yet', so a
    # real error inside OnCookTex still shows. (11 Dec 2026: the old except td.tdError never
    # caught TouchDesigner's tdAttributeError, so a stale error stayed on this DAT.)
    fn = getattr(parent.RenderV10, 'OnCookTex', None)
    if fn is not None:
        fn(scriptOp)
    return
