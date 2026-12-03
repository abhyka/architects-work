"""parexec_projector - /output/parexec_projector

Two projectors, each with its own page on the output COMP (3 Dec 2026):
  Overhead  main canvas, straight down, no mapping   -> window_overhead
  Angled    interaction zone, needs a corner pin      -> window_angled
Open on Display opens that projector's window (borderless, filling its Display, no cursor,
always on top; Esc closes it); Close closes it.
"""

WINDOWS = {
    'Ovopen': ('window_overhead', 'winopen'),
    'Ovclose': ('window_overhead', 'winclose'),
    'Angopen': ('window_angled', 'winopen'),
    'Angclose': ('window_angled', 'winclose'),
}


def onPulse(par):
    target = WINDOWS.get(par.name)
    if target:
        getattr(op(target[0]).par, target[1]).pulse()
    return
