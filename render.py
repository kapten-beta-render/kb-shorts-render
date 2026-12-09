# -*- coding: utf-8 -*-
"""30s-format test: 2D faceless short. Pillow (raqm/HarfBuzz for Arabic) -> ffmpeg rawvideo -> h264."""
import wave, array, math, os, sys, subprocess, time
from PIL import Image, ImageDraw, ImageFont

import argparse

HERE = os.path.dirname(os.path.abspath(__file__))

ap = argparse.ArgumentParser(description="CPU-only 2D faceless short: Pillow (raqm) -> ffmpeg h264.")
ap.add_argument("--wav", default=os.path.join(HERE, "assets", "vo-test-7s.wav"))
ap.add_argument("--out", default="out/short.mp4")
ap.add_argument("--scale", type=float, default=1.0, help="resolution multiplier: 1 = 1080x1920, 2 = 2160x3840")
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--loop", type=int, default=1, help="repeat the whole sequence N times to lengthen the clip")
ap.add_argument("--watermark", default="", help="small watermark, top-left; empty = none")
ap.add_argument("--stills", default="", help="comma-separated timestamps: write PNG stills instead of a video")
ap.add_argument("--start", type=int, default=0, help="first frame index to render (for sharding)")
ap.add_argument("--frames", type=int, default=0, help="how many frames to render (0 = to the end); for sharding")
ap.add_argument("--no-audio", action="store_true", help="video only, no audio track (segment encodes)")
ap.add_argument("--size", default="", help="explicit WxH, e.g. 1920x1080 (overrides --scale)")
ARGS = ap.parse_args()

SC = ARGS.scale
FPS = ARGS.fps
W, H = int(round(1080 * SC)), int(round(1920 * SC))
if ARGS.size:
    W, H = [int(v) for v in ARGS.size.lower().split("x")]
    SC = H / 1920.0
SRC = ARGS.wav
OUT = ARGS.out
LOOP = max(1, ARGS.loop)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)

INK    = (18, 16, 26)
SKIN   = (243, 199, 160)
SKIN2  = (222, 170, 132)
HAIR   = (32, 28, 44)
SHIRT  = (255, 107, 53)
WHITE  = (255, 255, 255)
YEL    = (255, 212, 0)
RED    = (255, 74, 94)
TEAL   = (46, 196, 182)
BLUE   = (72, 149, 239)
PURPLE = (155, 93, 229)
GREEN  = (74, 222, 128)

F_KUFI  = os.path.join(HERE, "assets", "NotoKufiArabic-Bold.ttf")
F_LATIN = os.path.join(HERE, "assets", "DejaVuSans-Bold.ttf")
if not os.path.exists(F_LATIN):
    F_LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ---------------- audio envelope ----------------
w = wave.open(SRC, 'rb')
sr, n = w.getframerate(), w.getnframes()
a = array.array('h'); a.frombytes(w.readframes(n))
DUR = n / sr
hop = int(sr / FPS)
env = []
for i in range(0, len(a) - hop, hop):
    s = 0
    for v in a[i:i+hop]:
        s += v * v
    env.append(math.sqrt(s / hop) / 32768.0)
peak = max(env) or 1.0
norm = [min(1.0, (e / peak) ** 0.55) for e in env]
sm, prev = [], 0.0
for v in norm:
    prev = v if v > prev else prev * 0.70 + v * 0.30
    sm.append(prev)

TOTAL = DUR + 0.45
NFRAMES = int(round(TOTAL * FPS))

# ---------------- caption timing (measured from the wav) ----------------
def detect_regions(thr=-38.0, merge=0.20, minlen=0.12):
    """Speech regions in the voiceover: contiguous 10ms windows above thr, gaps < merge joined."""
    hop2 = int(sr * 0.01)
    e = []
    for i in range(0, len(a) - hop2, hop2):
        acc = 0
        for v in a[i:i + hop2]:
            acc += v * v
        e.append(20 * math.log10(math.sqrt(acc / hop2) / 32768.0 + 1e-9))
    k = 5
    e = [sum(e[max(0, i - k):i + k + 1]) / len(e[max(0, i - k):i + k + 1]) for i in range(len(e))]
    segs, st = [], None
    for i, v in enumerate(e):
        if v > thr and st is None:
            st = i
        elif v <= thr and st is not None:
            segs.append([st * 0.01, i * 0.01]); st = None
    if st is not None:
        segs.append([st * 0.01, len(e) * 0.01])
    out = []
    for sg in segs:
        if out and sg[0] - out[-1][1] < merge:
            out[-1][1] = sg[1]
        else:
            out.append(sg)
    return [tuple(r) for r in out if r[1] - r[0] >= minlen]

# one entry per spoken sentence, split into caption groups (text, word count)
SENTS = [
    [("المشكلة مش", 2), ("في الموبايل", 2)],
    [("المشكلة في تلات تطبيقات", 4), ("انت محملها من زمان", 4), ("ونسيتهم", 1)],
    [("النهاردة هنمسحهم", 2)],
    [("وهتفرق معاك في البطارية والرام", 5)],
]
regions = detect_regions()
print("detected speech regions:", [f"{a:.2f}-{b:.2f}" for a, b in regions])
if len(regions) != len(SENTS):          # fallback: proportional split of the whole speech span
    tot = sum(sum(g[1] for g in st) for st in SENTS)
    span0, span1 = regions[0][0], regions[-1][1]
    regions, t = [], span0
    for st in SENTS:
        d = (span1 - span0) * sum(g[1] for g in st) / tot
        regions.append((t, t + d)); t += d
    print("WARNING: region count != sentence count, using proportional split")

cues = []
for (rs, re_), groups in zip(regions, SENTS):
    tw = sum(g[1] for g in groups)
    t = rs
    for txt, wc in groups:
        d = (re_ - rs) * wc / tw
        cues.append([max(0.0, t - 0.06), t + d, txt])
        t += d
for i, c in enumerate(cues):
    c[1] = (cues[i + 1][0] - 0.01) if i + 1 < len(cues) else TOTAL
print("CUES:")
for c in cues:
    print(f"  {c[0]:.2f}-{c[1]:.2f}  {c[2]}")

# caption lines: (text, colour)
CAPS = [
    [("المشكلة مش", WHITE)],
    [("في الموبايل", WHITE)],
    [("المشكلة في", WHITE), ("تلات تطبيقات", YEL)],
    [("انت محملها", WHITE), ("من زمان", WHITE)],
    [("ونسيتهم", WHITE)],
    [("النهاردة", WHITE), ("هنمسحهم", YEL)],
    [("وهتفرق معاك في", WHITE), ("البطارية والرام", YEL)],
]

CAP_Y, CAP_MAXW, CAP_MAXSZ = int(1520 * SC), int(930 * SC), int(106 * SC)
cap_cache = {}

def cap_layer(idx):
    if idx in cap_cache:
        return cap_cache[idx]
    lines = CAPS[idx]
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    size = CAP_MAXSZ
    while size > int(54 * SC):
        f = ImageFont.truetype(F_KUFI, size)
        widest = max(probe.textlength(t, font=f, direction="rtl", language="ar") for t, _ in lines)
        if widest + int(24 * SC) <= CAP_MAXW:
            break
        size -= max(2, int(2 * SC))
    f = ImageFont.truetype(F_KUFI, size)
    boxes = [probe.textbbox((0, 0), t, font=f, anchor="ma", direction="rtl", language="ar",
                            stroke_width=int(11 * SC)) for t, _ in lines]
    top = min(b[1] for b in boxes)
    bot = max(b[3] for b in boxes)
    step = int(size * 1.34)
    pad = int(12 * SC)
    lhei = pad * 2 + (len(lines) - 1) * step + (bot - top) + int(size * 0.45)
    lw = int(max(b[2] - b[0] for b in boxes)) + 2 * pad + 24
    lay = Image.new("RGBA", (lw, lhei), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, (txt, col) in enumerate(lines):
        y = pad - top + i * step
        d.text((lw // 2, y), txt, font=f, fill=col, anchor="ma", direction="rtl", language="ar",
               stroke_width=int(11 * SC), stroke_fill=(10, 9, 14))
    pos = (W // 2 - lw // 2, CAP_Y - lhei // 2)
    cap_cache[idx] = (lay, pos)
    return cap_cache[idx]

# ---------------- shots ----------------
SHOTS = [
    (0.00, (14, 18, 34), 'phone'),
    (1.30, (26, 16, 44), 'tiles'),
    (2.35, (16, 24, 48), 'clock'),
    (4.15, (44, 14, 26), 'trash'),
    (5.55, (10, 34, 30), 'battery'),
    (7.10, (16, 16, 22), 'check'),
]

def shot_at(t):
    idx = 0
    for i, s in enumerate(SHOTS):
        if t >= s[0]:
            idx = i
    return idx

def make_bg(base):
    img = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(img)
    cx, cy = W // 2, 780
    for i in range(30, 0, -1):
        f = i / 30.0
        r = int(780 * f)
        col = tuple(min(255, int(base[j] + (255 - base[j]) * 0.15 * (1 - f) ** 2)) for j in range(3))
        d.ellipse([cx - r, cy - int(r * 1.1), cx + r, cy + int(r * 1.1)], fill=col)
    for gy in range(120, H, 96):
        for gx in range(60, W, 96):
            off = 48 if (gy // 96) % 2 else 0
            d.ellipse([gx + off - 3, gy - 3, gx + off + 3, gy + 3], fill=tuple(min(255, c + 24) for c in base))
    return img

# ---------------- character (2D flat vector, drawn with primitives) ----------------
class SDraw:
    """ImageDraw proxy that multiplies every coordinate by S, for supersampled drawing."""
    def __init__(self, d, S):
        self.d, self.S = d, S
    def _n(self, v):
        if isinstance(v, (int, float)):
            return v * self.S
        if isinstance(v, (tuple, list)):
            return [self._n(x) for x in v]
        return v
    def _kw(self, kw):
        out = dict(kw)
        for k in ("width",):
            if k in out and isinstance(out[k], (int, float)):
                out[k] = max(1, int(round(out[k] * self.S)))
        return out
    def ellipse(self, box, **kw):        self.d.ellipse(self._n(box), **self._kw(kw))
    def line(self, pts, **kw):           self.d.line(self._n(pts), **self._kw(kw))
    def polygon(self, pts, **kw):        self.d.polygon(self._n(pts), **self._kw(kw))
    def pieslice(self, box, a, b, **kw): self.d.pieslice(self._n(box), a, b, **self._kw(kw))
    def rounded_rectangle(self, box, **kw):
        r = kw.pop("radius", 0)
        self.d.rounded_rectangle(self._n(box), r * self.S, **self._kw(kw))


CW, CH = 800, 1010

def _capsule(d, p0, p1, wd, fill, ow=9):
    d.line([p0, p1], fill=INK, width=wd + ow * 2)
    d.line([p0, p1], fill=fill, width=wd)
    for p in (p0, p1):
        r = wd / 2
        d.ellipse([p[0] - r - ow, p[1] - r - ow, p[0] + r + ow, p[1] + r + ow], fill=INK)
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)

CHAR_SS = 2

def char_layer(mouth=0.0, blink=False, pose='idle'):
    img = Image.new("RGBA", (CW * CHAR_SS, CH * CHAR_SS), (0, 0, 0, 0))
    d = SDraw(ImageDraw.Draw(img), CHAR_SS)
    ow = 9
    # arms behind torso
    if pose == 'point':
        _capsule(d, (338, 566), (168, 810), 74, SHIRT)
        _capsule(d, (466, 566), (648, 392), 74, SHIRT)
        d.ellipse([648 - 46, 392 - 46, 648 + 46, 392 + 46], fill=SKIN, outline=INK, width=ow)
    elif pose == 'wave':
        _capsule(d, (338, 566), (182, 805), 74, SHIRT)
        _capsule(d, (466, 566), (664, 296), 74, SHIRT)
        d.ellipse([664 - 46, 296 - 46, 664 + 46, 296 + 46], fill=SKIN, outline=INK, width=ow)
    else:
        _capsule(d, (338, 566), (196, 810), 74, SHIRT)
        _capsule(d, (466, 566), (604, 810), 74, SHIRT)
    # torso
    d.rounded_rectangle([248, 468, 552, CH + 60], radius=92, fill=SHIRT, outline=INK, width=ow)
    # collar
    d.polygon([(344, 480), (400, 556), (456, 480)], fill=(242, 242, 246), outline=INK, width=6)
    # neck
    d.rounded_rectangle([354, 420, 446, 512], radius=24, fill=SKIN2, outline=INK, width=ow)
    # ears
    for ex in (224, 576):
        d.ellipse([ex - 34, 258, ex + 34, 326], fill=SKIN, outline=INK, width=ow)
    # head
    d.ellipse([225, 100, 575, 450], fill=SKIN, outline=INK, width=ow)
    # hair
    d.pieslice([225, 100, 575, 450], 202, 338, fill=HAIR, outline=INK, width=ow)
    d.rounded_rectangle([222, 262, 258, 320], radius=16, fill=HAIR, outline=INK, width=6)
    d.rounded_rectangle([542, 262, 578, 320], radius=16, fill=HAIR, outline=INK, width=6)
    # eyes
    for ex in (330, 470):
        if blink:
            d.line([ex - 30, 278, ex + 30, 278], fill=INK, width=12)
        else:
            d.ellipse([ex - 31, 246, ex + 31, 314], fill=WHITE, outline=INK, width=6)
            d.ellipse([ex - 16, 270, ex + 16, 302], fill=INK)
            d.ellipse([ex - 7, 270, ex + 5, 282], fill=WHITE)
    # brows
    d.line([298, 228, 366, 222], fill=HAIR, width=15)
    d.line([434, 222, 502, 228], fill=HAIR, width=15)
    # mouth
    mh = int(10 + 74 * mouth)
    d.rounded_rectangle([336, 370 - mh // 2, 464, 370 + mh // 2], radius=max(6, mh // 2),
                        fill=(58, 26, 34), outline=INK, width=6)
    if mouth > 0.28:
        d.rounded_rectangle([360, 370 - mh // 2 + 8, 440, 370 - mh // 2 + 26], radius=8, fill=WHITE)
        d.ellipse([366, 370 + mh // 2 - 34, 434, 370 + mh // 2 - 4], fill=(214, 92, 108))
    return img

# ---------------- props ----------------
def p_phone(d, cx, cy, s):
    d.rounded_rectangle([cx - 110 * s, cy - 190 * s, cx + 110 * s, cy + 190 * s], radius=34 * s, fill=(28, 30, 44), outline=INK, width=8)
    d.rounded_rectangle([cx - 88 * s, cy - 158 * s, cx + 88 * s, cy + 158 * s], radius=22 * s, fill=(226, 232, 244))
    d.rounded_rectangle([cx - 30 * s, cy - 182 * s, cx + 30 * s, cy - 166 * s], radius=8, fill=(90, 96, 116))
    d.line([cx - 46 * s, cy - 70 * s, cx + 46 * s, cy + 36 * s], fill=RED, width=int(26 * s))
    d.line([cx + 46 * s, cy - 70 * s, cx - 46 * s, cy + 36 * s], fill=RED, width=int(26 * s))
    d.rounded_rectangle([cx - 70 * s, cy + 86 * s, cx + 70 * s, cy + 118 * s], radius=10 * s, fill=(200, 208, 226))

def p_tile(d, cx, cy, s, color, glyph):
    d.rounded_rectangle([cx - 72 * s, cy - 72 * s, cx + 72 * s, cy + 72 * s], radius=30 * s, fill=color, outline=INK, width=8)
    if glyph == 'music':
        d.ellipse([cx - 34 * s, cy + 4 * s, cx - 2 * s, cy + 36 * s], fill=WHITE)
        d.line([cx - 6 * s, cy + 20 * s, cx - 6 * s, cy - 40 * s], fill=WHITE, width=int(11 * s))
        d.line([cx - 6 * s, cy - 40 * s, cx + 34 * s, cy - 30 * s], fill=WHITE, width=int(11 * s))
    elif glyph == 'chat':
        d.rounded_rectangle([cx - 42 * s, cy - 34 * s, cx + 42 * s, cy + 22 * s], radius=16 * s, fill=WHITE)
        d.polygon([(cx - 18 * s, cy + 20 * s), (cx - 2 * s, cy + 20 * s), (cx - 14 * s, cy + 44 * s)], fill=WHITE)
    elif glyph == 'cloud':
        d.ellipse([cx - 46 * s, cy - 14 * s, cx - 2 * s, cy + 30 * s], fill=WHITE)
        d.ellipse([cx - 16 * s, cy - 34 * s, cx + 36 * s, cy + 30 * s], fill=WHITE)
        d.rounded_rectangle([cx - 46 * s, cy + 8 * s, cx + 36 * s, cy + 30 * s], radius=11 * s, fill=WHITE)

def p_tiles(d, cx, cy, s, spread=150, dy=0):
    p_tile(d, cx - spread * s, cy + dy * s, s * 0.92, PURPLE, 'music')
    p_tile(d, cx, cy + dy * s, s * 1.0, BLUE, 'chat')
    p_tile(d, cx + spread * s, cy + dy * s, s * 0.92, TEAL, 'cloud')

def p_clock(d, cx, cy, s):
    d.ellipse([cx - 100 * s, cy - 100 * s, cx + 100 * s, cy + 100 * s], fill=WHITE, outline=INK, width=9)
    d.line([cx, cy, cx, cy - 60 * s], fill=INK, width=int(16 * s))
    d.line([cx, cy, cx + 46 * s, cy + 20 * s], fill=INK, width=int(16 * s))
    d.ellipse([cx - 12 * s, cy - 12 * s, cx + 12 * s, cy + 12 * s], fill=RED)

def p_trash(d, cx, cy, s):
    d.rounded_rectangle([cx - 90 * s, cy - 76 * s, cx + 90 * s, cy + 128 * s], radius=22 * s, fill=(92, 108, 140), outline=INK, width=9)
    d.rounded_rectangle([cx - 116 * s, cy - 114 * s, cx + 116 * s, cy - 82 * s], radius=16 * s, fill=(120, 138, 172), outline=INK, width=9)
    d.rounded_rectangle([cx - 34 * s, cy - 144 * s, cx + 34 * s, cy - 114 * s], radius=12 * s, fill=(120, 138, 172), outline=INK, width=9)
    for i in (-42, 0, 42):
        d.line([cx + i * s, cy - 44 * s, cx + i * s, cy + 96 * s], fill=(64, 76, 102), width=int(12 * s))

def p_battery(d, cx, cy, s, level):
    d.rounded_rectangle([cx - 140 * s, cy - 74 * s, cx + 140 * s, cy + 74 * s], radius=24 * s, fill=(240, 244, 252), outline=INK, width=10)
    d.rounded_rectangle([cx + 140 * s, cy - 32 * s, cx + 174 * s, cy + 32 * s], radius=12 * s, fill=INK)
    inner = 244 * level
    if inner > 8:
        d.rounded_rectangle([cx - 126 * s, cy - 58 * s, cx - 126 * s + inner * s, cy + 58 * s], radius=16 * s, fill=GREEN)

def p_ram(d, cx, cy, s, level):
    for i in range(3):
        y0 = cy + (i - 1) * 58 * s
        d.rounded_rectangle([cx - 130 * s, y0 - 20 * s, cx + 130 * s, y0 + 20 * s], radius=14 * s, fill=(236, 240, 250), outline=INK, width=7)
        fill_w = 244 * s * level * (0.55 + 0.22 * i)
        if fill_w > 8:
            d.rounded_rectangle([cx - 122 * s, y0 - 12 * s, cx - 122 * s + fill_w, y0 + 12 * s], radius=10 * s, fill=(96, 165, 250))

def p_check(d, cx, cy, s):
    d.ellipse([cx - 105 * s, cy - 105 * s, cx + 105 * s, cy + 105 * s], fill=GREEN, outline=INK, width=10)
    d.line([cx - 50 * s, cy + 4 * s, cx - 12 * s, cy + 46 * s], fill=WHITE, width=int(26 * s))
    d.line([cx - 12 * s, cy + 46 * s, cx + 56 * s, cy - 42 * s], fill=WHITE, width=int(26 * s))

def draw_props(d, kind, t_in):
    cx, cy = 540, 330
    if kind == 'phone':
        p_phone(d, cx, cy - 10, 0.80)
    elif kind == 'tiles':
        p_tiles(d, cx, cy + 10, 0.86, spread=175)
    elif kind == 'clock':
        p_clock(d, cx - 300, cy - 20, 0.80)
        p_tiles(d, cx + 140, cy - 10, 0.68, spread=130)
    elif kind == 'trash':
        p_trash(d, cx + 250, cy + 10, 0.86)
        p_tiles(d, cx - 200, cy + 10, 0.60, spread=108)
        k = min(1.0, t_in / 0.7)
        fx = cx - 200 + (cx + 130 - (cx - 200)) * k
        fy = cy + 10 - 90 * math.sin(math.pi * k)
        p_tile(d, fx, fy, 0.46, PURPLE, 'music')
    elif kind == 'battery':
        p_battery(d, cx - 165, cy - 20, 0.78, min(1.0, t_in / 1.0))
        p_ram(d, cx + 175, cy - 20, 0.66, min(1.0, t_in / 1.0))
    elif kind == 'check':
        p_check(d, cx, cy + 10, 0.92)

plates = {i: make_bg(bg) for i, (st, bg, prop) in enumerate(SHOTS)}
WM_FONT = ImageFont.truetype(F_LATIN, max(12, int(30 * SC)))
CHAR_CACHE = {}

def compose(fi):
    t = fi / FPS
    si = shot_at(t)
    st, bg, prop = SHOTS[si]
    t_in = t - st
    img = plates[si].copy()
    d = ImageDraw.Draw(img, "RGBA")
    draw_props(SDraw(d, SC) if SC != 1.0 else d, prop, t_in)
    if ARGS.watermark:
        d.text((int(58 * SC), int(74 * SC)), ARGS.watermark, font=WM_FONT,
               fill=(255, 255, 255, 76), anchor="la")
    m = sm[min(fi, len(sm) - 1)]
    mouth = 0.0 if m < 0.10 else min(1.0, (m - 0.10) * 1.3)
    blink = (fi % 73) in (0, 1, 2)
    pose = {1: 'point', 2: 'idle', 4: 'point', 5: 'wave'}.get(si, 'idle')
    mq = round(mouth * 6) / 6.0
    key = (pose, mq, blink)
    ch = CHAR_CACHE.get(key)
    if ch is None:
        scale = 0.86 * SC
        ch = char_layer(mq, blink, pose).resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
        CHAR_CACHE[key] = ch
    bob = int(6 * SC * math.sin(2 * math.pi * 1.1 * t))
    sway = int(9 * SC * math.sin(2 * math.pi * 0.42 * t + si))
    img.paste(ch, (W // 2 - ch.width // 2 + sway, int(372 * SC) + bob), ch)
    # captions
    for i, (cs, ce, _) in enumerate(cues):
        if cs <= t < ce:
            lay, pos = cap_layer(i)
            k = min(1.0, (t - cs) / 0.09)
            if k >= 1.0:
                img.paste(lay, pos, lay)          # full opacity from the first frame of the cue
            else:
                e = 1 - (1 - k) ** 2              # ease-out pop, never fades to nothing
                sc = 0.90 + 0.10 * e
                w2, h2 = max(1, int(lay.width * sc)), max(1, int(lay.height * sc))
                small = lay.resize((w2, h2), Image.BILINEAR)
                img.paste(small, (pos[0] + (lay.width - w2) // 2, pos[1] + (lay.height - h2) // 2), small)
            break
    return img

if __name__ == "__main__":
    if ARGS.stills:
        sd = os.path.dirname(os.path.abspath(OUT))
        for t in [float(x) for x in ARGS.stills.split(",")]:
            compose(int(t * FPS)).save(os.path.join(sd, f"still_{t:.2f}.png"))
        sys.exit(0)
    NF_ALL = NFRAMES * LOOP
    START = max(0, min(ARGS.start, NF_ALL))
    COUNT = NF_ALL - START if ARGS.frames <= 0 else min(ARGS.frames, NF_ALL - START)
    seg_dur = COUNT / FPS
    if ARGS.no_audio:
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-t", f"{seg_dur}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", "-an", OUT]
    else:
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-stream_loop", str(LOOP - 1), "-i", SRC,
               "-filter_complex", f"[1:a]apad=whole_dur={TOTAL * LOOP}[a]",
               "-map", "0:v", "-map", "[a]", "-t", f"{TOTAL * LOOP}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-profile:v", "high", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "160k", OUT]
    print(f"shard window: frames {START}..{START + COUNT - 1} of {NF_ALL}  ({seg_dur:.2f}s)", flush=True)
    t0 = time.time()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(START, START + COUNT):
        try:
            p.stdin.write(compose(fi % NFRAMES).tobytes())
        except BrokenPipeError:
            print("ffmpeg closed the pipe (reached -t duration); stopping writer", flush=True)
            break
        if fi % 60 == 0:
            print(f"  frame {fi - START}/{COUNT}  {time.time()-t0:.1f}s", flush=True)
    p.stdin.close()
    rc = p.wait()
    print(f"ffmpeg rc={rc} wall={time.time()-t0:.1f}s  frames={COUNT}  {W}x{H}@{FPS}")
