#!/usr/bin/env python3
"""A tiny flour-dusted kitchen robot proudly holds a hilariously lopsided
sourdough loaf. Draws a deterministic 1024x1024 PNG to /output/entry.png
using only Pillow shapes, supersampled 3x for smooth edges."""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

SS = 3                      # supersample factor
W = H = 1024
OUT = "/output/entry.png"

# Warm storybook palette
INK = (74, 50, 40)          # warm brown outline
CREAM = (255, 246, 232)
MINT = (127, 209, 192)
MINT_D = (84, 171, 156)
CORAL = (255, 122, 102)
CORAL_D = (232, 92, 76)
GOLD = (217, 142, 59)
GOLD_L = (242, 180, 92)
GOLD_D = (185, 106, 40)
WOOD = (184, 115, 71)
WOOD_D = (150, 88, 52)
FLOUR = (255, 253, 248)
TEAL_D = (43, 84, 84)


def sc(v):
    return v * SS


class Canvas:
    """Thin wrapper: all coordinates are in 1024-space."""

    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")

    def ellipse(self, box, fill=None, outline=None, width=1):
        b = [sc(v) for v in box]
        self.d.ellipse(b, fill=fill, outline=outline,
                       width=max(1, int(sc(width))))

    def rrect(self, box, radius, fill=None, outline=None, width=1):
        b = [sc(v) for v in box]
        self.d.rounded_rectangle(b, radius=sc(radius), fill=fill,
                                 outline=outline, width=max(1, int(sc(width))))

    def poly(self, pts, fill=None, outline=None, width=1):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline:
            self.d.line(p + [p[0]], fill=outline, width=max(1, int(sc(width))),
                        joint="curve")

    def line(self, pts, fill, width=1):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.line(p, fill=fill, width=max(1, int(sc(width))), joint="curve")
        r = sc(width) / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def arc(self, box, start, end, fill, width=1):
        b = [sc(v) for v in box]
        self.d.arc(b, start, end, fill=fill, width=max(1, int(sc(width))))

    def pieslice(self, box, start, end, fill):
        b = [sc(v) for v in box]
        self.d.pieslice(b, start, end, fill=fill)


def bezier(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def smooth_closed(pts, samples=14):
    """Catmull-Rom spline through pts, closed loop."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1 = pts[(i - 1) % n], pts[i]
        p2, p3 = pts[(i + 1) % n], pts[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    return out


def heart(cx, cy, s):
    pts = []
    for i in range(61):
        t = 2 * math.pi * i / 60
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy - y * s / 16))
    return pts


def star(cx, cy, r, fill_pts=True):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def background(cv):
    # Vertical warm gradient wall (built as a strip, then stretched)
    top, bot = (255, 233, 199), (255, 205, 155)
    strip = Image.new("RGB", (1, H))
    strip.putdata([tuple(int(top[k] + (bot[k] - top[k]) * y / H)
                         for k in range(3)) for y in range(H)])
    cv.img.paste(strip.resize((sc(W), sc(H))), (0, 0))
    # Soft halo behind the hero (blurred small, then scaled up)
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([140, 60, 960, 880],
                                 fill=(255, 248, 226, 165))
    halo = halo.filter(ImageFilter.GaussianBlur(28)).resize(
        (sc(W), sc(H)), Image.BICUBIC)
    cv.img.paste(halo, (0, 0), halo)
    cv.d = ImageDraw.Draw(cv.img, "RGBA")
    # Faint wall tiles, kept very quiet
    for x in range(0, W + 1, 128):
        cv.line([(x, 0), (x, 852)], (255, 220, 180, 90), 3)
    for y in range(0, 853, 128):
        cv.line([(0, y), (W, y)], (255, 220, 180, 90), 3)
    # Bunting in the top corners for a kitchen-party feel
    for (x0, x1) in ((-20, 330), (760, 1050)):
        rope = bezier((x0, 6), (x0 + (x1 - x0) * 0.3, 74),
                      (x0 + (x1 - x0) * 0.7, 74), (x1, 6))
        cv.line(rope, (196, 140, 96, 200), 4)
        cols = [CORAL, MINT, GOLD_L, (255, 170, 190)]
        for i in range(5):
            t = 0.12 + i * 0.19
            idx = int(t * (len(rope) - 1))
            x, y = rope[idx]
            cv.poly([(x - 24, y), (x + 24, y), (x, y + 46)],
                    fill=cols[i % 4] + (235,), outline=INK + (120,), width=2.5)


def counter(cv, rng):
    # Wooden counter the robot stands on
    cv.d.rectangle([0, sc(852), sc(W), sc(H)], fill=WOOD)
    cv.line([(0, 852), (W, 852)], WOOD_D, 7)
    cv.line([(0, 866), (W, 866)], (205, 140, 92), 5)
    for y in (918, 972):
        cv.line([(0, y), (W, y)], WOOD_D + (160,), 4)
    for _ in range(46):  # quiet wood grain
        x, y = rng.uniform(0, W - 90), rng.uniform(878, 1006)
        cv.line([(x, y), (x + rng.uniform(36, 90), y)], (160, 98, 58, 110), 3)
    # Spilled flour puddle + little footprints
    cv.ellipse([150, 886, 600, 944], fill=FLOUR + (150,))
    cv.ellipse([540, 900, 880, 950], fill=FLOUR + (120,))
    for (x, y, a) in ((250, 930, -18), (330, 952, 14), (610, 938, -10),
                      (700, 958, 16)):
        fp = Image.new("RGBA", (sc(70), sc(70)), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fp)
        fd.ellipse([sc(20), sc(8), sc(50), sc(52)], fill=(214, 196, 178, 190))
        fd.ellipse([sc(24), sc(52), sc(46), sc(66)], fill=(214, 196, 178, 190))
        fp = fp.rotate(a, resample=Image.BICUBIC, expand=False)
        cv.img.paste(fp, (int(sc(x)), int(sc(y))), fp)
    cv.d = ImageDraw.Draw(cv.img, "RGBA")


def flour_splat(cv, cx, cy, r, rng, alpha=235):
    pts = []
    for i in range(9):
        ang = 2 * math.pi * i / 9
        rad = r * rng.uniform(0.55, 1.15)
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang) * 0.8))
    cv.poly(smooth_closed(pts, 8), fill=FLOUR + (alpha,))
    for _ in range(5):
        x, y = cx + rng.uniform(-r, r) * 1.5, cy + rng.uniform(-r, r)
        rr = rng.uniform(2.5, 6)
        cv.ellipse([x - rr, y - rr, x + rr, y + rr], fill=FLOUR + (alpha,))


def puff(cv, cx, cy, r, alpha=200):
    for dx, dy, rr in ((-0.7, 0.15, 0.62), (0, -0.25, 0.85), (0.7, 0.15, 0.62),
                       (-0.35, 0.35, 0.55), (0.38, 0.35, 0.55)):
        cv.ellipse([cx + dx * r - rr * r, cy + dy * r - rr * r * 0.8,
                    cx + dx * r + rr * r, cy + dy * r + rr * r * 0.8],
                   fill=FLOUR + (alpha,))


def loaf_layer(rng):
    """The lopsided loaf on its board, drawn upright then tilted whole."""
    layer = Image.new("RGBA", (sc(720), sc(600)), (0, 0, 0, 0))
    cv = Canvas(layer)
    # Wooden board under the loaf
    cv.ellipse([28, 448, 692, 512], fill=WOOD_D, outline=INK, width=6)
    cv.ellipse([28, 440, 692, 504], fill=(205, 140, 92), outline=INK, width=6)
    cv.ellipse([90, 458, 630, 492], fill=(222, 162, 110, 160))
    # Hilariously lopsided silhouette: tall proud dome, long drooping snout
    blob = [(105, 452), (78, 368), (108, 272), (196, 186), (308, 148),
            (424, 168), (520, 222), (624, 316), (650, 398), (600, 448),
            (492, 462), (330, 466), (196, 462)]
    shape = smooth_closed(blob, 16)
    cv.poly(shape, fill=GOLD, outline=INK, width=7)
    # Shading clipped to the loaf
    mask = Image.new("L", layer.size, 0)
    ImageDraw.Draw(mask).polygon([(sc(x), sc(y)) for x, y in shape], fill=255)
    shade = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sd = Canvas(shade)
    sd.ellipse([60, 120, 470, 360], fill=GOLD_L + (150,))       # lit dome
    sd.ellipse([40, 380, 700, 560], fill=GOLD_D + (170,))       # baked base
    sd.ellipse([470, 250, 720, 500], fill=GOLD_D + (110,))      # droop shade
    small = shade.resize((shade.width // 3, shade.height // 3))
    shade = small.filter(ImageFilter.GaussianBlur(16)).resize(
        shade.size, Image.BICUBIC)
    layer.paste(shade, (0, 0), Image.composite(
        shade.split()[3], Image.new("L", layer.size, 0), mask))
    cv.d = ImageDraw.Draw(layer, "RGBA")
    cv.poly(shape, outline=INK, width=7)
    # Uneven score slashes, opening pale like real sourdough
    for (x, y, ln, bend) in ((196, 252, 118, 26), (300, 212, 138, 30),
                             (408, 226, 104, 24)):
        slash = bezier((x, y), (x + ln * 0.35, y - bend),
                       (x + ln * 0.7, y + bend * 0.4), (x + ln, y + bend))
        cv.line([(px, py + 7) for px, py in slash], GOLD_D + (200,), 17)
        cv.line(slash, (255, 231, 190), 15)
    # One big bubble crater low on the drooping snout, with a crack
    cv.ellipse([506, 372, 572, 424], fill=GOLD_D, outline=INK, width=5)
    cv.ellipse([520, 384, 558, 412], fill=(146, 82, 34))
    cv.arc([506, 372, 572, 424], 300, 80, GOLD_L, 7)
    cv.line([(560, 396), (596, 384), (618, 398)], GOLD_D, 6)
    # Flour dusting along the top
    for (x, y, r) in ((210, 196, 34), (320, 162, 42), (430, 186, 30),
                      (140, 262, 24), (520, 240, 22)):
        flour_splat(cv, x, y, r, rng, alpha=190)
    # A tiny victory flag planted in the peak, as if conquered
    cv.line([(306, 158), (292, 44)], WOOD_D, 7)
    flag = [(292, 44), (372, 58), (356, 82), (374, 104), (294, 96)]
    cv.poly(flag, fill=CORAL, outline=INK, width=5)
    cv.poly(star(326, 74, 17), fill=CREAM)
    # Steam hearts rising off the crust
    for (x, y, s, a) in ((492, 128, 30, 215), (566, 84, 23, 180),
                         (428, 78, 19, 160)):
        cv.poly(heart(x, y, s), fill=(255, 150, 150, a))
    return layer.rotate(-8, resample=Image.BICUBIC, expand=True)


def chef_hat(rng):
    layer = Image.new("RGBA", (sc(300), sc(230)), (0, 0, 0, 0))
    cv = Canvas(layer)
    for (x, y, r) in ((82, 104, 58), (150, 74, 68), (220, 104, 56),
                      (116, 122, 52), (190, 122, 52)):
        cv.ellipse([x - r, y - r, x + r, y + r], fill=FLOUR,
                   outline=INK, width=6)
    cv.rrect([52, 138, 252, 196], 20, fill=(255, 250, 240),
             outline=INK, width=6)
    cv.line([(52, 176), (252, 176)], (238, 220, 200), 6)
    flour_splat(cv, 150, 84, 30, rng, alpha=255)
    flour_splat(cv, 96, 168, 16, rng, alpha=255)
    return layer.rotate(14, resample=Image.BICUBIC, expand=True)


def thick_arm(cv, pts):
    cv.line(pts, INK, 50)
    cv.line(pts, MINT, 37)
    cv.line([(x - 6, y - 8) for x, y in pts], (168, 230, 216, 170), 11)


def robot(cv, rng):
    cx = 450
    # Soft shadow on the counter
    cv.ellipse([cx - 190, 838, cx + 200, 892], fill=(120, 70, 40, 110))
    # Legs: one planted, one up on tiptoe under the weight
    thick_arm(cv, [(408, 796), (392, 838)])
    thick_arm(cv, [(500, 796), (540, 826)])
    # Shoes
    cv.ellipse([330, 830, 448, 874], fill=CORAL, outline=INK, width=6)
    cv.ellipse([330, 830, 392, 874], fill=CREAM, outline=INK, width=5)
    shoe = Image.new("RGBA", (sc(140), sc(80)), (0, 0, 0, 0))
    sd = Canvas(shoe)
    sd.ellipse([8, 22, 132, 66], fill=CORAL, outline=INK, width=6)
    sd.ellipse([84, 22, 132, 66], fill=CREAM, outline=INK, width=5)
    shoe = shoe.rotate(24, resample=Image.BICUBIC, expand=True)
    cv.img.paste(shoe, (int(sc(492)), int(sc(806))), shoe)
    cv.d = ImageDraw.Draw(cv.img, "RGBA")
    # Knee-shake marks
    for (x, y) in ((352, 812), (566, 800)):
        cv.arc([x - 26, y - 26, x + 26, y + 26], 120, 240, INK + (170,), 5)
        cv.arc([x - 40, y - 40, x + 40, y + 40], 130, 230, INK + (110,), 5)
    # Arms reaching up to the board (hands drawn later, over the board)
    thick_arm(cv, [(368, 712), (302, 592), (301, 438)])
    thick_arm(cv, [(552, 712), (676, 618), (688, 492)])
    # Body: small and round, chest puffed out
    body = smooth_closed([(352, 700), (382, 652), (518, 652), (552, 700),
                          (566, 790), (520, 838), (386, 838), (340, 790)], 14)
    cv.poly(body, fill=MINT, outline=INK, width=7)
    cv.ellipse([352, 660, 470, 800], fill=(168, 230, 216, 120))
    # Apron with straps, pocket and a floury handprint
    cv.line([(396, 668), (420, 724)], CREAM, 17)
    cv.line([(508, 668), (486, 724)], CREAM, 17)
    apron = smooth_closed([(398, 716), (508, 716), (532, 826), (374, 826)], 10)
    cv.poly(apron, fill=(255, 250, 240), outline=INK, width=6)
    cv.rrect([424, 774, 484, 818], 12, fill=(255, 243, 226),
             outline=(220, 196, 172), width=4)
    cv.ellipse([486, 792, 514, 818], fill=(255, 255, 255, 235))
    for dx in (-11, -4, 4, 11):
        cv.ellipse([500 + dx - 5, 776, 500 + dx + 5, 798],
                   fill=(255, 255, 255, 235))
    cv.poly(heart(cx, 750, 22), fill=CORAL, outline=INK, width=4)
    flour_splat(cv, 378, 806, 20, rng)
    # Ear dials
    for ex in (292, 608):
        cv.ellipse([ex - 36, 524, ex + 36, 596], fill=CORAL,
                   outline=INK, width=6)
        cv.ellipse([ex - 16, 544, ex + 16, 576], fill=GOLD_L,
                   outline=INK, width=4)
    # Head shell and cream face
    cv.rrect([290, 425, 610, 698], 96, fill=MINT, outline=INK, width=7)
    cv.rrect([322, 452, 578, 672], 76, fill=CREAM, outline=INK, width=5)
    flour_splat(cv, 338, 486, 26, rng)
    flour_splat(cv, 566, 640, 18, rng)
    # Raised proud brows
    cv.arc([356, 492, 436, 548], 195, 335, INK, 9)
    cv.arc([466, 492, 546, 548], 205, 345, INK, 9)
    # Big eyes glancing up at the loaf
    for ex in (396, 506):
        cv.ellipse([ex - 31, 516, ex + 31, 596], fill=(52, 40, 36))
        cv.ellipse([ex - 20, 524, ex + 2, 550], fill=(255, 255, 255))
        cv.ellipse([ex + 8, 556, ex + 20, 572], fill=(255, 255, 255, 220))
    # Button nose, blush, flour on one cheek
    cv.ellipse([438, 580, 464, 602], fill=CORAL, outline=INK, width=4)
    cv.ellipse([336, 584, 398, 624], fill=(255, 150, 140, 150))
    cv.ellipse([504, 584, 566, 624], fill=(255, 150, 140, 150))
    flour_splat(cv, 362, 604, 15, rng, alpha=220)
    # Open proud grin with tongue and one tooth
    cv.pieslice([404, 592, 498, 678], 8, 172, fill=(122, 52, 44))
    cv.arc([404, 592, 498, 678], 8, 172, INK, 7)
    cv.ellipse([428, 632, 476, 664], fill=(255, 140, 150))
    cv.rrect([432, 606, 462, 630], 6, fill=(255, 255, 255))
    # One heroic sweat drop flying off
    drop = smooth_closed([(668, 532), (692, 576), (680, 604), (650, 604),
                          (640, 574)], 10)
    cv.poly(drop, fill=(140, 210, 240), outline=TEAL_D, width=4)
    cv.ellipse([654, 570, 668, 592], fill=(225, 246, 255, 220))


LETTERS = {
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "A": [[(0, 6), (2, 0), (4, 6)], [(1.1, 4), (2.9, 4)]],
    "-": [[(0.4, 3), (3.6, 3)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.4, 0), (4, 1.8), (4, 4.2),
                              (2.4, 6), (0, 6)]],
    "!": [[(2, 0), (2, 3.9)]],
}


def speech(cv):
    cv.poly([(252, 196), (338, 330), (196, 208)], fill=(255, 255, 255),
            outline=INK, width=6)
    cv.rrect([44, 84, 376, 216], 44, fill=(255, 255, 255),
             outline=INK, width=7)
    text, unit, x, y = "TA-DA!", 9.5, 72, 122
    for ch in text:
        for stroke in LETTERS[ch]:
            cv.line([(x + px * unit, y + py * unit) for px, py in stroke],
                    INK, 9)
        if ch == "!":
            cv.ellipse([x + 2 * unit - 6, y + 5.4 * unit - 6,
                        x + 2 * unit + 6, y + 5.4 * unit + 6], fill=CORAL)
        x += 4 * unit + 8


def props(cv, rng):
    # Rolling pin, bottom left
    pin = Image.new("RGBA", (sc(330), sc(110)), (0, 0, 0, 0))
    pd = Canvas(pin)
    pd.line([(26, 55), (76, 55)], WOOD_D, 20)
    pd.line([(254, 55), (304, 55)], WOOD_D, 20)
    pd.rrect([66, 26, 264, 84], 28, fill=(222, 170, 116),
             outline=INK, width=6)
    flour_splat(pd, 150, 52, 20, rng, alpha=200)
    pin = pin.rotate(9, resample=Image.BICUBIC, expand=True)
    cv.img.paste(pin, (int(sc(36)), int(sc(862))), pin)
    cv.d = ImageDraw.Draw(cv.img, "RGBA")
    # Bowl of flour, bottom right
    cv.ellipse([756, 806, 936, 884], fill=CORAL, outline=INK, width=6)
    cv.pieslice([756, 782, 936, 902], 0, 180, fill=CORAL_D)
    cv.arc([756, 782, 936, 902], 0, 180, INK, 6)
    cv.ellipse([772, 772, 920, 826], fill=FLOUR, outline=INK, width=5)
    cv.ellipse([806, 748, 888, 800], fill=FLOUR)
    flour_splat(cv, 846, 780, 22, rng, alpha=255)
    cv.line([(884, 770), (928, 726)], WOOD_D, 13)          # spoon handle
    cv.ellipse([912, 698, 952, 738], fill=(222, 170, 116),
               outline=INK, width=5)


def main():
    rng = random.Random(20261217)
    img = Image.new("RGB", (sc(W), sc(H)), (255, 233, 199))
    cv = Canvas(img)
    background(cv)
    counter(cv, rng)
    props(cv, rng)
    robot(cv, rng)
    # The loaf, tilted so its droop sags toward the floor
    loaf = loaf_layer(rng)
    img.paste(loaf, (int(sc(575 - loaf.width / SS / 2)),
                     int(sc(275 - loaf.height / SS / 2))), loaf)
    cv.d = ImageDraw.Draw(img, "RGBA")
    # Askew chef hat perched on one corner of the head, over the board edge
    hat = chef_hat(rng)
    hat = hat.resize((int(hat.width * 0.78), int(hat.height * 0.78)),
                     Image.BICUBIC)
    img.paste(hat, (int(sc(104)), int(sc(290))), hat)
    cv.d = ImageDraw.Draw(img, "RGBA")
    # Mittens gripping the front edge of the board
    for (hx, hy) in ((301, 423), (688, 477)):
        cv.ellipse([hx - 34, hy - 26, hx + 34, hy + 30], fill=CREAM,
                   outline=INK, width=6)
        for dx in (-18, 0, 18):
            cv.arc([hx + dx - 13, hy - 30, hx + dx + 13, hy + 8],
                   180, 360, INK, 5)
        flour_splat(cv, hx, hy + 4, 13, rng, alpha=220)
    # Flour puffs where the effort is happening
    puff(cv, 286, 470, 44, 170)
    puff(cv, 716, 528, 40, 160)
    puff(cv, 318, 866, 38, 150)
    puff(cv, 612, 868, 34, 140)
    # Wobble arcs off the drooping tip
    for r in (44, 72):
        cv.arc([856 - r, 406 - r, 856 + r, 406 + r], -58, 58,
               INK + (150,), 6)
    # Gold sparkles of triumph
    for (x, y, r) in ((150, 420, 22), (922, 250, 26), (876, 560, 20),
                      (128, 640, 18), (700, 140, 18)):
        cv.poly(star(x, y, r), fill=(255, 196, 64), outline=INK, width=3.5)
    speech(cv)
    # Drifting flour motes
    for _ in range(90):
        x, y = rng.uniform(30, 994), rng.uniform(40, 840)
        rr = rng.uniform(2, 5.5)
        cv.ellipse([x - rr, y - rr, x + rr, y + rr],
                   fill=(255, 255, 255, rng.randint(70, 170)))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.resize((W, H), Image.LANCZOS).save(OUT, "PNG", optimize=True)


if __name__ == "__main__":
    main()

