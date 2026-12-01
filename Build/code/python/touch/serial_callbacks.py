"""serial_callbacks.py - /touch/serial_callbacks (callbacks of serial_keystones, Serial DAT)

Every line from a keystone board (USB mode) goes to TouchExt.SerialLine, with the Serial DAT's
name, so each board (serial_keystones = Serial Port, serial_keystones2 = Serial Port 2; one
keystone per board since 1 Dec) keeps its own stones and timeout.
"""


def onReceive(dat, rowIndex, message, byteData):
    parent.Touch.SerialLine(message, dat.name)
    return
