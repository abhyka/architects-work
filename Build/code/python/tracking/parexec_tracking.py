"""parexec_tracking.py - /tracking/parexec_tracking (parameterexecuteDAT)

Reset: clear all people. Capture / Clear Depth Background: the Kinect's empty room.
Capture Corner / Clear Calibration: the 4-corner calibration (Calibrate page). Switching Source
clears people so ids from the old source don't linger. (The webcam source was removed 11 Dec 2026.)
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
    return
