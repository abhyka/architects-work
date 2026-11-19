"""parexec_sketch.py - /sketch_flow/parexec_sketch (parameterexecuteDAT)

Makes the Sketch page of sketch_flow the one place to drive the look test.
Algorithm, Play, Speed and Seed are BOUND to the growth COMP's parameters
(change either one, both follow). This DAT handles what binding can't:
  - Reset button: restart the growth AND clear the particles/trails
  - switching Algorithm or Seed: clear the trails so the old network doesn't linger
"""


def clearParticles():
    me.parent().op('feedback_trail').par.resetpulse.pulse()
    fb = me.parent().op('geo_particles/feedback_particles')
    fb.par.initializepulse.pulse()
    fb.par.startpulse.pulse()


def onValueChange(par, prev):
    if par.name in ('Algorithm', 'Seed'):
        clearParticles()
    return


def onPulse(par):
    if par.name == 'Reset':
        op.Growth.par.Reset.pulse()
        op.RD.par.Reset.pulse()
        clearParticles()
    elif par.name == 'Rdreset':
        op.RD.par.Reset.pulse()
    elif par.name == 'Flreset':
        op.Fluid.par.Reset.pulse()
    return
