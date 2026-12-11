"""script_state_callbacks.py - /render_v10/script_<name> (Script CHOPs: lights, rips, stones, pairs, globals)

The per-frame state from V10Ext (OnCookState), one sample per array element of the GLSL MATs'
Arrays page. V10Ext.Tick cooks them once per frame.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    # The extension can be missing for a moment (file opened, V10Ext reloaded); then skip this
    # cook (V10Ext cooks us again once it is ready). getattr only covers 'not there yet', so a
    # real error inside OnCookState still shows. (11 Dec 2026: the old except td.tdError never
    # caught TouchDesigner's tdAttributeError, so a stale error stayed on this DAT.)
    fn = getattr(parent.RenderV10, 'OnCookState', None)
    if fn is not None:
        fn(scriptOp)
    return
