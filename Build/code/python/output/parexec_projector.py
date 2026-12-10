"""parexec_projector - /output/parexec_projector

Two projectors, each with its own page on the output COMP (3 Dec 2026):
  Overhead  main canvas, straight down, no mapping   -> window_overhead
  Angled    interaction zone, needs a corner pin      -> window_angled
  Model     (10 Dec, jury scale model) canvas + zone joined into one image for one projector
            straight above the model, with rotate / flip / alignment grid / corner pin -> window_model
Open on Display opens that projector's window (borderless, filling its Display, no cursor,
always on top; Esc closes it); Close closes it.
"""

WINDOWS = {
    'Ovopen': ('window_overhead', 'winopen'),
    'Ovclose': ('window_overhead', 'winclose'),
    'Angopen': ('window_angled', 'winopen'),
    'Angclose': ('window_angled', 'winclose'),
    'Modelopen': ('window_model', 'winopen'),
    'Modelclose': ('window_model', 'winclose'),
}


def onPulse(par):
    target = WINDOWS.get(par.name)
    if target:
        getattr(op(target[0]).par, target[1]).pulse()
    return
