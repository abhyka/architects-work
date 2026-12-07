"""script_state_callbacks.py - /render_v10/script_<name> (Script CHOPs: lights, rips, stones, pairs, globals)

The per-frame state from V10Ext (OnCookState), one sample per array element of the GLSL MATs'
Arrays page. V10Ext.Tick cooks them once per frame.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.RenderV10.OnCookState(scriptOp)
    except td.tdError:
        pass
    return
