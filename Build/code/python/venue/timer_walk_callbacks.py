"""
Timer CHOP callbacks for venue/timer_walk (the walkthrough camera, 13 Dec 2026).

The walk itself is all nodes: table_walk has one row per move (name, length in seconds, camera tx ty tz,
look-at lx ly lz); timer_walk plays the rows one after another and eases every channel to the row's values
(Custom Channel Interpolation = Ease In-Out). A row that repeats the one before is a pause.
The only code: start again at the end when the venue's Walk Loop is on.
"""


def onDone(timerOp: timerCHOP, segment: int, interrupt: bool):
	if timerOp.parent().par.Walkloop.eval() and not interrupt:
		timerOp.par.start.pulse()
	return
