#!/usr/bin/env python3
"""Vertical cut (1080x1920) of «واتساب والمساحة».

Same nine sections as the landscape film, re-composed for a phone screen: the
left column is dropped, the headline sits centred at the top, the phone screen
keeps its 560x860 layout and the caption runs across the bottom.

  python3 wa_pdrive.py info
  python3 wa_pdrive.py stills 0.5 12 40 90 180
  python3 wa_pdrive.py slice <sec> <i>
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wa_kit as k

k.W, k.H = 1080, 1920
k.PORTRAIT = True
k._GLOW.clear()
k._FIELD.clear()
k._VIG.clear()
k.PX0, k.PY0, k.PX1, k.PY1 = 260, 560, 820, 1420

import wa_sec as s                      # noqa: E402  (after the layout switch)
s.W, s.H = k.W, k.H

from wa_kit import AMBER, AMBER_HI, FPS, GREY, INK, PALE, W, H   # noqa: E402

VO = os.path.join(HERE, "vo-joined", "lines.json")
OUT = os.path.join(HERE, "out-port")
os.makedirs(OUT, exist_ok=True)

HEAD = [("موبايلك بيقولك", "المساحة خلصت؟"),
        ("ليه واتساب", "بيكبر كده؟"),
        ("الخطوة 1:", "التنزيل التلقائي"),
        ("الخطوة 2:", "مين واخد المساحة"),
        ("الخطوة 3:", "امسح الكبير"),
        ("الخطوة 4:", "نسخ الجاليري"),
        ("الخطوة 5:", "ناحية الأندرويد"),
        ("الفخ:", "الباكب"),
        (None, None)]

with open(VO, encoding="utf-8") as f:
    LINES = json.load(f)
NSEC = len(LINES)
STARTS = []
_t = 0.0
for _s in range(1, NSEC + 1):
    STARTS.append(_t)
    _t += LINES[str(_s)]["total"]
TOTAL = _t
NF = int(round(TOTAL * FPS))
TITLE_HOLD = 0.90

# The handset card is sized to the content each section actually draws, so no
# section ends in a band of empty white screen. Measured from the drawn frames
# (content bottom + 34 px padding); sections not listed keep the full 860 px.
PHONE_BOT = {2: 1402, 3: 1395, 4: 1317, 5: 1402, 7: 1330, 8: 1379}
PHONE_BOT_FULL = 1420
CAP_Y = 1568          # caption baseline across the bottom of the tall frame
CAP_Y_END = 1296      # end screen: caption sits just under the next-video card
TITLE_OUT = 1.05
TITLE_IN = TITLE_HOLD


def fit_head(lines, target, hi=96, lo=44):
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if max(k.tw(t, k.head(mid)) for t in lines) <= target:
            lo = mid
        else:
            hi = mid
    return lo


def headline(img, sec, p, alpha=1.0):
    l1, l2 = HEAD[sec - 1]
    if not l1:
        return
    lines = [t for t in (l1, l2) if t]
    size = fit_head(lines, 940)
    lead = int(size * 1.30)
    y = 214
    for i, t in enumerate(lines):
        col, gl = (INK, 0.0) if i == 0 else (AMBER_HI, 6.0)
        k.text(img, t, k.head(size), (W / 2, y + i * lead), col, align="c",
               alpha=alpha * min(1.0, max(0.0, p * 1.6 - i * 0.35)),
               glow=gl, glow_col=AMBER)


def pcap(img, text, p=1.0, alpha=1.0, y=1568, size=54, maxw=952, padx=17, pady=13):
    """Caption across the bottom of the tall frame, last word boxed."""
    if not text or alpha <= 0:
        return
    f = k.ui(size)
    while k.tw(text, f) > maxw and size > 30:
        size -= 2
        f = k.ui(size)
    words = text.split(" ")
    # whole line, quick fade: no word-by-word reveal (see wa_kit.caption)
    alpha = alpha * k.ease(min(1.0, p * 1.8))
    if alpha <= 0:
        return
    lines = [text]
    if k.tw(text, f) > maxw:
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            m = max(k.tw(a, f), k.tw(b, f))
            if best is None or m < best[0]:
                best = (m, a, b)
        if best:
            lines = [best[1], best[2]]
    lead = int(size * 1.45)
    for i, ln in enumerate(lines[:-1]):
        k.tink(img, ln, f, (W / 2, y + i * lead), INK, align="c", alpha=alpha)
    last = lines[-1]
    words_l = last.split(" ")
    word = words_l[-1]
    prefix = " ".join(words_l[:-1])
    ww = k.tw(word, f)
    lw = k.tw(last, f)
    yy = y + (len(lines) - 1) * lead
    lx = W / 2 - lw / 2.0
    # film 1's portrait cut: amber word inside a dashed amber box, like landscape.
    # Drawn once, from its own ink, so it cannot double up over a white copy.
    if prefix:
        k.tink(img, prefix, f, (W / 2 + lw / 2.0, yy), INK, align="r", alpha=alpha)
    k.tink(img, word, f, (lx, yy), AMBER, align="l", alpha=alpha)
    bx0, bx1 = lx - padx, lx + ww + padx
    by0, by1 = yy - pady, yy + k.ink_h(last, f) + pady
    d = k._d(img)
    col = k.acol(AMBER, 0.92 * alpha)
    step = 14
    x = bx0
    while x < bx1:
        d.line([(x, by0), (min(bx1, x + 7), by0)], fill=col, width=3)
        d.line([(x, by1), (min(bx1, x + 7), by1)], fill=col, width=3)
        x += step
    yy2 = by0
    while yy2 < by1:
        d.line([(bx0, yy2), (bx0, min(by1, yy2 + 7))], fill=col, width=3)
        d.line([(bx1, yy2), (bx1, min(by1, yy2 + 7))], fill=col, width=3)
        yy2 += step


def title_card(img, t):
    if t > TITLE_OUT:
        return
    a = 1.0 if t <= TITLE_HOLD else 1.0 - k.ease((t - TITLE_HOLD) / (TITLE_OUT - TITLE_HOLD))
    if a <= 0:
        return
    d = k._d(img)
    d.rectangle([0, 0, W, H], fill=(4, 6, 12, int(255 * a)))
    cx = W / 2
    d.rounded_rectangle([cx - 46, 620, cx + 46, 712], radius=24, fill=AMBER + (int(255 * a),))
    k.text(img, "K", k.num(60), (cx, 638), (24, 18, 8), align="c", alpha=a)
    k.text(img, "KAPTEN BETA", k.num(62), (cx, 750), INK, align="c", alpha=a)
    k.text(img, "واتساب واخد", k.head(88), (cx, 860), AMBER_HI, align="c", alpha=a,
           glow=16, glow_col=AMBER)
    k.text(img, "مساحة موبايلك؟", k.head(88), (cx, 986), AMBER_HI, align="c", alpha=a,
           glow=16, glow_col=AMBER)
    k.text(img, "خمس خطوات ترجّعلك مساحة موبايلك", k.ui(40), (cx, 1110), PALE,
           align="c", alpha=a)


def camera(img, sec, local):
    dur = LINES[str(sec)]["total"] * FPS
    q = max(0.0, min(1.0, local / max(1.0, dur)))
    z = 1.03 + 0.016 * q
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
    k.PY1 = PHONE_BOT.get(sec, PHONE_BOT_FULL)
    img = k.bg_frame(int(t * FPS))
    with k.layer(img):
        s.SECTIONS[sec - 1](img, local, max(1, LINES[str(sec)]["frames"]))
        headline(img, sec, k.seg(local / float(FPS), 0.0, 0.7))
    img = camera(img, sec, local)
    with k.layer(img):
        ov = min(1.0, max(0.0, (t - TITLE_HOLD) / 0.45))
        k.brand(img, x=56, y=48, alpha=ov)
        num, lab = s.PILLS[sec - 1]
        k.pill(img, lab, num, alpha=ov, x=W - 52, y=48)
        ln = active_line(sec, t - STARTS[sec - 1]) if t >= TITLE_HOLD else None
        if ln:
            p = k.seg((t - STARTS[sec - 1]) * FPS,
                      ln.get("f_start", int(ln["start"] * FPS)) - 4,
                      int(ln["start"] * FPS) + 8)
            pcap(img, ln.get("text", ""), p=max(p, 0.02),
                 y=(CAP_Y_END if sec == 9 else CAP_Y))
        k.progress(img, t, TOTAL)
    with k.layer(img):
        title_card(img, t)
    return img


def render_clip(path, t0, t1):
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", os.environ.get("X264_PRESET", "veryfast"),
           "-crf", os.environ.get("X264_CRF", "18"),
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        proc.stdin.write(frame(f / float(FPS)).convert("RGB").tobytes())
        if f % 120 == 0:
            print("frame", f, flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed on %s" % path)
    print("wrote", path, f1 - f0, "frames", os.path.getsize(path), "bytes")


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "info"
    if what == "info":
        print("total %.2f s, %d frames, %dx%d" % (TOTAL, NF, W, H))
    elif what == "stills":
        for a in sys.argv[2:]:
            p = os.path.join(OUT, "still-%06.2fs.png" % float(a))
            frame(float(a)).convert("RGB").save(p)
            print(p)
    elif what == "slice":
        sec, i = int(sys.argv[2]), int(sys.argv[3])
        step = float(os.environ.get("CHUNK", "12"))
        t0 = STARTS[sec - 1]
        a = t0 + i * step
        b = min(t0 + LINES[str(sec)]["total"], a + step)
        d = os.path.join(OUT, "chunks")
        os.makedirs(d, exist_ok=True)
        render_clip(os.path.join(d, "s%d-%02d.mp4" % (sec, i)), a, b)
    else:
        raise SystemExit("unknown command %r" % what)


if __name__ == "__main__":
    main()
