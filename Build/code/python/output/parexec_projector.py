"""parexec_projector - /output/parexec_projector

Three projector windows, each with its own page on the output COMP:
  Overhead        main canvas, straight down, no mapping       -> projector_canvas
  Zone projector  interaction zone, its own overhead projector  -> projector_zone
                  (11 Dec 2026: one projector component, projector_canvas, and projector_zone is a clone of it,
                  so both run the same logic; only Image / Display / Screen / Grid / Title differ)
  Model     (10 Dec, jury scale model) canvas + zone joined into one image for one projector
            straight above the model, with rotate / flip / alignment grid / corner pin -> window_model
Open on Display opens that projector's window (borderless, filling its Display, no cursor,
always on top; Esc closes it); Close closes it. The zone projector replaced the angled one (removed 11 Dec 2026).
"""

WINDOWS = {
    'Ovopen': ('projector_canvas/window_projector', 'winopen'),
    'Ovclose': ('projector_canvas/window_projector', 'winclose'),
    'Zoopen': ('projector_zone/window_projector', 'winopen'),
    'Zoclose': ('projector_zone/window_projector', 'winclose'),
    'Modelopen': ('window_model', 'winopen'),
    'Modelclose': ('window_model', 'winclose'),
}


def onPulse(par):
    target = WINDOWS.get(par.name)
    if target:
        getattr(op(target[0]).par, target[1]).pulse()
    return
