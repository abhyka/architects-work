"""osc_send.py - fake an ESP32 keystone from the terminal (no dependencies).

Sends one OSC message with an int value to TouchDesigner's OSC In (op.Touch, port 7000):

    python3 code/tools/osc_send.py /keystone/K2/touch 1        # touch K2
    python3 code/tools/osc_send.py /keystone/K2/touch 0        # release K2
    python3 code/tools/osc_send.py /keystone/K2/touch 1 7001   # other port

Address format is the contract in docs/contracts.md: /keystone/<id>/touch (0/1).
"""
import socket
import struct
import sys


def pad(b):
    return b + b'\0' * (4 - len(b) % 4)


if __name__ == '__main__':
    addr, val = sys.argv[1], int(sys.argv[2])
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 7000
    msg = pad(addr.encode()) + pad(b',i') + struct.pack('>i', val)
    socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(msg, ('127.0.0.1', port))
    print('sent', addr, val, 'to port', port)
