"""
Parameter Execute DAT for the venue COMP (13 Dec 2026): forwards the walkthrough pulses on the venue's
Venue page to timer_walk (pulses cannot be bound like the other parameters).
"""

PULSES = {
	'Walkstart': 'start',          # back to the first stop and play
	'Walkprev': 'gotoprevseg',     # previous move
	'Walknext': 'gotonextseg',     # next move
}


def onPulse(par):
	target = PULSES.get(par.name)
	if target:
		getattr(par.owner.op('timer_walk').par, target).pulse()
	return
