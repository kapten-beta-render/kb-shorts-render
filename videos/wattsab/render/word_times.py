#!/usr/bin/env python3
"""Per-word timings measured from each line's own wav.

The TTS clips are clean single-speaker audio, so word boundaries sit in the
energy dips. Each boundary is first estimated from the character weight of the
words, then snapped to the quietest 5 ms frame within +/-180 ms of that guess,
which lands it on the real gap in the samples instead of an arithmetic split.

Writes vo-joined/words.json: {line_id: {"w": [...], "t0": [...], "t1": [...]}}
with times relative to the start of the line's audio in the joined track.
"""
import array
import json
import os
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
VO = os.path.join(HERE, "vo")
OUT = os.path.join(HERE, "vo-joined")
SR = 24000
THRESH = 300
LEAD = 0.04
TRAIL = 0.08
FRAME = 0.005          # 5 ms envelope frames
SEARCH = 0.18          # +/- search window around the estimate


def read(path):
    w = wave.open(path)
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    return a, w.getframerate()


def trim(a, sr):
    n = len(a)
    i = 0
    while i < n and abs(a[i]) < THRESH:
        i += 1
    j = n - 1
    while j > 0 and abs(a[j]) < THRESH:
        j -= 1
    if i >= j:
        return a
    i = max(0, i - int(LEAD * sr))
    j = min(n, j + int(TRAIL * sr))
    return a[i:j]


def envelope(a, sr):
    step = int(FRAME * sr)
    env = []
    for i in range(0, len(a) - step + 1, step):
        s = 0
        for v in a[i:i + step]:
            s += v * v
        env.append((s / float(step)) ** 0.5)
    return env, step / float(sr)


def word_times(samples, sr, words):
    env, hop = envelope(samples, sr)
    dur = len(samples) / float(sr)
    n = len(words)
    if n == 1 or not env:
        return [0.0], [dur]
    VOW = set("اأإآويىؤئ")
    weights = [max(1.0, 1.0 + 0.85 * sum(1 for c in w if c in VOW)) for w in words]
    tot = float(sum(weights))
    est = []
    acc = 0
    for k in range(n - 1):
        acc += weights[k]
        est.append(dur * acc / tot)
    voiced = sorted(v for v in env if v > 0.05 * max(env))
    med = voiced[len(voiced) // 2] if voiced else 1.0
    bounds = []
    prev = 0.0
    for k, e in enumerate(est):
        lo = max(prev + 0.06, e - SEARCH)
        hi = min(dur - 0.06, e + SEARCH)
        if k + 1 < len(est):
            hi = min(hi, est[k + 1] - 0.06)
        i0 = max(0, int(lo / hop))
        i1 = min(len(env) - 1, int(hi / hop))
        best, bestv = e, None
        for i in range(i0, i1 + 1):
            t = i * hop
            # a real word gap is quiet AND close to the character estimate;
            # an energy dip inside a word is quiet but further away
            score = env[i] / med + 0.55 * abs(t - e) / SEARCH
            if bestv is None or score < bestv:
                bestv, best = score, t
        bounds.append(round(max(best, prev + 0.06), 3))
        prev = bounds[-1]
    # no word may flash: enforce a floor by nudging boundaries, never by dropping
    MIN = 0.14
    for _ in range(3):
        for k in range(len(bounds)):
            lo = 0.0 if k == 0 else bounds[k - 1]
            if bounds[k] - lo < MIN:
                bounds[k] = min(dur - 0.05, lo + MIN)
        for k in range(len(bounds) - 1, -1, -1):
            hi = dur if k == len(bounds) - 1 else bounds[k + 1]
            if hi - bounds[k] < MIN:
                bounds[k] = max(0.05, hi - MIN)
        for k in range(1, len(bounds)):
            if bounds[k] < bounds[k - 1] + 0.05:
                bounds[k] = bounds[k - 1] + 0.05
    t0 = [0.0] + [round(b, 3) for b in bounds]
    t1 = [round(b, 3) for b in bounds] + [round(dur, 3)]
    return t0, t1


def main():
    lines = json.load(open(os.path.join(OUT, "lines.json"), encoding="utf-8"))
    out = {}
    snapped = 0
    total = 0
    for sec in sorted(lines, key=int):
        for ln in lines[sec]["lines"]:
            a, sr = read(os.path.join(VO, ln["id"] + ".wav"))
            a = trim(a, sr)
            words = ln["text"].split()
            t0, t1 = word_times(a, sr, words)
            out[ln["id"]] = {"w": words, "t0": t0, "t1": t1}
            total += len(words)
    with open(os.path.join(OUT, "words.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    durs = []
    for lid, d in out.items():
        durs += [d["t1"][i] - d["t0"][i] for i in range(len(d["w"]))]
    short = [x for x in durs if x < 0.12]
    print("wrote words.json: %d lines, %d words" % (len(out), total))
    print("word dur min %.3f  median %.3f  max %.3f  under 0.12s: %d" %
          (min(durs), sorted(durs)[len(durs)//2], max(durs), len(short)))
    for lid in ("s02l03", "s01l01"):
        d = out[lid]
        print(lid, [(w, d["t0"][i], d["t1"][i]) for i, w in enumerate(d["w"])])


if __name__ == "__main__":
    main()
