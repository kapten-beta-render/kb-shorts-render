#!/usr/bin/env python3
"""The nine sections of the WhatsApp/storage film, drawn on the film kit.

Everything inside a section is drawn into one transparent layer (the driver
opens it), so alpha-carrying shapes blend instead of punching holes.
Animation times below are seconds from the start of the section.
"""
from PIL import Image, ImageDraw

import wa_kit as k
from wa_kit import (AMBER, AMBER_HI, CYAN, GREEN, GREY, INK, PALE, RED,
                    SCREEN_GREY, SCREEN_INK, W, H)

STEPS = ["التنزيل التلقائي", "إدارة المساحة", "الجروبات", "الاستوديو", "الكاش"]


def _p(f, n, a=0.0, b=1.0):
    """Progress between a and b seconds into the section."""
    return k.seg(f / float(k.FPS), a, b)


# ------------------------------------------------------------------ sec 1
def sec1(img, f, n):
    k.headline(img, ["موبايلك بيقولك", "المساحة على الآخر؟"], y=200, size=92,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    k.subline(img, "والحقيقة إن اللي واخدها مش صورك.", y=520, size=42,
              alpha=_p(f, n, 0.8, 1.4))
    k.subline(img, "واتساب واخد نص المساحة من غير ما تحس.", y=586, size=42,
              color=GREY, alpha=_p(f, n, 1.6, 2.2))

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "معلومات التطبيق")
    d = k._d(img)
    d.rounded_rectangle([k.PX0 + 220, y + 4, k.PX0 + 340, y + 124], radius=30,
                        fill=(37, 211, 102, 255))
    k.text(img, "W", k.ui(56), (k.PX0 + 280, y + 26), (255, 255, 255), align="c")
    k.text(img, "واتساب", k.ui(36), (k.PX0 + 280, y + 136), SCREEN_INK, align="c")
    k.text(img, "الإصدار 2.24.12", k.ui(24), (k.PX0 + 280, y + 182), SCREEN_GREY, align="c")
    yy = y + 226
    k.sizebar(img, yy, "المساحة المستخدمة", "", 0.82, h=22)
    fig = _p(f, n, 2.4, 3.6)
    k.text(img, "12.4", k.num(96), (k.PX0 + 300, yy + 76), AMBER,
           align="c", alpha=fig, glow=5, glow_col=AMBER)
    k.text(img, "جيجا", k.ui(40), (k.PX0 + 300, yy + 188), SCREEN_GREY, align="c", alpha=fig)
    k.srow(img, yy + 260, "البيانات", right_txt="12.0 جيجا", alpha=_p(f, n, 3.8, 4.6))
    k.srow(img, yy + 356, "الكاش", right_txt="412 ميجا", alpha=_p(f, n, 4.4, 5.2))


# ------------------------------------------------------------------ sec 2
def sec2(img, f, n):
    k.headline(img, ["ليه واتساب", "بيكبر كده؟"], y=200, size=92,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    for i, (lab, col) in enumerate(() if k.PORTRAIT else
                                   (("صور", CYAN), ("فيديوهات", AMBER), ("رسايل صوتية", GREEN))):
        a = _p(f, n, 1.0 + i * 0.9, 1.7 + i * 0.9)
        k.callout(img, lab, 120, 470 + i * 118, w=330, alpha=a, color=col, size=36,
                  align="c")

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "التخزين")
    q = _p(f, n, 1.0, 9.0)
    d = k._d(img)
    x0, x1 = k.PX0 + 34, k.PX1 - 34
    d.rounded_rectangle([x0, y + 34, x1, y + 84], radius=25, fill=(232, 236, 243, 255))
    fillw = (x1 - x0) * (0.35 + 0.55 * q)
    d.rounded_rectangle([x1 - fillw, y + 34, x1, y + 84], radius=25,
                        fill=(AMBER if q < 0.95 else RED) + (255,))
    pct = "%d%%" % int(35 + 55 * q)
    ph = k.ink_h(pct, k.num(56))
    k.tink(img, pct, k.num(56), (x1 - 6, y + 96), AMBER, align="r", glow=3, glow_col=AMBER)
    k.tink(img, "من مساحة الموبايل", k.ui(28), (x1 - 6, y + 96 + ph + 30), SCREEN_GREY,
           align="r")
    for i in range(6):
        t = _p(f, n, 1.6 + i * 0.35, 2.2 + i * 0.35)
        if t <= 0:
            continue
        tx = k.PX0 + 80 + (i % 3) * 150
        ty = y + 250 + (i // 3) * 150
        yy = ty + (1 - t) * 40
        col = (60, 78, 104) if i % 2 else (46, 120, 190)
        d.rounded_rectangle([tx, yy, tx + 118, yy + 118], radius=18, fill=col + (int(255 * t),))
        d.polygon([(tx + 44, yy + 46), (tx + 82, yy + 78), (tx + 44, yy + 92)],
                  fill=(255, 255, 255, int(220 * t)))
    k.text(img, "كل جروب فيه فيديوهات", k.ui(32), (k.PX0 + 280, y + 566), SCREEN_INK,
           align="c", alpha=_p(f, n, 6.0, 6.8))
    k.text(img, "بيكبر كل يوم شوية", k.ui(32), (k.PX0 + 280, y + 618), SCREEN_GREY,
           align="c", alpha=_p(f, n, 7.0, 7.8))


# ------------------------------------------------------------------ sec 3
def sec3(img, f, n):
    k.headline(img, ["تاني خطوة:", "إدارة المساحة"], y=180, size=80,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    k.steplist(img, STEPS, active=2, y=500, size=40, alpha=_p(f, n, 0.6, 1.4))

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "إدارة مساحة التخزين")
    k.text(img, "12.4 جيجا مستخدمة", k.ui(28), (k.PX1 - 34, y + 6), SCREEN_GREY, align="r")
    k.chips(img, y + 50, ["الأكبر", "الأحدث", "الحجم"], active=0,
            alpha=_p(f, n, 0.8, 1.4))
    yy = y + 126
    rows = [("عيلة الشغل", "2.4 جيجا"), ("أصحاب الكلية", "1.8 جيجا"),
            ("أحمد", "1.1 جيجا"), ("جروب العيلة", "980 ميجا"),
            ("مروة", "640 ميجا")]
    tapf = _p(f, n, 4.2, 4.9)
    gone = _p(f, n, 5.6, 6.8)
    for i, (name, size) in enumerate(rows):
        a = _p(f, n, 1.2 + i * 0.45, 1.8 + i * 0.45)
        al = a * (1.0 - gone) if i == 0 else a
        if al <= 0:
            continue
        k.srow(img, yy, name, sub=size, alpha=al, h=96, icon=True)
        if i == 0 and 0 < tapf < 1:
            k.tap(img, k.PX0 + 300, yy + 48, tapf)
        yy += 96
    if gone > 0:
        k.text(img, "امسح اللي مش محتاجه", k.ui(32), (k.PX0 + 280, yy + 24), AMBER,
               align="c", alpha=gone)


# ------------------------------------------------------------------ sec 4
def sec4(img, f, n):
    k.headline(img, ["أول خطوة:", "التنزيل التلقائي"], y=180, size=80,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    k.steplist(img, STEPS, active=1, y=500, size=40, alpha=_p(f, n, 0.6, 1.4))

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "التنزيل التلقائي")
    cols = ["بيانات", "واي فاي", "تجوال"]
    d = k._d(img)
    x0 = k.PX0 + 40
    cw = 118
    for c, lab in enumerate(cols):
        k.text(img, lab, k.ui(24), (x0 + c * cw + 32, y + 6), SCREEN_GREY, align="c",
               alpha=_p(f, n, 0.6, 1.2))
    types = ["صور", "رسايل صوتية", "فيديوهات", "مستندات"]
    yy = y + 60
    for r, tname in enumerate(types):
        rowa = _p(f, n, 1.0 + r * 0.45, 1.6 + r * 0.45)
        k.text(img, tname, k.ui(28), (k.PX1 - 30, yy + 14), SCREEN_INK, align="r", alpha=rowa)
        for c in range(3):
            on = 1.0
            if r == 2:
                off = _p(f, n, 4.2 + c * 0.9, 4.9 + c * 0.9)
                on = 1.0 - off
            k.toggle(img, x0 + c * cw, yy + 6, on, alpha=rowa, w=66, h=40)
        d.line([(x0, yy + 88), (k.PX1 - 30, yy + 88)],
               fill=(228, 232, 240, int(255 * rowa)), width=2)
        yy += 108
    k.callout(img, "شيل علامة الفيديوهات من التلاتة", k.PX0 + 30, k.PY1 - 232, w=490,
              alpha=_p(f, n, 7.0, 7.8), size=28, h=88)
    k.text(img, "ظهور الوسائط مش بيوفر مساحة", k.ui(26), (k.PX0 + 280, k.PY1 - 116),
           SCREEN_GREY, align="c", alpha=_p(f, n, 9.0, 9.8))


# ------------------------------------------------------------------ sec 5
def sec5(img, f, n):
    k.headline(img, ["تالت خطوة:", "الجروبات"], y=180, size=80,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    k.steplist(img, STEPS, active=3, y=500, size=40, alpha=_p(f, n, 0.6, 1.4))

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "إدارة مساحة التخزين")
    k.chips(img, y + 2, ["الأكبر", "الأحدث"], active=0, alpha=_p(f, n, 0.8, 1.4))
    yy = y + 74
    rows = [("جروب العيلة", "3.6 جيجا"), ("أصحاب الكلية", "1.8 جيجا"),
            ("شغل", "1.2 جيجا")]
    for i, (nm, sz) in enumerate(rows):
        a = _p(f, n, 1.2 + i * 0.4, 1.8 + i * 0.4)
        k.srow(img, yy, nm, sub=sz, alpha=a, h=92, icon=True, hot=(i == 0))
        yy += 92
    gy = yy + 16
    k.text(img, "وسائط الجروب", k.ui(28), (k.PX1 - 30, gy), SCREEN_INK, align="r",
           alpha=_p(f, n, 2.6, 3.4))
    gy += 50
    d = k._d(img)
    vanish = _p(f, n, 6.0, 7.6)
    for i in range(6):
        tx = k.PX0 + 34 + (i % 3) * 150
        ty = gy + (i // 3) * 132
        a = _p(f, n, 3.0 + i * 0.2, 3.6 + i * 0.2)
        if i in (0, 1):
            a *= (1.0 - vanish)
        if a <= 0:
            continue
        d.rounded_rectangle([tx, ty, tx + 130, ty + 118], radius=14,
                            fill=((52, 66, 92) if i % 2 else (40, 96, 150)) + (int(255 * a),))
        d.polygon([(tx + 48, ty + 42), (tx + 92, ty + 72), (tx + 48, ty + 88)],
                  fill=(255, 255, 255, int(200 * a)))


# ------------------------------------------------------------------ sec 6
def sec6(img, f, n):
    k.headline(img, ["رابع خطوة:", "الاستوديو"], y=180, size=80,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    k.steplist(img, STEPS, active=4, y=500, size=40, alpha=_p(f, n, 0.6, 1.4))

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "الاستوديو")
    k.chips(img, y + 2, ["الصور", "الألبومات"], active=1, alpha=_p(f, n, 0.6, 1.2))
    yy = y + 74
    albums = [("WhatsApp Images", "12.4 جيجا"), ("WhatsApp Videos", "8.2 جيجا")]
    for i, (nm, sz) in enumerate(albums):
        a = _p(f, n, 1.0 + i * 0.45, 1.6 + i * 0.45)
        k.srow(img, yy, nm, sub=sz, alpha=a, h=92, icon=True, hot=(i == 0))
        yy += 92
    gy = yy + 18
    d = k._d(img)
    vanish = _p(f, n, 6.4, 8.0)
    for i in range(6):
        tx = k.PX0 + 34 + (i % 3) * 150
        ty = gy + (i // 3) * 132
        a = _p(f, n, 2.4 + i * 0.18, 3.0 + i * 0.18)
        if i in (1, 3, 4):
            a *= (1.0 - 0.86 * vanish)
        if a <= 0:
            continue
        d.rounded_rectangle([tx, ty, tx + 130, ty + 118], radius=14,
                            fill=((52, 66, 92) if i % 2 else (40, 96, 150)) + (int(255 * a),))
        d.polygon([(tx + 48, ty + 42), (tx + 92, ty + 72), (tx + 48, ty + 88)],
                  fill=(255, 255, 255, int(200 * a)))
    k.callout(img, "امسح من الألبوم اللي مش محتاجه", k.PX0 + 30, k.PY1 - 176, w=500,
              alpha=_p(f, n, 8.2, 9.0), size=27, h=84)
    k.text(img, "الملف واحد، مش نسختين", k.ui(26), (k.PX0 + 280, k.PY1 - 76),
           SCREEN_GREY, align="c", alpha=_p(f, n, 9.4, 10.2))


# ------------------------------------------------------------------ sec 7
def sec7(img, f, n):
    k.headline(img, ["خامس خطوة:", "الكاش مش البيانات"], y=180, size=76,
               p=_p(f, n, 0.0, 0.7), amber_from=1)
    k.steplist(img, STEPS, active=5, y=520, size=40, alpha=_p(f, n, 0.6, 1.4))

    k.phone(img, alpha=_p(f, n, 0.0, 0.4))
    k.status_bar(img)
    y = k.app_bar(img, "واتساب - التخزين")
    d = k._d(img)
    yy = y + 24
    k.text(img, "412 ميجا", k.ui(60), (k.PX0 + 280, yy + 4), SCREEN_INK, align="c",
           alpha=_p(f, n, 0.6, 1.2))
    k.text(img, "ذاكرة التخزين المؤقت", k.ui(26), (k.PX0 + 280, yy + 84), SCREEN_GREY,
           align="c", alpha=_p(f, n, 0.6, 1.2))
    tap1 = _p(f, n, 3.2, 3.9)
    hot = 0 < tap1 < 1
    k.button(img, k.PX0 + 280, yy + 186, "مسح ذاكرة التخزين المؤقت", w=470, h=84,
             fill=(255, 240, 214) if hot else (243, 246, 250),
             fg=(150, 96, 12), alpha=_p(f, n, 1.2, 1.8), size=28)
    if hot:
        k.tap(img, k.PX0 + 280, yy + 186, tap1)
    k.button(img, k.PX0 + 280, yy + 300, "مسح البيانات", w=470, h=84,
             fill=(255, 232, 232), fg=(178, 32, 32), alpha=_p(f, n, 1.6, 2.2), size=28)
    wa = _p(f, n, 5.4, 6.2)
    if wa > 0:
        d.ellipse([k.PX0 + 56, yy + 270, k.PX0 + 100, yy + 314], fill=RED + (int(235 * wa),))
        k.text(img, "!", k.num(30), (k.PX0 + 78, yy + 274), (255, 255, 255), align="c", alpha=wa)
        k.callout(img, "ده بيمسح كل حاجة", k.PX0 + 34, yy + 404, w=490, alpha=wa,
                  color=RED, size=28, h=84)
    zero = _p(f, n, 8.0, 8.8)
    if zero > 0:
        k.text(img, "الكاش بقى صفر", k.ui(32), (k.PX0 + 280, yy + 528), GREEN,
               align="c", alpha=zero)


# ------------------------------------------------------------------ sec 8
def sec8(img, f, n):
    k.headline(img, ["الخلاصة في", "خمس خطوات"], y=130, size=76,
               p=_p(f, n, 0.0, 0.6), amber_from=1)
    rows = ["إدارة المساحة: رتب حسب الأكبر وابدأ من فوق",
            "التنزيل التلقائي: شيل الفيديوهات",
            "الجروبات: امسح وسائطها",
            "النسخة الاحتياطية: شيل الفيديوهات",
            "الكاش: من إعدادات الموبايل"]
    d = k._d(img)
    # rows must end above the caption band (two-line captions start at ~828)
    y0 = 474 if k.PORTRAIT else 300
    step = 130 if k.PORTRAIT else 100
    hgt = 112 if k.PORTRAIT else 88
    for i, s in enumerate(rows):
        a = _p(f, n, 0.8 + i * 1.7, 1.4 + i * 1.7)
        if a <= 0:
            continue
        yy = y0 + i * step
        rx = 1010 if k.PORTRAIT else 1160
        d.rounded_rectangle([130, yy, rx, yy + hgt], radius=24,
                            fill=(18, 24, 36, int(230 * a)),
                            outline=(255, 168, 38, int(70 * a)), width=2)
        k.check(img, 196, yy + hgt // 2, a)
        k.text(img, s, k.ui(30 if k.PORTRAIT else 38),
               ((rx - 26), yy + (hgt - (30 if k.PORTRAIT else 38)) // 2 - 6), PALE,
               align="r", alpha=a)
    if k.PORTRAIT:
        k.text(img, "خمسة في خمسة، مرة واحدة", k.ui(32), (1024, 1160), GREY,
               align="r", alpha=_p(f, n, 9.4, 10.2))


# ------------------------------------------------------------------ sec 9
def sec9(img, f, n):
    d = k._d(img)
    p = _p(f, n, 0.0, 0.8)
    cx = W / 2
    dy = 300 if k.PORTRAIT else 0
    s = 150 * (0.85 + 0.15 * k.ease(p))
    d.rounded_rectangle([cx - s / 2, 190 + dy - s / 2, cx + s / 2, 190 + dy + s / 2], radius=42,
                        fill=AMBER + (int(255 * p),))
    k.text(img, "K", k.num(96), (cx, 190 + dy - 60), (24, 18, 8), align="c", alpha=p)
    k.text(img, "KAPTEN BETA", k.num(56), (cx, 300 + dy), INK, align="c",
           alpha=_p(f, n, 0.6, 1.2))
    k.text(img, "اشترك في القناة", k.head(76), (cx, 396 + dy), AMBER_HI, align="c",
           alpha=_p(f, n, 1.4, 2.2), glow=5, glow_col=AMBER)
    k.text(img, "عشان الفيديو يوصلك أول ما ينزل", k.ui(36), (cx, 512 + dy), PALE, align="c",
           alpha=_p(f, n, 2.0, 2.8))
    a = _p(f, n, 3.2, 4.0)
    y0 = 566 + dy
    bh = 226 if k.PORTRAIT else 196
    if a > 0:
        d.rounded_rectangle([cx - (480 if k.PORTRAIT else 620), y0,
                             cx + (480 if k.PORTRAIT else 620), y0 + bh],
                            radius=34, fill=(18, 24, 36, int(235 * a)),
                            outline=AMBER + (int(210 * a),), width=3)
        k.text(img, "الفيديو الجاي", k.ui(28), (cx, y0 + 18), GREY, align="c", alpha=a)
        k.text(img, "ليه بطارية موبايلك بتخلص بسرعة؟",
               k.head(46 if k.PORTRAIT else 50), (cx, y0 + 60), PALE, align="c", alpha=a)
        k.text(img, "تلات أسباب، وإعداد واحد بيرجعلك ساعة كل يوم", k.ui(30),
               (cx, y0 + 134), AMBER_HI, align="c", alpha=a * 0.95)
    b = _p(f, n, 4.2, 5.0)
    if b > 0:
        # the caption runs across the bottom here; one short line only, kept
        # clear of the two-line caption zone
        k.text(img, "المشكلة مش إن المساحة بتتملي، المشكلة إنها بترجع.", k.ui(28),
               (cx, y0 + bh + 20), GREY, align="c", alpha=b)


SECTIONS = [sec1, sec2, sec4, sec3, sec5, sec6, sec7, sec8, sec9]
PILLS = [(1, "الهوك"), (1, "السبب"), (1, "التنزيل التلقائي"), (2, "إدارة المساحة"),
         (3, "الجروبات"), (4, "الاستوديو"), (5, "الكاش"),
         (5, "الخلاصة"), (5, "النهاية")]
