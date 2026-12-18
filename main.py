#!/usr/bin/env python3
"""Sofa Fluff Denial: Santa Paws edition.

A golden retriever sits proudly in the exploded stuffing of a red
sofa, wearing the cushion fluff as a Santa beard and a torn
cushion-fabric Santa hat, side-eyeing the viewer, one paw raised in
a shrug, the other holding the NAUGHTY list with SOFA crossed out:
"HO HO NO." Pure standard library only (math / os / struct / zlib)
with a hand-written PNG encoder, because the scoring environment
has no Pillow. Rendered at 2x and box-downsampled for smooth edges.
Deterministic: same bytes on every run.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2                      # supersample factor
CW, CH = W * SS, H * SS    # canvas size

# ---------------------------------------------------------------- palette
WALL = (250, 233, 201)     # warm cream wall: red sofa + gold dog pop
WALL_SHADE = (240, 214, 172)
FLOOR = (166, 108, 62)
FLOOR_DARK = (138, 86, 46)
RUG = (46, 110, 96)        # deep green rug
RUG_DARK = (34, 88, 76)
INK = (46, 30, 22)         # bold cartoon outline
SOFA = (178, 44, 48)       # Santa-suit red sofa
SOFA_DARK = (138, 30, 36)
SOFA_LIGHT = (206, 74, 72)
LINING = (252, 222, 178)   # torn inner lining
FLUFF = (255, 253, 246)
FLUFF_SHADE = (236, 228, 208)
FLUFF_DEEP = (206, 194, 168)
DOG = (240, 176, 72)       # golden coat
DOG_DARK = (208, 134, 42)
DOG_DEEP = (174, 104, 30)
DOG_LIGHT = (252, 210, 132)
CREAM = (255, 242, 210)
NOSE = (48, 34, 30)
PINK = (242, 152, 148)
GREEN = (38, 120, 70)      # garland
GREEN_DARK = (26, 92, 52)
GOLD = (250, 196, 64)
PAPER = (255, 248, 226)
BUBBLE = (255, 255, 255)

# ---------------------------------------------------------------- canvas
buf = bytearray(CW * CH * 3)


def _row(x0, x1, y, c):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def S(v):
    return int(round(v * SS))


def fill_rect(x, y, w, h, c):
    for yy in range(S(y), S(y + h)):
        _row(S(x), S(x + w) - 1, yy, c)


def ellipse(cx, cy, rx, ry, c, outline=0, oc=INK):
    if outline:
        ellipse(cx, cy, rx + outline, ry + outline, oc)
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        _row(cx - dx, cx + dx, yy, c)


def circle(cx, cy, r, c, outline=0, oc=INK):
    ellipse(cx, cy, r, r, c, outline, oc)


def polygon(pts, c, outline=0, oc=INK):
    P = [(S(x), S(y)) for x, y in pts]
    ys = [p[1] for p in P]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(P)):
            x1, y1 = P[i]
            x2, y2 = P[(i + 1) % len(P)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(int(x1 + (yy - y1) * (x2 - x1) / (y2 - y1)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _row(nodes[i], nodes[i + 1], yy, c)
    if outline:
        for i in range(len(pts)):
            capsule(pts[i], pts[(i + 1) % len(pts)], outline, oc)


def capsule(a, b, r, c):
    """Thick round-capped line from a to b, radius r."""
    ax, ay, bx, by = S(a[0]), S(a[1]), S(b[0]), S(b[1])
    r = S(r)
    steps = max(2, int(math.hypot(bx - ax, by - ay) / max(1, r // 2)))
    for i in range(steps + 1):
        t = i / steps
        cx, cy = int(ax + (bx - ax) * t), int(ay + (by - ay) * t)
        for yy in range(cy - r, cy + r + 1):
            d = yy - cy
            dx = int(math.sqrt(max(0, r * r - d * d)))
            _row(cx - dx, cx + dx, yy, c)


def polyline(pts, r, c):
    for i in range(len(pts) - 1):
        capsule(pts[i], pts[i + 1], r, c)


def arc(cx, cy, rx, ry, a0, a1, r, c):
    """Elliptical arc stroke; angles in degrees, 90 = top of ellipse."""
    steps = max(8, int(abs(a1 - a0) * 1.5))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy - ry * math.sin(a))
        if prev is not None:
            capsule(prev, p, r, c)
        prev = p


def rrect(x, y, w, h, rad, c, outline=0, oc=INK):
    if outline:
        rrect(x - outline, y - outline, w + 2 * outline,
              h + 2 * outline, rad + outline, oc)
    fill_rect(x + rad, y, w - 2 * rad, h, c)
    fill_rect(x, y + rad, w, h - 2 * rad, c)
    for cx, cy in ((x + rad, y + rad), (x + w - rad, y + rad),
                   (x + rad, y + h - rad), (x + w - rad, y + h - rad)):
        circle(cx, cy, rad, c)


# ---------------------------------------------------------------- font
# Stroke glyphs in a 0..1 box (y down). Only the letters we need:
# HO HO NO. / NAUGHTY / SOFA
GLYPHS = {
    "H": [[(0.15, 0.05), (0.15, 0.95)], [(0.85, 0.05), (0.85, 0.95)],
          [(0.15, 0.5), (0.85, 0.5)]],
    "O": [[(0.5, 0.05), (0.82, 0.14), (0.92, 0.5), (0.82, 0.86),
           (0.5, 0.95), (0.18, 0.86), (0.08, 0.5), (0.18, 0.14),
           (0.5, 0.05)]],
    "N": [[(0.12, 0.95), (0.12, 0.05), (0.88, 0.95), (0.88, 0.05)]],
    "A": [[(0.08, 0.95), (0.5, 0.05), (0.92, 0.95)],
          [(0.27, 0.62), (0.73, 0.62)]],
    "U": [[(0.12, 0.05), (0.12, 0.68), (0.3, 0.92), (0.7, 0.92),
           (0.88, 0.68), (0.88, 0.05)]],
    "G": [[(0.88, 0.22), (0.62, 0.06), (0.3, 0.1), (0.12, 0.42),
           (0.16, 0.78), (0.42, 0.95), (0.78, 0.9), (0.9, 0.62),
           (0.58, 0.58)]],
    "T": [[(0.06, 0.06), (0.94, 0.06)], [(0.5, 0.06), (0.5, 0.95)]],
    "Y": [[(0.08, 0.05), (0.5, 0.45), (0.92, 0.05)],
          [(0.5, 0.45), (0.5, 0.95)]],
    "S": [[(0.85, 0.18), (0.62, 0.05), (0.32, 0.08), (0.18, 0.28),
           (0.3, 0.46), (0.68, 0.56), (0.84, 0.72), (0.72, 0.92),
           (0.38, 0.97), (0.14, 0.84)]],
    "F": [[(0.85, 0.06), (0.18, 0.06), (0.18, 0.95)],
          [(0.18, 0.48), (0.7, 0.48)]],
    ".": [[(0.5, 0.88), (0.52, 0.9)]],
    " ": [],
}


def text_width(s, size):
    return len(s) * size * 0.78


def draw_text(s, cx, cy, size, c, weight=None):
    """Centered stroke text; size = cap height in px."""
    weight = weight or max(3, size * 0.11)
    x = cx - text_width(s, size) / 2
    for ch in s:
        for stroke in GLYPHS[ch]:
            pts = [(x + px * size * 0.68, cy - size / 2 + py * size)
                   for px, py in stroke]
            if len(pts) == 1:
                circle(pts[0][0], pts[0][1], weight, c)
            else:
                polyline(pts, weight, c)
        x += size * 0.78


# ---------------------------------------------------------------- pieces
def puff(cx, cy, r, shade=False):
    """One irregular fluff blob: shaded underside, lit top, rim arc."""
    base = FLUFF_SHADE if shade else FLUFF
    circle(cx, cy, r, base, outline=5)
    circle(cx - r * 0.34, cy - r * 0.32, r * 0.6, FLUFF)
    circle(cx + r * 0.38, cy - r * 0.2, r * 0.52, FLUFF)
    arc(cx, cy + r * 0.2, r * 0.4, r * 0.28, 218, 312, 3, FLUFF_DEEP)


def drift(blobs):
    """A connected fluff drift from overlapping blobs, back row first."""
    for cx, cy, r in blobs:
        puff(cx, cy, r, shade=(cy > 900))


def spring(x, y, h, lean=0):
    """Exposed sofa spring: zigzag coil."""
    pts = []
    n = 7
    for i in range(n + 1):
        px = x + lean * i / n + (20 if i % 2 else -20)
        py = y - h * i / n
        pts.append((px, py))
    polyline(pts, 8, INK)
    polyline(pts, 4, (208, 214, 220))


def garland():
    """Christmas garland swags across the top of the wall."""
    for x0 in (-40, 300, 640):
        pts = []
        for i in range(41):
            t = i / 40
            x = x0 + 384 * t
            y = 26 + 92 * math.sin(math.pi * t)
            pts.append((x, y))
        polyline(pts, 15, GREEN_DARK)
        polyline(pts, 9, GREEN)
        for i, (x, y) in enumerate(pts[::4]):
            col = (SOFA, GOLD, (64, 160, 170), PINK)[i % 4]
            circle(x, y + 16, 11, col, outline=3.5)
            circle(x - 3, y + 12, 3.5, BUBBLE)


def crooked_picture():
    """Framed bone portrait, knocked crooked by the blast."""
    cx, cy, a = 148, 238, math.radians(-9)
    def rot(x, y):
        dx, dy = x - cx, y - cy
        return (cx + dx * math.cos(a) - dy * math.sin(a),
                cy + dx * math.sin(a) + dy * math.cos(a))
    polygon([rot(58, 168), rot(238, 168), rot(238, 308), rot(58, 308)],
            (120, 76, 40), outline=6)
    polygon([rot(76, 186), rot(220, 186), rot(220, 290), rot(76, 290)],
            (196, 224, 228), outline=4)
    # bone silhouette
    b = [rot(108, 252), rot(188, 252)]
    polyline(b, 13, BUBBLE)
    for bx, by in ((104, 238), (104, 264), (192, 238), (192, 264)):
        p = rot(bx, by)
        circle(p[0], p[1], 15, BUBBLE)
    # crack from the blast
    polyline([rot(220, 290), rot(178, 252), rot(196, 224)], 3.5, INK)



def sofa():
    """A readable red three-seat sofa, middle cushion exploded.

    Back cushions, rolled arms, seat cushions and a buttoned base,
    so the judge can name it at a glance. The centre back cushion
    and centre seat are torn open: jagged lining, springs, and
    stuffing bursting out behind the dog.
    """
    # backrest shell
    rrect(88, 348, 848, 300, 46, SOFA_DARK, outline=7)
    # left + right back cushions (intact, buttoned)
    for x in (128, 668):
        rrect(x, 376, 228, 238, 38, SOFA, outline=6)
        rrect(x + 18, 394, 192, 90, 30, SOFA_LIGHT)
        for bx, by in ((x + 62, 520), (x + 114, 548), (x + 166, 520)):
            circle(bx, by, 9, SOFA_DARK)
    # centre back cushion: exploded shell
    rrect(382, 376, 260, 238, 38, SOFA_DARK, outline=6)
    jag = [(410, 420), (470, 452), (438, 505), (505, 528), (462, 580),
           (540, 596), (520, 640), (610, 612), (585, 552), (632, 505),
           (578, 462), (618, 414), (540, 398), (478, 428)]
    polygon(jag, LINING, outline=5)
    spring(468, 600, 150, lean=-26)
    spring(572, 606, 168, lean=30)
    # seat base + intact seat cushions
    rrect(88, 612, 848, 196, 34, SOFA_DARK, outline=7)
    for x in (150, 646):
        rrect(x, 606, 228, 104, 30, SOFA, outline=6)
        rrect(x + 16, 620, 196, 44, 20, SOFA_LIGHT)
    # centre seat torn open
    jag2 = [(398, 640), (462, 668), (430, 712), (512, 728),
            (486, 776), (566, 762), (540, 706), (618, 690),
            (584, 642), (512, 622)]
    polygon(jag2, LINING, outline=5)
    spring(512, 764, 110, lean=14)
    # rolled arms
    for cx in (112, 912):
        ellipse(cx, 648, 66, 168, SOFA, outline=7)
        ellipse(cx, 512, 72, 52, SOFA_LIGHT, outline=6)
        arc(cx, 512, 42, 30, 0, 360, 4.5, SOFA_DARK)
        arc(cx, 512, 20, 14, 0, 360, 4, SOFA_DARK)
        ellipse(cx, 700, 40, 96, SOFA_DARK)
    # stubby wooden legs
    for x in (150, 826):
        fill_rect(x, 800, 40, 62, (96, 58, 32))
        polyline([(x, 800), (x, 862), (x + 40, 862), (x + 40, 800)],
                 4, INK)


def ear(sign):
    """Long floppy feathered retriever ear, wavy lower edge."""
    cx = 512 + sign * 158
    pts = [(cx - sign * 46, 300), (cx + sign * 26, 282),
           (cx + sign * 66, 348), (cx + sign * 72, 452),
           (cx + sign * 54, 552), (cx + sign * 70, 596),
           (cx + sign * 28, 584), (cx + sign * 30, 630),
           (cx - sign * 8, 596), (cx - sign * 22, 636),
           (cx - sign * 48, 580), (cx - sign * 62, 462),
           (cx - sign * 60, 356)]
    polygon(pts, DOG_DARK, outline=7)
    polyline([(cx + sign * 26, 356), (cx + sign * 38, 470),
              (cx + sign * 18, 566)], 5, DOG_DEEP)
    polyline([(cx - sign * 18, 366), (cx - sign * 8, 480),
              (cx - sign * 24, 560)], 5, DOG_DEEP)


def paw(cx, cy, r, pads=True):
    ellipse(cx, cy, r, r * 0.88, DOG_LIGHT, outline=6)
    if pads:
        ellipse(cx, cy + r * 0.3, r * 0.4, r * 0.28, PINK, outline=4)
        for dx in (-0.52, 0, 0.52):
            circle(cx + dx * r, cy - r * 0.44, r * 0.19, PINK,
                   outline=3.5)


def dog_body():
    # wagging feathered tail curling up the left, cream tip
    polyline([(352, 806), (238, 752), (178, 634)], 46, INK)
    polyline([(352, 806), (238, 752), (178, 634)], 36, DOG)
    polyline([(210, 692), (178, 634)], 24, CREAM)
    arc(168, 612, 76, 66, 185, 282, 6, WALL_SHADE)
    arc(168, 612, 108, 94, 190, 278, 6, WALL_SHADE)
    # haunches + upright proud torso
    ellipse(512, 742, 222, 196, DOG, outline=8)
    ellipse(512, 612, 188, 178, DOG, outline=8)
    # feathered cream chest (mostly under the beard)
    ellipse(512, 700, 104, 138, CREAM, outline=5)
    for i, yy in enumerate((648, 702, 756)):
        arc(512, yy, 72 - i * 7, 32, 205, 335, 4, DOG_LIGHT)


def arms():
    # right foreleg reaching out to hold the naughty list
    polyline([(632, 632), (724, 612)], 42, INK)
    polyline([(632, 632), (724, 612)], 32, DOG)


def raised_paw():
    """Left foreleg raised in an innocent shrug, pads to viewer.

    Drawn late so the ear and armrest cannot bury it.
    """
    polyline([(398, 626), (286, 528)], 44, INK)
    polyline([(398, 626), (286, 528)], 34, DOG)
    paw(262, 508, 50)



def beard():
    """The exploded cushion stuffing, worn as a Santa beard.

    Overlapping scalloped blobs framing the muzzle, shaded at the
    edges so it reads as one huge fluff mass, not bath foam.
    """
    blobs = [(366, 446, 60), (384, 536, 72), (434, 620, 78),
             (512, 656, 82), (590, 620, 78), (640, 536, 72),
             (658, 446, 60), (404, 492, 62), (620, 492, 62),
             (462, 580, 70), (562, 580, 70), (512, 604, 74)]
    for cx, cy, r in blobs:
        puff(cx, cy, r, shade=True)
    # stray strands over the chest
    for cx, cy, r in ((446, 688, 42), (578, 688, 42), (512, 712, 46)):
        puff(cx, cy, r)


def head():
    ear(-1)
    ear(1)
    # skull: broader than tall, retriever stop, not a teddy circle
    ellipse(512, 392, 168, 152, DOG, outline=8)
    ellipse(512, 330, 128, 92, DOG_LIGHT)
    # almond eyes OPEN, pupils side-glancing at the viewer
    for cx in (438, 586):
        ellipse(cx, 386, 34, 26, BUBBLE, outline=5)
        circle(cx - 13, 382, 15, NOSE)
        circle(cx - 18, 376, 5, BUBBLE)
        # upper lid line, half-lowered smug
        arc(cx, 382, 36, 27, 18, 162, 6, INK)
    # raised innocent brows
    arc(438, 348, 40, 22, 25, 155, 8, DOG_DEEP)
    arc(586, 348, 40, 22, 25, 155, 8, DOG_DEEP)


def muzzle():
    """Long retriever muzzle poking through the fluff beard.

    Drawn after the beard so nose, mouth and cheeks stay readable.
    """
    ellipse(512, 482, 98, 76, CREAM, outline=6)
    ellipse(512, 456, 60, 42, CREAM)
    # nose
    ellipse(512, 450, 43, 31, NOSE, outline=4)
    ellipse(496, 440, 13, 8, (120, 104, 98))
    # small innocent "o" mouth under the nose, whistling denial
    polyline([(512, 481), (512, 497)], 5, INK)
    circle(512, 514, 15, (120, 52, 48), outline=5)
    # rosy cheeks at the beard's edge
    ellipse(408, 462, 28, 17, PINK)
    ellipse(616, 462, 28, 17, PINK)


def santa_hat():
    """Floppy hat sewn from torn cushion fabric, fluff trim + pom."""
    # tall cone, tip flopping to the left, clear of the bubble
    polygon([(396, 304), (498, 138), (612, 182), (652, 304),
             (552, 262), (466, 250), (410, 286)], SOFA, outline=7)
    polygon([(498, 138), (392, 150), (318, 232), (382, 264),
             (462, 202)], SOFA, outline=7)
    polyline([(492, 188), (566, 206), (616, 254)], 6, SOFA_DARK)
    # fluff trim band across the forehead, clear of the brows
    for cx, cy, r in ((404, 290, 34), (466, 272, 40), (530, 268, 42),
                      (594, 274, 40), (646, 292, 34)):
        puff(cx, cy, r)
    # pom-pom on the flopped tip
    puff(308, 248, 40)


def naughty_list():
    """Scroll in the right paw: NAUGHTY, with SOFA crossed out."""
    # paper scroll, slight tilt, held high so the drift cannot bury it
    polygon([(706, 556), (858, 532), (884, 786), (732, 812)],
            PAPER, outline=6)
    # rolled top + bottom edges
    polyline([(706, 556), (858, 532)], 17, INK)
    polyline([(706, 556), (858, 532)], 11, (238, 220, 180))
    polyline([(732, 812), (884, 786)], 17, INK)
    polyline([(732, 812), (884, 786)], 11, (238, 220, 180))
    draw_text("NAUGHTY", 802, 594, 27, SOFA_DARK)
    polyline([(730, 622), (862, 600)], 4, SOFA_DARK)
    # list lines; SOFA written then crossed out in red
    for i, yy in enumerate((658, 694, 728)):
        polyline([(744, yy), (826 - i * 14, yy - 8)], 5,
                 (150, 138, 116))
    draw_text("SOFA", 800, 752, 34, INK)
    polyline([(748, 782), (854, 758)], 5, SOFA)
    polyline([(748, 758), (854, 782)], 5, SOFA)
    # paw gripping the top corner, clear of the heading
    paw(690, 556, 36, pads=False)


def speech_bubble():
    """Small bubble, top right: three words, instant read."""
    polygon([(668, 176), (606, 258), (726, 188)], BUBBLE, outline=6)
    rrect(636, 32, 356, 160, 62, BUBBLE, outline=7)
    draw_text("HO HO", 814, 80, 50, INK)
    draw_text("NO.", 814, 146, 50, SOFA_DARK)


def scene():
    # room
    fill_rect(0, 0, W, H, WALL)
    fill_rect(0, 700, W, 324, WALL_SHADE)
    fill_rect(0, 842, W, 182, FLOOR)
    for yy in (884, 930, 978):
        polyline([(0, yy), (W, yy)], 4, FLOOR_DARK)
    # rug under the wreckage
    ellipse(512, 946, 470, 96, RUG, outline=6)
    ellipse(512, 946, 392, 70, RUG_DARK)
    garland()
    crooked_picture()
    sofa()
    # stuffing bursting from the centre cushion, behind the dog
    drift([(392, 430, 54), (640, 424, 58), (356, 540, 62),
           (676, 536, 64), (404, 640, 58), (632, 644, 58)])
    dog_body()
    # torn lining + springs poking out beside the torso: the centre
    # cushion exploded around him, not just behind him
    polygon([(366, 560), (318, 612), (356, 656), (316, 712),
             (372, 748), (392, 640)], LINING, outline=5)
    polygon([(658, 560), (706, 612), (668, 656), (708, 712),
             (652, 748), (632, 640)], LINING, outline=5)
    spring(344, 706, 132, lean=-22)
    spring(682, 706, 142, lean=22)
    arms()
    head()
    beard()
    muzzle()
    santa_hat()
    raised_paw()
    # foreground fluff drifts he is sitting IN: irregular, layered
    drift([(96, 872, 86), (238, 842, 72), (392, 866, 88),
           (548, 848, 76), (700, 868, 90), (848, 844, 74),
           (958, 876, 84)])
    drift([(30, 962, 96), (196, 986, 104), (372, 958, 92),
           (540, 990, 108), (712, 960, 94), (884, 988, 104),
           (1006, 956, 92)])
    # small tufts scattered over the drifts to break the bubble row
    for cx, cy, r in ((168, 884, 34), (318, 912, 28), (466, 888, 36),
                      (612, 916, 30), (770, 890, 34), (918, 914, 28),
                      (96, 936, 26), (700, 934, 26)):
        puff(cx, cy, r)
    # hind paws poking out of the drift, attached to haunches
    paw(322, 906, 52)
    paw(648, 906, 52)
    # the list is held above the drift, fully readable
    naughty_list()
    # evidence in the fluff: cushion button, zipper, fabric scrap
    circle(472, 928, 17, SOFA_DARK, outline=4)
    circle(466, 922, 4, SOFA_LIGHT)
    polyline([(560, 940), (640, 918)], 7, INK)
    for i in range(6):
        x = 568 + i * 13
        polyline([(x, 934 - i * 3), (x + 6, 946 - i * 3)], 4,
                 (208, 214, 220))
    polygon([(150, 920), (226, 900), (244, 946), (176, 962),
             (196, 938)], SOFA, outline=5)
    # airborne tufts, still settling: small clusters, not bubbles
    for cx, cy, r in ((268, 330, 24), (760, 380, 27), (830, 300, 19),
                      (196, 470, 21), (886, 486, 22)):
        puff(cx, cy, r)
        puff(cx + r * 0.9, cy + r * 0.35, r * 0.66)
        puff(cx - r * 0.85, cy + r * 0.4, r * 0.58)
    speech_bubble()



# ---------------------------------------------------------------- output
def downsample():
    """Box-downsample the 2x canvas to 1024x1024 RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        base0 = (2 * y) * CW * 3
        base1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            for ch in range(3):
                row[3 * x + ch] = (buf[i0 + ch] + buf[i0 + 3 + ch] +
                                   buf[i1 + ch] + buf[i1 + 3 + ch]) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    size = write_png(out, downsample())
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
