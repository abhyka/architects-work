"""parexec_tracking.py - /tracking/parexec_tracking (parameterexecuteDAT)

Reset: clear all people. Capture / Clear Depth Background: the Kinect's empty room.
Capture Corner / Clear Calibration: the 4-corner calibration (Calibrate page). Capture Background: grab the current camera frame as the
empty floor for the Blob Track background subtraction (null_bg is a locked null;
unlock it for a few frames so it takes a new image). Switching Source clears people
so ids from the old source don't linger.
"""


def onValueChange(par, prev):
    if par.name == 'Source':
        parent.Tracking.Reset()
    return


def onPulse(par):
    if par.name == 'Reset':
        parent.Tracking.Reset()
    elif par.name == 'Capturedepthbg':
        parent.Tracking.CaptureDepthBackground()
    elif par.name == 'Cleardepthbg':
        parent.Tracking.ClearDepthBackground()
    elif par.name == 'Capturecorner':          # Calibrate page (3 Dec)
        parent.Tracking.CaptureCorner()
    elif par.name == 'Autocalib':
        parent.Tracking.AutoCalibrate()
    elif par.name == 'Clearcalib':
        parent.Tracking.ClearCalibration()
    elif par.name == 'Capturebg':
        bg = parent.Tracking.op('null_bg')
        if bg is not None:
            bg.lock = False
            run("op.Tracking.op('null_bg').lock = True", delayFrames=3)
    return
