"""parexec_projector - /output/parexec_projector

Three projector windows, each with its own page on the output COMP:
  Overhead        main canvas, straight down, no mapping       -> window_overhead
  Zone projector  interaction zone, its own overhead projector  -> window_zoneproj (11 Dec 2026)
  Model     (10 Dec, jury scale model) canvas + zone joined into one image for one projector
            straight above the model, with rotate / flip / alignment grid / corner pin -> window_model
Open on Display opens that projector's window (borderless, filling its Display, no cursor,
always on top; Esc closes it); Close closes it. The zone projector replaced the angled one (removed 11 Dec 2026).
"""

WINDOWS = {
    'Ovopen': ('window_overhead', 'winopen'),
    'Ovclose': ('window_overhead', 'winclose'),
    'Zoopen': ('window_zoneproj', 'winopen'),
    'Zoclose': ('window_zoneproj', 'winclose'),
    'Modelopen': ('window_model', 'winopen'),
    'Modelclose': ('window_model', 'winclose'),
}


def onPulse(par):
    target = WINDOWS.get(par.name)
    if target:
        getattr(op(target[0]).par, target[1]).pulse()
    return
