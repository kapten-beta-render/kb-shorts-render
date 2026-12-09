#!/usr/bin/env python3
"""Synthesised sound effects for the film: whoosh, chime, bell, tick.

No music, no library samples: everything is generated here so the mix stays
free of anything that needs licensing. Written as 24 kHz mono WAVs.
"""
import math
import os
import random
import struct
import wave

SR = 24000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx")


def _wav(name, buf, peak=0.7):
    os.makedirs(OUT, exist_ok=True)
    m = max(1e-9, max(abs(v) for v in buf))
    data = b"".join(struct.pack("<h", int(32767 * peak * v / m)) for v in buf)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)
    print("wrote sfx/" + name, round(len(buf) / SR, 2), "s")


def whoosh(dur=0.55):
    rnd = random.Random(7)
    n = int(dur * SR)
    out = []
    lo = 0.0
    for i in range(n):
        q = i / n
        x = rnd.uniform(-1, 1)
        fc = 300 + 2600 * math.sin(math.pi * min(1.0, q * 1.1)) ** 1.4
        a = 1.0 - math.exp(-2 * math.pi * fc / SR)
        lo += a * (x - lo)
        hp = lo - 0.55 * (lo if q < 0.5 else lo * 0.4)
        env = math.sin(math.pi * q) ** 1.7
        out.append(hp * env)
    return out


def chime(dur=0.75):
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.012) * math.exp(-t * 4.2)
        v = (0.6 * math.sin(2 * math.pi * 784 * t) +
             0.5 * math.sin(2 * math.pi * 1175 * t) +
             0.22 * math.sin(2 * math.pi * 1568 * t))
        out.append(v * env)
    return out


def bell(dur=1.5):
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.008) * math.exp(-t * 2.3)
        v = (0.55 * math.sin(2 * math.pi * 1046.5 * t) +
             0.35 * math.sin(2 * math.pi * 1568 * t) +
             0.18 * math.sin(2 * math.pi * 2093 * t) +
             0.10 * math.sin(2 * math.pi * 3136 * t))
        out.append(v * env)
    return out


def tick(dur=0.09):
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 90)
        out.append((0.7 * math.sin(2 * math.pi * 1450 * t) +
                    0.3 * math.sin(2 * math.pi * 2900 * t)) * env)
    return out


if __name__ == "__main__":
    _wav("whoosh.wav", whoosh(), 0.55)
    _wav("chime.wav", chime(), 0.5)
    _wav("bell.wav", bell(), 0.45)
    _wav("tick.wav", tick(), 0.3)
