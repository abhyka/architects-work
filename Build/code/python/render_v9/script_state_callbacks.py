"""script_state_callbacks.py - /render_v9/script_edge_state, _edge_signal, _node_state (Script TOPs)

Upload the v9 state (V9StateExt.OnCookState). V9StateExt.Tick cooks them every frame.
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.RenderV9.OnCookState(scriptOp)
    except td.tdError:              # the extension is still starting
        pass
    return
