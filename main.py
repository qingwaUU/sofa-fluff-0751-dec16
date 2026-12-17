#!/usr/bin/env python3
"""Sofa Fluff Denial: the hero version.

A giant golden retriever sits proudly in a mountain of exploded sofa
cushion fluff, wearing a torn sofa-fabric cape, one paw on his chest
and the other presenting the wreckage: "I SAVED YOU FROM IT."
Pure standard library only (math / os / struct / zlib) with a
hand-written PNG encoder, because the scoring environment has no
Pillow. Rendered at 2x and box-downsampled for smooth edges.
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
WALL = (58, 34, 82)         # deep plum wall: gold + white pop on it
WALL_GLOW = (84, 52, 112)
WALL_DARK = (42, 24, 62)
FLOOR = (146, 92, 54)
FLOOR_DARK = (120, 72, 40)
INK = (43, 30, 24)          # bold cartoon outline
SOFA = (32, 140, 148)       # teal sofa wreckage
SOFA_DARK = (22, 104, 112)
SOFA_LIGHT = (72, 172, 176)
LINING = (250, 214, 170)    # torn inner lining
FLUFF = (255, 252, 244)
FLUFF_SHADE = (232, 226, 210)
FLUFF_DEEP = (205, 196, 176)
DOG = (238, 172, 70)        # golden coat
DOG_DARK = (205, 132, 42)
DOG_DEEP = (172, 102, 30)
DOG_LIGHT = (250, 206, 128)
CREAM = (255, 241, 208)
NOSE = (48, 34, 30)
PINK = (240, 150, 146)
CAPE = (214, 48, 52)
CAPE_DARK = (172, 34, 40)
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
# Stroke glyphs in a 0..1 box (y down). Only the letters we need.
GLYPHS = {
    "I": [[(0.5, 0.05), (0.5, 0.95)]],
    "S": [[(0.85, 0.18), (0.62, 0.05), (0.32, 0.08), (0.18, 0.28),
           (0.3, 0.46), (0.68, 0.56), (0.84, 0.72), (0.72, 0.92),
           (0.38, 0.97), (0.14, 0.84)]],
    "A": [[(0.08, 0.95), (0.5, 0.05), (0.92, 0.95)],
          [(0.27, 0.62), (0.73, 0.62)]],
    "V": [[(0.08, 0.05), (0.5, 0.95), (0.92, 0.05)]],
    "E": [[(0.85, 0.06), (0.18, 0.06), (0.18, 0.94), (0.85, 0.94)],
          [(0.18, 0.5), (0.72, 0.5)]],
    "D": [[(0.18, 0.95), (0.18, 0.05), (0.5, 0.05), (0.82, 0.28),
           (0.82, 0.72), (0.5, 0.95), (0.18, 0.95)]],
    "Y": [[(0.08, 0.05), (0.5, 0.45), (0.92, 0.05)],
          [(0.5, 0.45), (0.5, 0.95)]],
    "O": [[(0.5, 0.05), (0.82, 0.14), (0.92, 0.5), (0.82, 0.86),
           (0.5, 0.95), (0.18, 0.86), (0.08, 0.5), (0.18, 0.14),
           (0.5, 0.05)]],
    "U": [[(0.12, 0.05), (0.12, 0.68), (0.3, 0.92), (0.7, 0.92),
           (0.88, 0.68), (0.88, 0.05)]],
    "F": [[(0.85, 0.06), (0.18, 0.06), (0.18, 0.95)],
          [(0.18, 0.48), (0.7, 0.48)]],
    "R": [[(0.18, 0.95), (0.18, 0.05), (0.58, 0.05), (0.84, 0.24),
           (0.8, 0.46), (0.52, 0.54), (0.18, 0.54)],
          [(0.52, 0.54), (0.88, 0.95)]],
    "M": [[(0.08, 0.95), (0.08, 0.05), (0.5, 0.55), (0.92, 0.05),
           (0.92, 0.95)]],
    "T": [[(0.06, 0.06), (0.94, 0.06)], [(0.5, 0.06), (0.5, 0.95)]],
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
    """One connected fluff blob: shaded base, white top, ink rim arcs."""
    base = FLUFF_SHADE if shade else FLUFF
    circle(cx, cy, r, base, outline=5)
    circle(cx - r * 0.32, cy - r * 0.3, r * 0.62, FLUFF)
    circle(cx + r * 0.36, cy - r * 0.22, r * 0.55, FLUFF)
    arc(cx, cy + r * 0.1, r * 0.55, r * 0.42, 200, 320, 3.5, FLUFF_DEEP)


def spring(x, y, h, lean=0):
    """Exposed sofa spring: zigzag coil with ink outline feel."""
    pts = []
    n = 7
    for i in range(n + 1):
        px = x + lean * i / n + (22 if i % 2 else -22)
        py = y - h * i / n
        pts.append((px, py))
    polyline(pts, 9, INK)
    polyline(pts, 4.5, (205, 212, 218))


def torn_half(sign):
    """One splayed half of the exploded teal sofa. sign=-1 left.

    Reads as a sofa, not a box: rolled armrest on the outer end,
    curved backrest top, buttoned front panel, and a jagged tear on
    the inner edge with cream lining and stuffing bursting out.
    """
    cx = 512 + sign * 345
    # backrest + seat shell, leaning outward away from the blast
    pts = [(cx - sign * 55, 455), (cx + sign * 120, 425),
           (cx + sign * 175, 480), (cx + sign * 180, 800),
           (cx + sign * 90, 845), (cx - sign * 80, 825),
           (cx - sign * 105, 640), (cx - sign * 95, 520)]
    polygon(pts, SOFA, outline=7)
    # backrest top cushion, lighter
    polygon([(cx - sign * 55, 455), (cx + sign * 120, 425),
             (cx + sign * 168, 478), (cx + sign * 60, 520),
             (cx - sign * 88, 520)], SOFA_LIGHT, outline=5)
    # rolled armrest on the outer end
    ellipse(cx + sign * 148, 565, 52, 105, SOFA_DARK, outline=6)
    ellipse(cx + sign * 148, 490, 56, 42, SOFA_LIGHT, outline=6)
    arc(cx + sign * 148, 490, 34, 24, 0, 360, 4, SOFA_DARK)
    # seat front panel with button tufts
    polygon([(cx - sign * 95, 640), (cx + sign * 105, 625),
             (cx + sign * 100, 800), (cx - sign * 78, 818)],
            SOFA_DARK, outline=5)
    for bx, by in ((cx + sign * 30, 690), (cx + sign * 35, 760),
                   (cx - sign * 45, 725)):
        circle(bx, by, 10, SOFA_LIGHT)
    # stubby leg
    fill_rect(cx + sign * 105 - 16, 838, 32, 55, INK)


def tear(sign):
    """Stuffing bursting from the tear, drawn over the cape edge so
    the explosion reads in front of the hero, not behind him. The
    cream lining shows only as a thin jagged rim behind the puffs."""
    cx = 512 + sign * 345
    jag = [(cx - sign * 100, 560), (cx - sign * 55, 600),
           (cx - sign * 105, 645), (cx - sign * 50, 690),
           (cx - sign * 100, 735), (cx - sign * 58, 780),
           (cx - sign * 92, 812), (cx - sign * 120, 695),
           (cx - sign * 115, 595)]
    polygon(jag, LINING, outline=5)
    puff(cx - sign * 112, 600, 42)
    puff(cx - sign * 128, 702, 48)
    puff(cx - sign * 108, 790, 40, shade=True)


def cape():
    """Torn sofa-fabric hero cape fluttering behind the shoulders."""
    polygon([(405, 515), (205, 585), (140, 775), (235, 740),
             (275, 845), (385, 765), (435, 640)], CAPE, outline=7)
    polygon([(619, 515), (825, 575), (890, 745), (795, 725),
             (755, 835), (645, 750), (595, 635)], CAPE, outline=7)
    polyline([(400, 545), (285, 665), (290, 815)], 5, CAPE_DARK)
    polyline([(625, 545), (745, 655), (740, 805)], 5, CAPE_DARK)


def ear(sign):
    """Long wavy retriever ear: rounded, feathered lower edge."""
    cx = 512 + sign * 165
    pts = [(cx - sign * 42, 315), (cx + sign * 18, 292),
           (cx + sign * 58, 340), (cx + sign * 68, 440),
           (cx + sign * 55, 540), (cx + sign * 22, 598),
           (cx - sign * 18, 612), (cx - sign * 48, 565),
           (cx - sign * 58, 455), (cx - sign * 56, 365)]
    polygon(pts, DOG_DARK, outline=7)
    polyline([(cx + sign * 22, 365), (cx + sign * 34, 465),
              (cx + sign * 14, 555)], 5, DOG_DEEP)
    polyline([(cx - sign * 16, 375), (cx - sign * 6, 475),
              (cx - sign * 20, 550)], 5, DOG_DEEP)


def dog_body():
    # haunches + torso: one big proud pear
    ellipse(512, 720, 215, 205, DOG, outline=8)
    ellipse(512, 600, 185, 175, DOG, outline=8)
    # cream feathered chest
    ellipse(512, 665, 112, 150, CREAM, outline=5)
    for i, yy in enumerate((590, 645, 700, 755)):
        arc(512, yy, 78 - i * 6, 34, 205, 335, 4, DOG_LIGHT)
    # wagging feathered tail curling up the left side, cream tip
    polyline([(339, 790), (224, 720), (162, 600)], 44, INK)
    polyline([(339, 790), (224, 720), (162, 600)], 34, DOG)
    polyline([(196, 665), (162, 600)], 22, CREAM)
    arc(156, 585, 70, 62, 190, 285, 6, (255, 240, 200))
    arc(156, 585, 102, 92, 195, 280, 6, (255, 240, 200))


def paw(cx, cy, r, pads=True):
    ellipse(cx, cy, r, r * 0.88, DOG_LIGHT, outline=6)
    if pads:
        ellipse(cx, cy + r * 0.28, r * 0.42, r * 0.3, PINK, outline=4)
        for dx in (-0.52, 0, 0.52):
            circle(cx + dx * r, cy - r * 0.42, r * 0.2, PINK, outline=3.5)


def arms():
    # left arm (viewer left): paw pressed proudly to his chest
    capsule((395, 625), (465, 700), 40, INK)
    capsule((395, 625), (465, 700), 31, DOG)
    paw(478, 712, 46, pads=False)
    polyline([(452, 688), (470, 712)], 4, DOG_DEEP)
    polyline([(478, 682), (488, 708)], 4, DOG_DEEP)
    # right arm extended, palm up, presenting the wreckage
    capsule((630, 620), (760, 665), 40, INK)
    capsule((630, 620), (760, 665), 31, DOG)
    paw(792, 672, 52)


def dog_head():
    ear(-1)
    ear(1)
    # skull: broad retriever head, chin up
    ellipse(512, 420, 178, 168, DOG, outline=8)
    ellipse(512, 330, 140, 95, DOG)
    # forehead feather tuft, blended into the skull
    for dx, dy, r in ((-52, 262, 32), (0, 248, 38), (52, 262, 32)):
        circle(512 + dx, dy, r, DOG)
    arc(460, 262, 34, 30, 40, 160, 6, INK)
    arc(564, 262, 34, 30, 20, 140, 6, INK)
    circle(512, 272, 62, DOG)
    # long cream muzzle
    ellipse(512, 505, 105, 78, CREAM, outline=6)
    ellipse(512, 478, 78, 52, CREAM)
    # nose
    ellipse(512, 462, 42, 30, NOSE, outline=5)
    ellipse(497, 450, 13, 8, (120, 100, 95))
    # smug closed mouth: flat line with one upturned corner
    capsule((512, 492), (512, 522), 5, INK)
    arc(478, 505, 36, 26, 190, 330, 6, INK)
    arc(548, 500, 38, 30, 215, 355, 6, INK)
    # closed proud eyes: happy downward arcs, brows raised high
    arc(428, 408, 42, 30, 195, 345, 9, INK)
    arc(596, 408, 42, 30, 195, 345, 9, INK)
    arc(428, 352, 48, 26, 25, 155, 8, DOG_DEEP)
    arc(596, 352, 48, 26, 25, 155, 8, DOG_DEEP)
    # rosy cheeks
    ellipse(392, 478, 30, 18, PINK)
    ellipse(632, 478, 30, 18, PINK)
    # fluff tuft stuck on top of the head: the evidence
    puff(618, 252, 32)
    # cape clasp at the throat
    circle(512, 592, 20, CAPE, outline=5)
    circle(512, 592, 8, (255, 205, 80))


def fluff_mountain():
    """One huge connected stuffing mountain the hero sits in."""
    # back row, behind the dog's waist
    for cx, cy, r in ((150, 830, 95), (300, 855, 110), (724, 855, 110),
                      (874, 830, 95), (512, 880, 120)):
        puff(cx, cy, r, shade=True)
    # mid row
    for cx, cy, r in ((105, 905, 90), (255, 925, 105), (420, 940, 110),
                      (604, 940, 110), (769, 925, 105), (919, 905, 90)):
        puff(cx, cy, r)
    # front row spilling off the bottom edge
    for cx, cy, r in ((60, 985, 85), (230, 1005, 100), (512, 1015, 115),
                      (794, 1005, 100), (964, 985, 85)):
        puff(cx, cy, r, shade=True)
    # hind paws poking out of the fluff
    paw(352, 905, 56)
    paw(672, 905, 56)
    # floating puffs still settling
    for cx, cy, r in ((120, 300, 30), (905, 265, 36), (845, 420, 26),
                      (165, 470, 24), (700, 180, 22), (300, 165, 26)):
        puff(cx, cy, r)


def speech_bubble():
    # tail down to the hero's head
    polygon([(415, 185), (500, 185), (512, 262)], BUBBLE, outline=6)
    rrect(102, 28, 820, 172, 66, BUBBLE, outline=7)
    draw_text("I SAVED YOU", 512, 80, 58, INK)
    draw_text("FROM IT.", 512, 148, 58, CAPE_DARK)


def scene():
    # wall + floor
    fill_rect(0, 0, W, 800, WALL)
    fill_rect(0, 800, W, H - 800, FLOOR)
    for yy in (852, 912, 972):
        fill_rect(0, yy, W, 5, FLOOR_DARK)
    fill_rect(0, 792, W, 10, WALL_DARK)
    # hero glow behind the dog
    circle(512, 560, 400, WALL_GLOW)
    circle(512, 560, 320, (104, 66, 132))
    # wreckage halves
    torn_half(-1)
    torn_half(1)
    # hero
    cape()
    dog_body()
    dog_head()
    # springs + tears burst at the cape edges, arms in front of them
    spring(252, 665, 175, lean=-45)
    spring(772, 665, 175, lean=45)
    tear(-1)
    tear(1)
    arms()
    # the mountain he sits in (front layers over his waist)
    fluff_mountain()
    # a torn cushion corner still in the fluff, front left
    polygon([(148, 892), (232, 862), (258, 902), (214, 940),
             (162, 928), (176, 908)], SOFA, outline=5)
    polyline([(176, 908), (214, 940)], 4, LINING)
    circle(205, 900, 8, SOFA_LIGHT)
    speech_bubble()


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    size = write_png(out, downsample())
    print(f"wrote {out} ({size} bytes)")


if __name__ == "__main__":
    main()
