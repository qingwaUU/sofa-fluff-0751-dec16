#!/usr/bin/env python3
"""Sofa Fluff Denial: Pairwise Image Judge.

A golden retriever sits proudly, chest out and chin up, in the middle of
an exploded sofa, looking away as if nothing at all has happened.
Pure standard library only (math / os / struct / zlib) with a hand-written
PNG encoder, because the scoring environment has no Pillow.
Deterministic: same bytes on every run.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
WALL_TOP = (250, 238, 214)
WALL_BOT = (243, 219, 178)
FLOOR_TOP = (196, 141, 92)
FLOOR_BOT = (158, 103, 62)
RUG = (178, 72, 62)
RUG_DARK = (148, 54, 48)
RUG_LINE = (232, 190, 130)
SOFA = (47, 128, 133)
SOFA_DARK = (33, 98, 104)
SOFA_LIGHT = (76, 158, 161)
SOFA_SHADOW = (24, 74, 80)
FLUFF = (255, 253, 248)
FLUFF_SHADE = (226, 224, 216)
FLUFF_LINE = (196, 194, 186)
DOG = (232, 170, 74)
DOG_DARK = (199, 130, 44)
DOG_DEEP = (168, 102, 32)
DOG_LIGHT = (248, 205, 125)
CREAM = (255, 240, 205)
NOSE = (46, 34, 30)
INK = (62, 42, 28)
PINK = (238, 150, 148)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, w=W, h=H):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i], self.px[i + 1], self.px[i + 2] = color
            else:
                a = alpha
                b = 1.0 - a
                self.px[i] = int(self.px[i] * b + color[0] * a)
                self.px[i + 1] = int(self.px[i + 1] * b + color[1] * a)
                self.px[i + 2] = int(self.px[i + 2] * b + color[2] * a)

    def fill_rect(self, x0, y0, x1, y1, color, alpha=1.0):
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h - 1, int(y1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.blend(x, y, color, alpha)

    def v_gradient(self, y0, y1, top, bottom):
        span = max(1, y1 - y0)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            t = (y - y0) / span
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t)
                          for c in range(3))
            base = y * self.w * 3
            row = bytes(color) * self.w
            self.px[base:base + self.w * 3] = row

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
        """Filled (optionally rotated) ellipse."""
        r = max(rx, ry)
        x0, x1 = int(cx - r - 1), int(cx + r + 1)
        y0, y1 = int(cy - r - 1), int(cy + r + 1)
        cosr, sinr = math.cos(rot), math.sin(rot)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = dx * cosr + dy * sinr
                v = -dx * sinr + dy * cosr
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self.blend(x, y, color, alpha)

    def ellipse_ring(self, cx, cy, rx, ry, thick, color, alpha=1.0,
                     rot=0.0, a0=0.0, a1=2 * math.pi):
        """Elliptical arc stroke, drawn as many small stamps."""
        steps = max(24, int(2 * math.pi * max(rx, ry) / 2))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            cosr, sinr = math.cos(rot), math.sin(rot)
            x = cx + ex * cosr - ey * sinr
            y = cy + ex * sinr + ey * cosr
            self.ellipse(x, y, thick / 2, thick / 2, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Scanline filled polygon."""
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if min(yy1, yy2) <= y < max(yy1, yy2):
                    t = (y - yy1) / (yy2 - yy1)
                    nodes.append(x1 + t * (x2 - x1))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                xa, xb = int(nodes[k]), int(nodes[k + 1])
                for x in range(xa, xb + 1):
                    self.blend(x, y, color, alpha)

    def thick_line(self, x1, y1, x2, y2, thick, color, alpha=1.0):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        thick / 2, color, alpha)

    def polyline(self, pts, thick, color, alpha=1.0):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], thick, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, rad, color, alpha=1.0):
        self.fill_rect(x0 + rad, y0, x1 - rad, y1, color, alpha)
        self.fill_rect(x0, y0 + rad, x1, y1 - rad, color, alpha)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.circle(cx, cy, rad, color, alpha)

    def rounded_rect_outline(self, x0, y0, x1, y1, rad, thick, color,
                             alpha=1.0):
        self.thick_line(x0 + rad, y0, x1 - rad, y0, thick, color, alpha)
        self.thick_line(x0 + rad, y1, x1 - rad, y1, thick, color, alpha)
        self.thick_line(x0, y0 + rad, x0, y1 - rad, thick, color, alpha)
        self.thick_line(x1, y0 + rad, x1, y1 - rad, thick, color, alpha)
        for cx, cy, a0 in ((x0 + rad, y0 + rad, math.pi),
                           (x1 - rad, y0 + rad, 1.5 * math.pi),
                           (x1 - rad, y1 - rad, 0.0),
                           (x0 + rad, y1 - rad, 0.5 * math.pi)):
            self.ellipse_ring(cx, cy, rad, rad, thick, color, alpha,
                              a0=a0, a1=a0 + 0.5 * math.pi)


class Rng:
    """Tiny deterministic LCG so fluff scatter never changes."""
    def __init__(self, seed=20261216):
        self.state = seed & 0x7FFFFFFF

    def next(self):
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return self.state / 0x7FFFFFFF

    def between(self, lo, hi):
        return lo + (hi - lo) * self.next()


def fluff_cloud(cv, cx, cy, scale, rng, puffs=9):
    """One cartoon cloud of sofa stuffing: shaded base, white top, outline."""
    blobs = []
    for _ in range(puffs):
        ang = rng.between(0, 2 * math.pi)
        dist = rng.between(0, 0.62) * scale
        bx = cx + math.cos(ang) * dist * 1.35
        by = cy + math.sin(ang) * dist * 0.62
        br = rng.between(0.30, 0.52) * scale
        blobs.append((bx, by, br))
    blobs.append((cx, cy, 0.55 * scale))
    # soft grey underside first, offset down
    for bx, by, br in blobs:
        cv.circle(bx, by + br * 0.22, br, FLUFF_SHADE)
    for bx, by, br in blobs:
        cv.circle(bx, by, br, FLUFF)
    # a few scalloped outline arcs on the biggest puffs
    for bx, by, br in blobs[::3]:
        cv.ellipse_ring(bx, by, br, br, 3.5, FLUFF_LINE, alpha=0.55,
                        a0=math.pi * 0.95, a1=math.pi * 1.95)
    # tiny inner curl
    cv.ellipse_ring(cx - scale * 0.12, cy - scale * 0.05,
                    scale * 0.20, scale * 0.13, 3.5, FLUFF_LINE, alpha=0.6,
                    a0=math.pi * 0.1, a1=math.pi * 1.25)


def torn_cushion(cv, cx, cy, w, h, rot, flip):
    """A ripped cushion half, leaning away, stuffing spilling from the tear."""
    cosr, sinr = math.cos(rot), math.sin(rot)

    def pt(u, v):
        return (cx + u * cosr - v * sinr, cy + u * sinr + v * cosr)

    hw, hh = w / 2, h / 2
    # jagged tear edge faces the dog (flip = +1 tear on right, -1 on left)
    jag = [(-0.55, -1.0), (-0.18, -0.72), (-0.62, -0.42), (-0.10, -0.10),
           (-0.58, 0.22), (-0.16, 0.55), (-0.52, 0.82), (-0.30, 1.0)]
    body = [pt(-flip * hw, -hh), pt(flip * hw * 0.55, -hh)]
    for ju, jv in jag:
        body.append(pt(flip * hw * (0.55 - 0.45 * abs(ju)), jv * hh))
    body.append(pt(-flip * hw, hh))
    # drop shadow, body, inner shading, piping
    shadow = [(x + 10, y + 16) for x, y in body]
    cv.polygon(shadow, SOFA_SHADOW, alpha=0.45)
    cv.polygon(body, SOFA)
    inner = [pt(-flip * hw * 0.82, -hh * 0.8), pt(flip * hw * 0.18, -hh * 0.8),
             pt(flip * hw * 0.05, hh * 0.8), pt(-flip * hw * 0.82, hh * 0.8)]
    cv.polygon(inner, SOFA_LIGHT, alpha=0.55)
    cv.polyline(body + [body[0]], 7, SOFA_DARK)
    # buttons
    for bu, bv in ((-0.45, -0.4), (-0.45, 0.35)):
        bx, by = pt(flip * bu * hw, bv * hh)
        cv.circle(bx, by, 9, SOFA_DARK)
        cv.circle(bx - 3, by - 3, 3.5, SOFA_LIGHT)
    # cream inner lining along the tear
    lining = [pt(flip * hw * (0.55 - 0.45 * abs(ju)), jv * hh)
              for ju, jv in jag]
    cv.polyline(lining, 13, CREAM)
    cv.polyline(lining, 5, FLUFF)


def draw():
    cv = Canvas()
    rng = Rng()

    # ------------------------------------------------------------ room
    cv.v_gradient(0, 700, WALL_TOP, WALL_BOT)
    cv.v_gradient(700, H - 1, FLOOR_TOP, FLOOR_BOT)
    # floor boards
    for i in range(7):
        y = 716 + i * 46
        cv.fill_rect(0, y, W - 1, y + 3, (140, 90, 52), alpha=0.5)
    for x in (120, 360, 640, 880):
        cv.thick_line(x, 700, x - 90, 1023, 3, (140, 90, 52), alpha=0.35)
    cv.fill_rect(0, 694, W - 1, 706, (214, 176, 128))  # skirting
    # picture frame, knocked crooked by the explosion
    cv.polygon([(96, 96), (300, 66), (322, 216), (118, 246)], (122, 82, 48))
    cv.polygon([(116, 112), (288, 86), (306, 202), (134, 228)], (188, 216, 222))
    cv.ellipse(212, 138, 42, 26, (246, 205, 105), rot=-0.14)   # painted sun
    cv.polygon([(130, 224), (196, 160), (252, 214), (300, 198),
                (304, 220)], (110, 160, 110))
    # window light patch on the right wall
    cv.polygon([(760, 60), (980, 60), (980, 330), (820, 380)],
               WHITE, alpha=0.20)

    # rug
    cv.ellipse(512, 905, 470, 118, RUG_DARK)
    cv.ellipse(512, 898, 462, 112, RUG)
    cv.ellipse_ring(512, 898, 420, 94, 6, RUG_LINE, alpha=0.8)
    cv.ellipse_ring(512, 898, 340, 72, 4, RUG_LINE, alpha=0.55)

    # ------------------------------------------------------------ sofa shell
    # backrest behind the dog
    cv.rounded_rect(128, 330, 896, 700, 70, SOFA_SHADOW)
    cv.rounded_rect(118, 316, 886, 688, 70, SOFA_DARK)
    cv.rounded_rect(140, 336, 864, 640, 56, SOFA)
    # backrest seam lines (the middle is where the cushion used to be)
    cv.thick_line(372, 356, 372, 620, 6, SOFA_DARK, alpha=0.7)
    cv.thick_line(652, 356, 652, 620, 6, SOFA_DARK, alpha=0.7)
    # exposed springs / bare patch in the middle of the back
    cv.rounded_rect(404, 400, 620, 620, 30, (222, 200, 160))
    for sx in (440, 492, 544, 592):
        pts = []
        for i in range(13):
            pts.append((sx + (14 if i % 2 else -14), 428 + i * 14))
        cv.polyline(pts, 5, (150, 148, 150))
    # seat base
    cv.rounded_rect(108, 628, 916, 792, 46, SOFA_SHADOW)
    cv.rounded_rect(98, 612, 906, 776, 46, SOFA)
    cv.rounded_rect(98, 612, 906, 676, 46, SOFA_LIGHT, alpha=0.45)
    cv.thick_line(118, 700, 886, 700, 6, SOFA_DARK, alpha=0.6)
    # armrests
    for ax0, ax1 in ((62, 196), (828, 962)):
        cv.rounded_rect(ax0 + 8, 478, ax1 + 8, 800, 58, SOFA_SHADOW)
        cv.rounded_rect(ax0, 464, ax1, 786, 58, SOFA)
        cv.ellipse((ax0 + ax1) / 2, 478, (ax1 - ax0) / 2 - 6, 42, SOFA_LIGHT)
        cv.ellipse_ring((ax0 + ax1) / 2, 478, (ax1 - ax0) / 2 - 16, 32,
                        5, SOFA_DARK, alpha=0.6)
    # stubby wooden legs
    for lx in (150, 838):
        cv.polygon([(lx, 786), (lx + 40, 786), (lx + 32, 842),
                    (lx + 6, 842)], (96, 60, 34))

    # torn cushion halves leaning away from the blast centre
    torn_cushion(cv, 272, 520, 250, 330, -0.30, flip=1)
    torn_cushion(cv, 752, 520, 250, 330, 0.30, flip=-1)
    # one seat cushion flipped onto the floor, tear up
    cv.ellipse(232, 856, 150, 52, SOFA_SHADOW, alpha=0.5)
    cv.polygon([(96, 838), (250, 792), (388, 830), (330, 884),
                (150, 892)], SOFA)
    cv.polygon([(150, 842), (258, 812), (340, 838), (300, 866),
                (190, 868)], CREAM)
    cv.polyline([(96, 838), (250, 792), (388, 830), (330, 884),
                 (150, 892), (96, 838)], 7, SOFA_DARK)

    # ------------------------------------------------------------ fluff, back layer
    back_fluff = [(356, 420, 62), (668, 414, 66), (300, 640, 70),
                  (726, 646, 72), (430, 356, 46), (606, 350, 48),
                  (188, 560, 54), (842, 556, 56)]
    for fx, fy, fs in back_fluff:
        fluff_cloud(cv, fx, fy, fs, rng)

    # ------------------------------------------------------------ the dog
    # tail wagging behind, to the right, very pleased with itself
    tail = [(640, 742), (724, 716), (786, 652), (806, 578)]
    cv.polyline(tail, 58, DOG_DARK)
    cv.polyline(tail, 40, DOG)
    cv.circle(806, 574, 30, DOG_LIGHT)
    cv.circle(818, 556, 20, FLUFF)  # fluff caught on the tail tip

    # haunches (sitting, knees wide, utterly unbothered)
    cv.ellipse(388, 772, 118, 104, DOG_DARK, rot=0.35)
    cv.ellipse(636, 772, 118, 104, DOG_DARK, rot=-0.35)
    cv.ellipse(384, 762, 100, 88, DOG, rot=0.35)
    cv.ellipse(640, 762, 100, 88, DOG, rot=-0.35)
    # hind paws splayed on the seat edge
    for px, flip in ((330, -1), (694, 1)):
        cv.ellipse(px, 862, 72, 36, DOG_LIGHT, rot=flip * 0.18)
        for t in (-1, 0, 1):
            cv.thick_line(px + t * 30, 840, px + t * 34, 868, 5, DOG_DEEP)
    # proud chest-out torso
    cv.ellipse(512, 668, 168, 196, DOG)
    cv.ellipse(512, 646, 150, 178, DOG_LIGHT, alpha=0.35)
    cv.ellipse(512, 700, 104, 146, CREAM)           # cream chest bib
    cv.ellipse(512, 672, 84, 118, WHITE, alpha=0.35)
    # chest fur tufts: short soft strokes, not a collar line
    for fx, fy in ((470, 618), (512, 606), (554, 618), (492, 660),
                   (532, 660)):
        cv.ellipse_ring(fx, fy, 22, 13, 5, DOG_LIGHT, alpha=0.8,
                        a0=math.pi * 0.15, a1=math.pi * 0.85)
    # belly shading at the sides
    cv.ellipse_ring(512, 668, 158, 186, 16, DOG_DARK, alpha=0.5,
                    a0=math.pi * 0.15, a1=math.pi * 0.85)

    # front leg planted straight down (left of frame)
    cv.thick_line(432, 692, 424, 842, 72, DOG_DARK)
    cv.thick_line(432, 692, 424, 842, 58, DOG)
    cv.ellipse(422, 858, 56, 34, DOG_LIGHT)
    for t in (-1, 0, 1):
        cv.thick_line(418 + t * 26, 838, 418 + t * 28, 862, 5, DOG_DEEP)

    # raised front paw: "who, me?" gesture
    cv.thick_line(596, 688, 688, 606, 66, DOG_DARK)
    cv.thick_line(596, 688, 688, 606, 50, DOG)
    cv.ellipse(706, 584, 54, 62, DOG, rot=-0.4)
    cv.ellipse(712, 592, 40, 48, DOG_LIGHT, rot=-0.4)
    # toe beans on the raised paw
    cv.ellipse(706, 606, 20, 15, PINK, rot=-0.4)
    for tx, ty in ((676, 556), (706, 544), (734, 556)):
        cv.ellipse(tx, ty, 11, 14, PINK, rot=-0.3)

    # neck ruff
    for ang in range(200, 345, 18):
        a = math.radians(ang)
        cv.circle(512 + 118 * math.cos(a), 512 + 92 * math.sin(a),
                  40, DOG_LIGHT)
    cv.ellipse(512, 540, 118, 62, DOG_LIGHT)

    # ears: floppy, darker, framing the face
    cv.ellipse(398, 398, 56, 118, DOG_DEEP, rot=0.38)
    cv.ellipse(626, 398, 56, 118, DOG_DEEP, rot=-0.38)
    cv.ellipse(404, 404, 40, 98, DOG_DARK, rot=0.38)
    cv.ellipse(620, 404, 40, 98, DOG_DARK, rot=-0.38)
    cv.ellipse_ring(404, 430, 30, 74, 6, DOG_DEEP, alpha=0.7, rot=0.38,
                    a0=math.pi * 0.2, a1=math.pi * 0.9)
    cv.ellipse_ring(620, 430, 30, 74, 6, DOG_DEEP, alpha=0.7, rot=-0.38,
                    a0=math.pi * 0.1, a1=math.pi * 0.8)

    # head, chin up
    cv.ellipse(512, 392, 132, 122, DOG)
    cv.ellipse(512, 372, 116, 104, DOG_LIGHT, alpha=0.45)
    # forehead tuft of fur
    for tx, ty, tr in ((470, 282, 30), (512, 268, 36), (554, 282, 30)):
        cv.circle(tx, ty, tr, DOG)
    cv.circle(512, 262, 30, DOG_LIGHT)
    # cheeks
    cv.ellipse(428, 448, 52, 44, DOG_LIGHT, alpha=0.8)
    cv.ellipse(596, 448, 52, 44, DOG_LIGHT, alpha=0.8)
    cv.ellipse(420, 462, 26, 16, PINK, alpha=0.45)   # faint blush
    cv.ellipse(604, 462, 26, 16, PINK, alpha=0.45)

    # muzzle, lifted proudly
    cv.ellipse(512, 452, 74, 56, CREAM)
    cv.ellipse(512, 438, 60, 42, WHITE, alpha=0.5)
    # nose
    cv.ellipse(512, 422, 34, 25, NOSE)
    cv.ellipse(500, 414, 12, 7, WHITE, alpha=0.75, rot=-0.4)
    # smug little mouth: centre line + asymmetric smirk
    cv.thick_line(512, 446, 512, 466, 6, INK)
    cv.ellipse_ring(488, 462, 26, 16, 6, INK,
                    a0=math.pi * 0.05, a1=math.pi * 0.75)
    cv.ellipse_ring(540, 458, 30, 18, 6, INK,
                    a0=math.pi * 0.15, a1=math.pi * 0.95)
    # tongue tip peeking, deeply innocent
    cv.ellipse(540, 486, 17, 22, PINK, rot=0.25)
    cv.thick_line(540, 472, 544, 496, 4, (205, 110, 112))

    # eyes looking pointedly AWAY (up and to frame-left)
    for ex in (456, 568):
        cv.ellipse(ex, 378, 27, 31, WHITE)
        cv.ellipse_ring(ex, 378, 27, 31, 5, INK, alpha=0.85)
        cv.circle(ex - 13, 364, 13, INK)             # pupil hard left-up
        cv.circle(ex - 17, 359, 4.5, WHITE)
    # raised innocent brows
    cv.ellipse_ring(456, 338, 34, 18, 8, DOG_DEEP,
                    a0=math.pi * 1.08, a1=math.pi * 1.92)
    cv.ellipse_ring(568, 338, 34, 18, 8, DOG_DEEP,
                    a0=math.pi * 1.08, a1=math.pi * 1.92)

    # evidence: fluff tuft on the head and one stuck to the nose.
    # The head tuft sits high and to the side so the innocent face
    # stays fully readable underneath it.
    fluff_cloud(cv, 582, 252, 44, rng, puffs=7)
    fluff_cloud(cv, 544, 408, 26, rng, puffs=6)
    fluff_cloud(cv, 402, 500, 30, rng, puffs=6)      # on the ear, too

    # ------------------------------------------------------------ fluff, front layer
    front_fluff = [(250, 716, 78), (782, 720, 80), (512, 846, 66),
                   (150, 880, 72), (884, 884, 74), (356, 928, 64),
                   (676, 932, 66), (512, 962, 58), (96, 700, 52),
                   (936, 696, 54), (430, 792, 44), (612, 800, 42)]
    for fx, fy, fs in front_fluff:
        fluff_cloud(cv, fx, fy, fs, rng)
    # airborne puffs still drifting down
    air = [(210, 250, 34), (820, 220, 38), (700, 130, 28), (320, 140, 26),
           (150, 420, 30), (886, 420, 32), (512, 120, 24), (640, 262, 22),
           (382, 238, 20), (928, 560, 26), (88, 580, 24)]
    for fx, fy, fs in air:
        fluff_cloud(cv, fx, fy, fs, rng, puffs=7)
    # scattered single wisps across floor and rug
    for _ in range(46):
        wx = rng.between(40, 984)
        wy = rng.between(700, 990)
        wr = rng.between(7, 18)
        cv.ellipse(wx, wy, wr * 1.5, wr * 0.7, FLUFF, alpha=0.9)
    for _ in range(18):
        wx = rng.between(60, 964)
        wy = rng.between(90, 640)
        wr = rng.between(5, 11)
        cv.ellipse(wx, wy, wr * 1.5, wr * 0.7, FLUFF, alpha=0.75)
    # a few feathers of evidence on the dog's chest
    for fx, fy in ((470, 640), (556, 700), (500, 760)):
        cv.ellipse(fx, fy, 20, 10, FLUFF, rot=0.5)
        cv.thick_line(fx - 14, fy + 6, fx + 14, fy - 6, 3, FLUFF_LINE)

    # soft vignette to stage the scene
    for i in range(46):
        a = 0.16 * (1 - i / 46)
        cv.fill_rect(0, i, W - 1, i, (70, 44, 24), alpha=a * 0.35)
        cv.fill_rect(0, H - 1 - i, W - 1, H - 1 - i, (70, 44, 24),
                     alpha=a * 0.5)
        cv.fill_rect(i, 0, i, H - 1, (70, 44, 24), alpha=a * 0.35)
        cv.fill_rect(W - 1 - i, 0, W - 1 - i, H - 1, (70, 44, 24),
                     alpha=a * 0.35)
    return cv


def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw.extend(cv.px[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    folder = os.path.dirname(out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    data = encode_png(draw())
    with open(out, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (out, len(data)))


if __name__ == "__main__":
    main()
