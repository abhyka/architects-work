"""serial_callbacks.py - /touch/serial_callbacks (callbacks of serial_keystones, Serial DAT)

Every line from the keystone board (USB mode) goes to TouchExt.SerialLine.
"""


def onReceive(dat, rowIndex, message, byteData):
    parent.Touch.SerialLine(message)
    return
