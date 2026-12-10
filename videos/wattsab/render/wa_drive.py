#!/usr/bin/env python3
"""Driver for «واتساب والمساحة».

  python3 wa_drive.py info
  python3 wa_drive.py stills 0.5 12 40 90 180
  python3 wa_drive.py chunk <sec> <i> <t0> <t1>
  python3 wa_drive.py plan
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wa_kit as k
import wa_sec as s
from wa_kit import AMBER, AMBER_HI, FPS, GREY, INK, PALE, W, H

VO = os.path.join(HERE, "vo-joined", "lines.json")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)


def _placeholder():
    """Estimated timeline from the line list, used until the voiceover lands."""
    ts = {}
    secs = {}
    tsv = os.path.join(HERE, "vo-lines.tsv")
    if not os.path.exists(tsv):
        tsv = os.path.join(HERE, "..", "vo-lines.tsv")
    with open(tsv, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("#") or not ln.strip():
                continue
            lid, sec, idx, txt = ln.rstrip("\n").split("\t")[:4]
            secs.setdefault(int(sec), []).append(txt)
    d = {}
    for sec in sorted(secs):
        t = 0.10
        lines = []
        for i, txt in enumerate(secs[sec], 1):
            dur = max(0.9, len(txt.split()) / 2.55 + 0.18)
            lines.append({"i": i, "start": round(t + 0.06, 3), "end": round(t + dur, 3),
                          "dur": round(dur, 3), "text": txt})
            t += dur + 0.20
        total = t + 0.35
        d[str(sec)] = {"total": round(total, 3), "frames": int(round(total * FPS)),
                       "lines": lines}
    return d


def load():
    if os.path.exists(VO):
        with open(VO, encoding="utf-8") as f:
            d = json.load(f)
    else:
        d = _placeholder()
    return d


LINES = load()
try:
    with open(os.path.join(HERE, "vo-joined", "words.json"), encoding="utf-8") as f:
        WORDS = json.load(f)
except FileNotFoundError:
    WORDS = {}
NSEC = len(LINES)
STARTS = []
_t = 0.0
for _s in range(1, NSEC + 1):
    STARTS.append(_t)
    _t += LINES[str(_s)]["total"]
TOTAL = _t
NF = int(round(TOTAL * FPS))

TITLE_HOLD = 0.90        # the card owns the frame until here
TITLE_OUT = 1.05         # title card fully gone by this many seconds
TITLE_IN = TITLE_HOLD


def title_card(img, t):
    """Opening title card: channel name and film title, alone on the frame."""
    if t > TITLE_OUT:
        return
    a = 1.0 if t <= TITLE_HOLD else 1.0 - k.ease((t - TITLE_HOLD) / (TITLE_OUT - TITLE_HOLD))
    if a <= 0:
        return
    d = k._d(img)
    d.rectangle([0, 0, W, H], fill=(4, 6, 12, int(255 * a)))
    cx = W / 2
    d.rounded_rectangle([cx - 44, 250, cx + 44, 338], radius=24, fill=AMBER + (int(255 * a),))
    k.text(img, "K", k.num(58), (cx, 268), (24, 18, 8), align="c", alpha=a)
    k.text(img, "KAPTEN BETA", k.num(64), (cx, 380), INK, align="c", alpha=a)
    k.text(img, "واتساب واخد مساحة موبايلك؟", k.head(78), (cx, 500), AMBER_HI,
           align="c", alpha=a, glow=16, glow_col=AMBER)
    k.text(img, "خمس خطوات ترجّعلك مساحة موبايلك", k.ui(40), (cx, 630), PALE,
           align="c", alpha=a)


def camera(img, sec, local):
    dur = LINES[str(sec)]["total"] * FPS
    q = max(0.0, min(1.0, local / max(1.0, dur)))
    z = 1.035 + 0.02 * q
    cw, ch = W / z, H / z
    box = (W / 2 - cw / 2, H / 2 - ch / 2, W / 2 + cw / 2, H / 2 + ch / 2)
    return img.resize((W, H), Image.LANCZOS, box=box)


def active_line(sec, local_s):
    best = None
    for ln in LINES[str(sec)]["lines"]:
        if local_s >= ln["start"] - 0.30:
            best = ln
    return best


def frame(t):
    sec = 1
    for i, st in enumerate(STARTS):
        if t >= st:
            sec = i + 1
    local = (t - STARTS[sec - 1]) * FPS
    img = k.bg_frame(int(t * FPS))
    with k.layer(img):
        s.SECTIONS[sec - 1](img, local, max(1, LINES[str(sec)]["frames"]))
    img = camera(img, sec, local)
    with k.layer(img):
        # the title card owns the opening; the chrome fades in behind it
        ov = min(1.0, max(0.0, (t - TITLE_HOLD) / 0.45))
        k.brand(img, alpha=ov)
        num, lab = s.PILLS[sec - 1]
        k.pill(img, lab, num, alpha=ov)
        ln = active_line(sec, t - STARTS[sec - 1]) if t >= TITLE_HOLD else None
        if ln:
            p = k.seg((t - STARTS[sec - 1]) * FPS, ln.get("f_start", int(ln["start"] * FPS)) - 4,
                      int(ln["start"] * FPS) + 8)
            k.caption(img, ln.get("text", ""), p=max(p, 0.02),
                      words_t=WORDS.get(ln.get("id", "")),
                      t=t - STARTS[sec - 1] - ln["start"])
        k.progress(img, t, TOTAL)
    with k.layer(img):
        title_card(img, t)
    return img


def render_clip(path, t0, t1, preset=None):
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", preset or os.environ.get("X264_PRESET", "veryfast"),
           "-crf", os.environ.get("X264_CRF", "18"),
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        proc.stdin.write(frame(f / float(FPS)).convert("RGB").tobytes())
        if f % 120 == 0:
            print("frame", f, flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit("ffmpeg failed on %s" % path)
    print("wrote", path, f1 - f0, "frames", os.path.getsize(path), "bytes")
    return path


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "info"
    if what == "info":
        print("total %.2f s, %d frames, %dx%d" % (TOTAL, NF, W, H))
        for i in range(NSEC):
            print("sec%d starts %.2f s, %.2f s, %d lines" %
                  (i + 1, STARTS[i], LINES[str(i + 1)]["total"],
                   len(LINES[str(i + 1)]["lines"])))
    elif what == "stills":
        for a in sys.argv[2:]:
            t = float(a)
            p = os.path.join(OUT, "still-%06.2fs.png" % t)
            frame(t).convert("RGB").save(p)
            print(p)
    elif what == "chunk":
        sec, i, t0, t1 = (int(sys.argv[2]), int(sys.argv[3]),
                          float(sys.argv[4]), float(sys.argv[5]))
        d = os.path.join(OUT, "chunks")
        os.makedirs(d, exist_ok=True)
        render_clip(os.path.join(d, "s%d-%02d.mp4" % (sec, i)), t0, t1)
    elif what == "slice":
        # sec:index -> the t0/t1 window of that slice, using CHUNK seconds
        sec, i = int(sys.argv[2]), int(sys.argv[3])
        step = float(os.environ.get("CHUNK", "12"))
        t0 = STARTS[sec - 1]
        t1 = t0 + LINES[str(sec)]["total"]
        a = t0 + i * step
        b = min(t1, a + step)
        d = os.path.join(OUT, "chunks")
        os.makedirs(d, exist_ok=True)
        render_clip(os.path.join(d, "s%d-%02d.mp4" % (sec, i)), a, b)
    elif what == "plan":
        step = float(os.environ.get("CHUNK", "12"))
        for sec in range(1, NSEC + 1):
            t0 = STARTS[sec - 1]
            t1 = t0 + LINES[str(sec)]["total"]
            t = t0
            i = 0
            while t < t1 - 1e-6:
                e = min(t1, t + step)
                print("%d %d %.2f %.2f" % (sec, i, t, e))
                t = e
                i += 1
    else:
        raise SystemExit("unknown command %r" % what)


if __name__ == "__main__":
    main()
