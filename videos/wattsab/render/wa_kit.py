#!/usr/bin/env python3
"""Kapten Beta film kit — landscape 1920x1080 @60.

Same visual language as the first film: near-black navy field with drifting
glints and curves, an orange accent, a white Android screen on the right, an
Arabic headline on the left, captions bottom-left with the last word boxed, and
an orange perimeter progress frame.

Every alpha-carrying shape is drawn into a transparent layer and composited
once (see `layer`). Drawing RGBA colours straight onto the canvas would replace
the pixel's alpha instead of blending, and the frame turns to mud.
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

W, H = 1920, 1080
PORTRAIT = False   # the vertical cut: no left column, the driver draws the headline
FPS = 60

INK = (255, 255, 255)
PALE = (222, 232, 246)
AMBER = (255, 168, 38)
AMBER_HI = (255, 214, 120)
GREY = (150, 163, 182)
DIM = (92, 104, 122)
GREEN = (72, 214, 160)
RED = (255, 96, 96)
CYAN = (86, 190, 255)

SCREEN_BG = (247, 249, 252)
SCREEN_INK = (22, 28, 38)
SCREEN_GREY = (128, 138, 152)
SCREEN_LINE = (228, 232, 240)
WA_GREEN = (37, 211, 102)

CUR = None          # current drawing layer, set by layer()
_F = {}


def font(path, size):
    key = (path, size)
    if key not in _F:
        _F[key] = ImageFont.truetype(path, size)
    return _F[key]


def head(size):
    return font(os.path.join(FONTS, "NotoKufiArabic-Black.ttf"), size)


def ui(size):
    return font(os.path.join(FONTS, "Cairo-SemiBold.ttf"), size)


def num(size):
    return font(os.path.join(FONTS, "NotoSans-Black.ttf"), size)


def kufam(size):
    return font(os.path.join(FONTS, "Kufam-Black.ttf"), size)


RTL = dict(direction="rtl", language="ar")


class Layer(object):
    def __init__(self, img):
        self.img = img
        self.l = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.l)

    def __enter__(self):
        global CUR
        self.prev = CUR
        CUR = self
        return self

    def __exit__(self, *a):
        global CUR
        CUR = self.prev
        self.img.alpha_composite(self.l)
        return False


def layer(img):
    return Layer(img)


def _d(img):
    return CUR.d if CUR is not None else ImageDraw.Draw(img)


def _surface(img):
    return CUR.l if CUR is not None else img


_INKC = {}


def ink(fnt, s):
    """True ink box of s (RTL, drawn at the origin): (dx0, dy0, dx1, dy1).

    getlength() under-measures shaped Arabic by about a tenth, so every box
    drawn around text is sized from this instead of from the advance.
    """
    key = (getattr(fnt, "path", ""), fnt.size, s)
    hit = _INKC.get(key)
    if hit is not None:
        return hit
    pad = 90
    # the canvas has to be roomier than the advance, or a long string is
    # clipped and its ink box comes back short
    w = int(fnt.getlength(s, **RTL) * 1.5) + 2 * pad
    h = int(fnt.size * 3.6) + 2 * pad
    tmp = Image.new("L", (max(w, 8), max(h, 8)), 0)
    ImageDraw.Draw(tmp).text((pad, pad), s, font=fnt, fill=255, **RTL)
    bb = tmp.getbbox()
    out = (0, 0, 0, 0) if bb is None else (bb[0] - pad, bb[1] - pad,
                                           bb[2] - pad, bb[3] - pad)
    _INKC[key] = out
    return out


def tw(text, fnt):
    b = ink(fnt, text)
    return float(b[2] - b[0])


def ink_h(text, fnt):
    b = ink(fnt, text)
    return float(b[3] - b[1])


def tink(img, s, fnt, xy, fill, align="l", alpha=1.0, glow=0.0, glow_col=None):
    """Draw s so its ink box lands where asked: left edge, right edge or centre
    at xy[0], ink top at xy[1]."""
    if not s or alpha <= 0:
        return
    b = ink(fnt, s)
    if align == "r":
        x = xy[0] - b[2]
    elif align == "c":
        x = xy[0] - (b[0] + b[2]) / 2.0
    else:
        x = xy[0] - b[0]
    text(img, s, fnt, (x, xy[1] - b[1]), fill, align="l", alpha=alpha,
         glow=glow, glow_col=glow_col)


def text(img, s, fnt, xy, fill, align="l", alpha=1.0, glow=0.0, glow_col=None):
    if not s or alpha <= 0:
        return
    d = _d(img)
    w = tw(s, fnt)
    x = xy[0] - (w if align == "r" else w / 2.0 if align == "c" else 0)
    col = (fill if len(fill) == 4 else fill + (255,))
    if alpha < 1.0:
        col = col[:3] + (int(col[3] * alpha),)
    if glow > 0:
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        gc = (glow_col or fill)[:3] + (int(170 * alpha),)
        dl.text((x, xy[1]), s, font=fnt, fill=gc, **RTL)
        lay = lay.filter(ImageFilter.GaussianBlur(glow))
        _surface(img).alpha_composite(lay)
    d.text((x, xy[1]), s, font=fnt, fill=col, **RTL)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def seg(f, start, end):
    if end <= start:
        return 1.0 if f >= end else 0.0
    return max(0.0, min(1.0, (f - start) / float(end - start)))


def acol(c, a):
    a = max(0.0, min(1.0, a))
    return c[:3] + (int(255 * a) if len(c) == 3 else int(c[3] * a),)


# ---------------------------------------------------------------- background
_FIELD = {}
_GLOW = {}
_VIG = {}


def _glow():
    if _GLOW:
        return _GLOW["img"]
    small = Image.new("RGBA", (480, 270), (0, 0, 0, 0))
    d = ImageDraw.Draw(small)
    d.ellipse([-60, 70, 540, 320], fill=(46, 104, 240, 118))
    d.rectangle([0, 70, 480, 140], fill=(46, 104, 240, 88))
    d.rectangle([0, 140, 480, 200], fill=(46, 104, 240, 52))
    d.ellipse([300, -40, 620, 120], fill=(255, 150, 40, 40))
    _GLOW["img"] = small.filter(ImageFilter.GaussianBlur(26)).resize((W, H), Image.LANCZOS)
    return _GLOW["img"]


def _field():
    if _FIELD:
        return
    rnd = random.Random(7)
    _FIELD["glints"] = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(1.6, 4.0),
                         rnd.uniform(0, 6.283)) for _ in range(90)]
    curves = []
    for _ in range(7):
        x0, y0 = rnd.uniform(0, W), rnd.uniform(0, H)
        x1, y1 = x0 + rnd.uniform(-420, 420), y0 + rnd.uniform(-260, 260)
        cx = (x0 + x1) / 2 + rnd.uniform(-160, 160)
        cy = (y0 + y1) / 2 + rnd.uniform(-120, 120)
        pts = []
        for i in range(17):
            t = i / 16.0
            pts.append(((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
                        (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1))
        curves.append((pts, rnd.uniform(0, 6.283)))
    _FIELD["curves"] = curves


def _vignette():
    if _VIG:
        return _VIG["img"]
    small = Image.new("L", (240, 135), 0)
    d = ImageDraw.Draw(small)
    d.ellipse([-40, -40, 280, 175], fill=255)
    m = small.filter(ImageFilter.GaussianBlur(24)).resize((W, H), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.putalpha(m.point(lambda v: int((255 - v) * 0.55)))
    _VIG["img"] = lay
    return lay


def bg_frame(f):
    _field()
    t = f / float(FPS)
    breath = 0.62 + 0.14 * math.sin(2 * math.pi * t / 6.0)
    img = Image.new("RGBA", (W, H), (4, 6, 12, 255))
    glow = _glow().copy()
    glow.putalpha(glow.getchannel("A").point(lambda v: int(v * breath)))
    img.alpha_composite(glow)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bx = W / 2 + 380 * math.sin(2 * math.pi * t / 11.0)
    d.rectangle([bx - 90, 0, bx + 90, H], fill=(120, 170, 255, 5))
    dx = 1.5 * math.sin(2 * math.pi * t / 7.0)
    dy = 1.5 * math.cos(2 * math.pi * t / 9.0)
    for gy in range(38, H, 76):
        for gx in range(38, W, 76):
            d.ellipse([gx + dx, gy + dy, gx + dx + 2.6, gy + dy + 2.6],
                      fill=(150, 190, 235, 34))
    for gx, gy, r, ph in _FIELD["glints"]:
        px = gx + 6 * math.sin(t * 0.9 + ph)
        py = gy + 6 * math.cos(t * 0.7 + ph)
        al = int(48 + 24 * math.sin(t * 1.3 + ph))
        d.ellipse([px - r, py - r, px + r, py + r], fill=(190, 225, 255, max(0, al)))
    for pts, ph in _FIELD["curves"]:
        al = int(20 + 8 * math.sin(t * 0.8 + ph))
        d.line(pts, fill=(120, 175, 255, max(0, al)), width=2)
    img.alpha_composite(lay)
    img.alpha_composite(_vignette())
    return img


# ------------------------------------------------------------------- chrome
BRAND = "KAPTEN BETA"


def brand(img, alpha=1.0, x=64, y=44):
    if alpha <= 0:
        return
    d = _d(img)
    f = num(30)
    text(img, BRAND, f, (x, y), INK, alpha=alpha)
    bw = tw(BRAND, f)
    ix = x + bw + 16
    d.rounded_rectangle([ix, y + 2, ix + 44, y + 46], radius=13, fill=acol(AMBER, alpha))
    text(img, "K", num(30), (ix + 22, y + 4), (24, 18, 8), align="c", alpha=alpha)


def pill(img, label, n, alpha=1.0, x=W - 64, y=44):
    if alpha <= 0:
        return
    d = _d(img)
    f = ui(34)
    fn = num(34)
    lw = tw(label, f)
    lh = ink_h(label, f)
    nh = ink_h(str(n), fn)
    padx, pady, gap, badge = 26, 15, 15, 44
    h = int(max(badge + 2 * pady, lh + 2 * pady))
    w = int(padx + badge + gap + lw + padx)
    x0 = x - w
    d.rounded_rectangle([x0, y, x, y + h], radius=h // 2,
                        fill=(20, 16, 10, int(235 * alpha)),
                        outline=acol(AMBER, 0.8 * alpha), width=2)
    by = y + (h - badge) / 2.0
    d.ellipse([x0 + padx, by, x0 + padx + badge, by + badge], fill=acol(AMBER, alpha))
    tink(img, str(n), fn, (x0 + padx + badge / 2.0, by + (badge - nh) / 2.0),
         (24, 18, 8), align="c", alpha=alpha)
    tink(img, label, f, (x - padx, y + (h - lh) / 2.0), PALE, align="r", alpha=alpha)


def progress(img, t, total, alpha=1.0):
    if alpha <= 0:
        return
    d = _d(img)
    ratio = max(0.0, min(1.0, t / max(1e-6, total)))
    inset = 13
    x0, y0, x1, y1 = inset, inset, W - inset, H - inset
    d.rounded_rectangle([x0, y0, x1, y1], radius=26, outline=acol(AMBER, 0.16 * alpha), width=3)
    per = 2 * ((x1 - x0) + (y1 - y0))
    filled = ratio * per
    segs = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
            ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    left = filled
    for (ax, ay), (bx, by) in segs:
        if left <= 0:
            break
        sl = abs(bx - ax) + abs(by - ay)
        q = min(1.0, left / sl)
        ex, ey = ax + (bx - ax) * q, ay + (by - ay) * q
        d.line([(ax, ay), (ex, ey)], fill=acol(AMBER, 0.9 * alpha), width=4)
        left -= sl
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=acol((255, 255, 255), 0.75 * alpha))


def _dashed_box(img, bx0, by0, bx1, by1, alpha=1.0):
    d = _d(img)
    step = 14
    col = acol(AMBER, 0.92 * alpha)
    x = bx0
    while x < bx1:
        d.line([(x, by0), (min(bx1, x + 7), by0)], fill=col, width=3)
        d.line([(x, by1), (min(bx1, x + 7), by1)], fill=col, width=3)
        x += step
    y = by0
    while y < by1:
        d.line([(bx0, y), (bx0, min(by1, y + 7))], fill=col, width=3)
        d.line([(bx1, y), (bx1, min(by1, y + 7))], fill=col, width=3)
        y += step


def word_active(words_t, t):
    """Index of the word being spoken at t seconds into the line."""
    if not words_t:
        return None
    t1 = words_t.get("t1") or []
    for k, e in enumerate(t1):
        if t < e:
            return k
    return len(t1) - 1


def caption_words(img, words, f, size, y, right, alpha, active=None,
                  padx=18, pady=13, maxw=1010, align="r", x_center=None):
    """One caption line drawn word by word, right-to-left.

    The whole line is always on screen; the word being spoken is tinted amber
    and boxed, and the box walks along the line with the voice. Words are drawn
    one at a time so the highlighted word shapes exactly like its neighbours
    (a word drawn alone over a full-line copy drifts).
    """
    space = max(6, int(size * 0.26))
    width = sum(tw(w, f) for w in words) + space * (len(words) - 1)
    if align == "r":
        x = right
    else:
        x = (x_center if x_center is not None else W / 2.0) + width / 2.0
    box = None
    for k, w in enumerate(words):
        ww = tw(w, f)
        if active is not None and k == active:
            tink(img, w, f, (x, y), AMBER, align="r", alpha=alpha)
            box = (x - ww - padx, x + padx, y - pady, y + ink_h(w, f) + pady)
        else:
            tink(img, w, f, (x, y), INK, align="r", alpha=alpha)
        x -= ww + space
    if box:
        _dashed_box(img, box[0], box[2], box[1], box[3], alpha)
    return width


def _wrap(words, f, maxw, size):
    space = max(6, int(size * 0.26))
    lines, cur = [], []
    for w in words:
        trial = cur + [w]
        width = sum(tw(x, f) for x in trial) + space * (len(trial) - 1)
        if cur and width > maxw:
            lines.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def caption(img, s, p=1.0, alpha=1.0, y=884, size=56, right=1096, maxw=1010,
            padx=18, pady=13, words_t=None, t=0.0):
    """Caption bottom-left, right-aligned, the spoken word boxed."""
    if not s or alpha <= 0:
        return
    words = s.split()
    f = ui(size)
    lines = _wrap(words, f, maxw, size)
    while len(lines) > 2 and size > 30:
        size -= 2
        f = ui(size)
        lines = _wrap(words, f, maxw, size)
    lead = int(size * 1.42)
    base = y - (len(lines) - 1) * lead
    alpha = alpha * ease(min(1.0, p * 1.8))
    if alpha <= 0:
        return
    act = word_active(words_t, t)
    if act is None:
        act = len(words) - 1
    k0 = 0
    for li, ln in enumerate(lines):
        a = act - k0 if 0 <= act - k0 < len(ln) else None
        caption_words(img, ln, f, size, base + li * lead, right, alpha, active=a,
                      padx=padx, pady=pady, maxw=maxw, align="r")
        k0 += len(ln)


def headline(img, lines, y=200, size=88, alpha=1.0, p=1.0, amber_from=1):
    if PORTRAIT:
        return
    f = head(size)
    for i, ln in enumerate(lines):
        q = ease(max(0.0, min(1.0, p * 1.6 - i * 0.25)))
        if q <= 0:
            continue
        col = AMBER_HI if i >= amber_from else INK
        dy = int((1 - q) * 26)
        tink(img, ln, f, (1024, y + i * int(size * 1.42) + dy), col, align="r",
             alpha=alpha * q, glow=10 if i >= amber_from else 0, glow_col=AMBER)


def subline(img, s, y, size=44, alpha=1.0, color=PALE, right=1024):
    if PORTRAIT or alpha <= 0:
        return
    tink(img, s, ui(size), (right, y), color, align="r", alpha=alpha)


def steplist(img, items, active=None, y=560, size=44, right=1024, alpha=1.0):
    if PORTRAIT or alpha <= 0:
        return
    d = _d(img)
    f = ui(size)
    fn = num(int(size * 0.82))
    yy = y
    for i, lab in enumerate(items):
        on = (active == i + 1)
        a = alpha * (1.0 if on else 0.55)
        cy = yy + size // 2
        d.ellipse([right - 44, cy - 22, right + 4, cy + 26],
                  fill=acol(AMBER, a) if on else (26, 34, 50, int(255 * a)))
        text(img, str(i + 1), fn, (right - 20, cy - 18), (20, 14, 6) if on else PALE,
             align="c", alpha=a)
        tink(img, lab, f, (right - 62, yy), PALE if on else GREY, align="r", alpha=a)
        yy += int(size * 1.36)
    return yy


# ------------------------------------------------------------------- phone
PX0, PY0, PX1, PY1 = 1188, 150, 1748, 1010


def phone(img, alpha=1.0):
    """The handset. Own layer, composited at once, so everything drawn on the
    white screen after this blends against the screen and not the field."""
    if alpha <= 0:
        return (PX0, PY0, PX1, PY1)
    with layer(img):
        d = _d(img)
        d.rounded_rectangle([PX0 - 14, PY0 - 14, PX1 + 14, PY1 + 14], radius=54,
                            fill=acol((9, 12, 20), alpha),
                            outline=acol((58, 74, 104), 0.8 * alpha), width=3)
        d.rounded_rectangle([PX0, PY0, PX1, PY1], radius=44, fill=acol(SCREEN_BG, alpha))
    return (PX0, PY0, PX1, PY1)


def status_bar(img, alpha=1.0):
    if alpha <= 0:
        return
    with layer(img):
        _status_bar(img, alpha)


def _status_bar(img, alpha):
    d = _d(img)
    f = num(24)
    text(img, "9:41", f, (PX0 + 34, PY0 + 18), SCREEN_INK, alpha=alpha)
    x = PX1 - 34
    for i in range(4):
        h = 6 + i * 5
        d.rectangle([x - 34 + i * 8, PY0 + 40 - h, x - 30 + i * 8, PY0 + 40],
                    fill=acol(SCREEN_INK, 0.85 * alpha))
    d.rounded_rectangle([x - 62, PY0 + 26, x - 44, PY0 + 40], radius=3,
                        outline=acol(SCREEN_INK, 0.8 * alpha), width=2)


def app_bar(img, title, alpha=1.0, y=None, back=True):
    if alpha <= 0:
        return (PY0 + 58 if y is None else y) + 62
    d = _d(img)
    y = PY0 + 58 if y is None else y
    tink(img, title, ui(40), (PX0 + 92, y), SCREEN_INK, align="l", alpha=alpha)
    if back:
        cx, cy = PX0 + 56, y + 26
        d.line([(cx + 12, cy - 16), (cx - 6, cy), (cx + 12, cy + 16)],
               fill=acol(SCREEN_INK, 0.9 * alpha), width=4)
    return y + 62


def srow(img, y, label, sub=None, alpha=1.0, h=104, icon=None, right_txt=None,
         chevron=True, hot=False, x0=None, x1=None):
    if alpha <= 0:
        return y + h
    d = _d(img)
    x0 = PX0 + 22 if x0 is None else x0
    x1 = PX1 - 22 if x1 is None else x1
    if hot:
        d.rounded_rectangle([x0 - 8, y - 6, x1 + 8, y + h + 6], radius=16,
                            fill=acol((255, 244, 226), alpha))
    if icon:
        cy = y + h / 2
        d.ellipse([x1 - 70, cy - 26, x1 - 18, cy + 26], fill=acol(WA_GREEN, alpha))
        d.rounded_rectangle([x1 - 60, cy - 14, x1 - 28, cy + 8], radius=7,
                            fill=acol((255, 255, 255), alpha))
        d.polygon([(x1 - 56, cy + 6), (x1 - 56, cy + 16), (x1 - 44, cy + 6)],
                  fill=acol((255, 255, 255), alpha))
        right = x1 - 88
    else:
        right = x1 - 10
    tink(img, label, ui(34), (right, y + (18 if sub else 30)), SCREEN_INK,
         align="r", alpha=alpha)
    if sub:
        tink(img, sub, ui(26), (right, y + 58), SCREEN_GREY, align="r", alpha=alpha)
    if right_txt:
        # mixed Arabic + digits: right-aligned runs shape correctly, left-aligned
        # ones stack the digits on top of the unit, so anchor it from its own width
        f = ui(30)
        tink(img, right_txt, f, (x0 + 46 + tw(right_txt, f), y + 34), SCREEN_GREY,
             align="r", alpha=alpha)
    if chevron:
        cx, cy = x0 + 12, y + h // 2
        d.line([(cx - 6, cy - 14), (cx + 8, cy), (cx - 6, cy + 14)],
               fill=acol(SCREEN_GREY, 0.85 * alpha), width=3)
    d.line([(x0, y + h), (x1, y + h)], fill=acol(SCREEN_LINE, alpha), width=2)
    return y + h


def toggle(img, x, y, state, alpha=1.0, w=96, h=54):
    if alpha <= 0:
        return
    d = _d(img)
    on = state > 0.5
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2,
                        fill=acol(WA_GREEN if on else (196, 202, 212), alpha))
    cx = x + w - h // 2 - 3 if on else x + h // 2 + 3
    d.ellipse([cx - h // 2 + 4, y + 4, cx + h // 2 - 4, y + h - 4],
              fill=acol((255, 255, 255), alpha))


def chips(img, y, labels, active=0, alpha=1.0, x_right=None):
    if alpha <= 0:
        return
    d = _d(img)
    f = ui(28)
    x = (PX1 - 22) if x_right is None else x_right
    for i, lab in enumerate(labels):
        w = tw(lab, f) + 44
        x0 = x - w
        on = (i == active)
        d.rounded_rectangle([x0, y, x, y + 54], radius=27,
                            fill=acol((255, 240, 214) if on else (255, 255, 255), alpha),
                            outline=acol(AMBER if on else SCREEN_LINE, alpha), width=2)
        tink(img, lab, f, (x0 + 22, y + (54 - ink_h(lab, f)) / 2.0),
             (150, 96, 12) if on else SCREEN_GREY, alpha=alpha)
        x = x0 - 12


def sizebar(img, y, label, size_txt, frac, alpha=1.0, color=AMBER, h=18):
    if alpha <= 0:
        return y + 46 + h + 26
    d = _d(img)
    x0, x1 = PX0 + 34, PX1 - 34
    tink(img, label, ui(30), (x1, y), SCREEN_INK, align="r", alpha=alpha)
    if size_txt:
        tink(img, size_txt, ui(28), (x0, y + 2), SCREEN_GREY, align="l", alpha=alpha)
    d.rounded_rectangle([x0, y + 46, x1, y + 46 + h], radius=h // 2,
                        fill=acol((232, 236, 243), alpha))
    d.rounded_rectangle([x1 - (x1 - x0) * frac, y + 46, x1, y + 46 + h], radius=h // 2,
                        fill=acol(color, alpha))
    return y + 46 + h + 26


def button(img, cx, cy, label, w=360, h=84, fill=AMBER, fg=(24, 18, 8), alpha=1.0, size=34):
    if alpha <= 0:
        return
    d = _d(img)
    f = ui(size)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h // 2,
                        fill=acol(fill, alpha))
    tink(img, label, f, (cx, cy - ink_h(label, f) / 2.0), fg, align="c", alpha=alpha)


def tap(img, cx, cy, p, alpha=1.0):
    if p <= 0 or p >= 1:
        return
    d = _d(img)
    r = 20 + 70 * p
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              outline=(255, 255, 255, int(200 * (1 - p) * alpha)), width=4)


def check(img, cx, cy, p, alpha=1.0, r=22):
    if p <= 0:
        return
    d = _d(img)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=acol(GREEN, alpha * p))
    q = max(0.0, min(1.0, (p - 0.35) / 0.65))
    if q > 0:
        d.line([(cx - 10, cy + 1), (cx - 3, cy + 9), (cx + 11, cy - 8)],
               fill=acol((255, 255, 255), alpha), width=5)


def callout(img, s, x, y, w=520, alpha=1.0, color=AMBER, size=34, h=None,
            padx=24, pady=18, align="r"):
    """Dark callout box sized around its measured text."""
    if alpha <= 0:
        return
    d = _d(img)
    f = ui(size)
    if h is None:
        h = int(ink_h(s, f) + 2 * pady)
    d.rounded_rectangle([x, y, x + w, y + h], radius=22,
                        fill=(20, 26, 38, int(240 * alpha)),
                        outline=acol(color, 0.9 * alpha), width=3)
    ty = y + (h - ink_h(s, f)) / 2.0
    if align == "c":
        tink(img, s, f, (x + w / 2.0, ty), PALE, align="c", alpha=alpha)
    else:
        tink(img, s, f, (x + w - padx, ty), PALE, align="r", alpha=alpha)


def arrow(img, p0, p1, p2, p=1.0, alpha=1.0, color=AMBER, width=5):
    if p <= 0:
        return
    d = _d(img)
    pts = []
    n = 24
    for i in range(n + 1):
        t = (i / float(n)) * ease(p)
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    if len(pts) > 1:
        d.line(pts, fill=acol(color, 0.9 * alpha), width=width, joint="curve")
    if p > 0.85:
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        ang = math.atan2(by - ay, bx - ax)
        L = 22
        for s in (-0.5, 0.5):
            d.line([(bx, by), (bx - L * math.cos(ang + s), by - L * math.sin(ang + s))],
                   fill=acol(color, 0.9 * alpha), width=width)
