"""parexec_projector.py - /output/projector/parexec_projector (parameterexecuteDAT)

The projector component (11 Dec 2026, Halim: "we just need to swap out what is projected").
One window for the jury's single projector straight above the scale model. Pars:
  Show         Canvas + zone (one image, null_out_joined) / Canvas only / Zone only
  Display      monitor index (-1 = the first external screen)
  Resolution   the projector's pixels; the image is fitted into it (black around)
  Rotate / Flip X / Flip Y, Corner Pin (4 corners), Brightness, Alignment Grid (with the
  canvas / zone seam when Show is Canvas + zone)
Open / Close (pulses) open and close the borderless window. A second projector later =
copy this component and pick another Show.
"""


def onPulse(par):
    w = parent().op('window_projector')
    if par.name == 'Open':
        w.par.winopen.pulse()
    elif par.name == 'Close':
        w.par.winclose.pulse()
    return
