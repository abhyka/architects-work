"""script_segments_callbacks.py - /growth/script_segments_callbacks

Callbacks for script_segments (scriptTOP): hands the segment array from GrowthExt
to the texture. The data itself lives on the extension (GrowthExt.segs).
"""


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    try:
        parent.Growth.OnCook(scriptOp)
    except td.tdError:
        # The extension is re-initializing (project load or a code edit) and can't be
        # used yet. Nothing to copy; the next growth step cooks this TOP again.
        pass
    return
