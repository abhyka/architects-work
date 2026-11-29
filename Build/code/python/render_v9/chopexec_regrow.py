"""chopexec_regrow - keeps timer_regrow cooking every frame: a Timer CHOP only cooks when
something pulls it, and its onCycle callback (timer_regrow_callbacks) is what starts a regrow.
Watching timer_fraction does that; nothing to do here."""


def onValueChange(channel, sampleIndex, val, prev):
    return
