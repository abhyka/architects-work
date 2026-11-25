"""make_test_beat.py - writes media/audio/test_kick_120bpm.wav: 32 s of a kick drum at 120 BPM
(accent every 4th beat) over a quiet two-tone pad, to test the music beat detection in
op.Growth (Beats page, Beat Source = Music) without a real track. No dependencies.

    python3 code/tools/make_test_beat.py
"""
import math
import os
import struct
import wave

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

if __name__ == '__main__':
    sr, bpm, secs = 44100, 120, 32
    n = sr * secs
    buf = [0.0] * n
    beat = 60 / bpm
    for b in range(int(secs / beat)):
        s0 = int(b * beat * sr)
        amp = 0.9 if b % 4 == 0 else 0.7
        for i in range(int(0.35 * sr)):
            t = i / sr
            f = 50 + 90 * math.exp(-t * 30)                   # pitch drop: kick
            if s0 + i < n:
                buf[s0 + i] += amp * math.sin(2 * math.pi * f * t) * math.exp(-t * 9)
    for i in range(n):                                         # quiet pad (mids)
        t = i / sr
        buf[i] += 0.08 * (math.sin(2 * math.pi * 440 * t) + math.sin(2 * math.pi * 554 * t)) \
            * (0.6 + 0.4 * math.sin(2 * math.pi * t / 8))
    out = os.path.join(ROOT, 'media', 'audio', 'test_kick_120bpm.wav')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with wave.open(out, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v)) * 30000)) for v in buf))
    print(out)
