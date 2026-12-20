"""One wordless picture: Santa's reindeer caught napping on the job.

The gag, readable at a glance: the reindeer is fast asleep in the snow,
head pillowed on a gift box, one harness strap still buckled across its
chest and the other unclipped and dragging in the snow, reins slack.
Behind it the sleigh sits loaded and waiting while Santa stands over the
sleeper holding a ringing alarm clock right by its glowing red nose,
one boot tapping. Nothing in the picture is a word; the floating sleep
marks, the clock, and Santa's raised eyebrows carry the joke.

Pure standard library: a tiny scanline rasterizer draws the scene at
twice final size and box-downsamples it for smooth edges, then a small
PNG encoder (zlib + struct) writes /output/entry.png at 1024x1024.
Deterministic: every star and snowflake comes from a seeded generator.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final picture is SIZE x SIZE
SS = 2               # supersampling factor while drawing
W = SIZE * SS        # canvas width/height in device pixels


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _blend_row(self, y, x0, x1, color, alpha):
        """Fill pixels [x0, x1) on row y, compositing with alpha 0..1."""
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W, x1)
        if x1 <= x0:
            return
        base = y * W * 3
        r, g, b = color
        if alpha >= 1.0:
            self.px[base + x0 * 3: base + x1 * 3] = bytes(color) * (x1 - x0)
        else:
            inv = 1.0 - alpha
            for x in range(x0, x1):
                i = base + x * 3
                self.px[i] = int(r * alpha + self.px[i] * inv)
                self.px[i + 1] = int(g * alpha + self.px[i + 1] * inv)
                self.px[i + 2] = int(b * alpha + self.px[i + 2] * inv)

    def rect(self, x, y, w, h, color, alpha=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._blend_row(yy, int(x * SS), int((x + w) * SS), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) >= 1.0:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            self._blend_row(yy, int((cx - half) * SS),
                            int((cx + half) * SS), color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, points, color, alpha=1.0):
        """Scanline polygon fill; points are (x, y) in picture space."""
        ys = [p[1] for p in points]
        y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
        n = len(points)
        for yy in range(y0, y1 + 1):
            y = yy / SS
            nodes = []
            for i in range(n):
                x1, yy1 = points[i]
                x2, yy2 = points[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    nodes.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._blend_row(yy, int(nodes[i] * SS),
                                int(nodes[i + 1] * SS), color, alpha)

    def line(self, p1, p2, width, color, alpha=1.0):
        """Thick round-capped segment, stamped as a chain of circles."""
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(2, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p1[0] + (p2[0] - p1[0]) * t,
                        p1[1] + (p2[1] - p1[1]) * t,
                        width / 2.0, color, alpha)

    def path(self, points, width, color, alpha=1.0):
        for a, b in zip(points, points[1:]):
            self.line(a, b, width, color, alpha)

    def curve(self, p0, p1, p2, width, color, alpha=1.0):
        """Quadratic Bezier stroke."""
        pts = []
        for i in range(41):
            t = i / 40.0
            u = 1.0 - t
            pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        self.path(pts, width, color, alpha)

    def arc(self, cx, cy, r, a1, a2, width, color, alpha=1.0):
        """Arc stroke; angles in degrees, 0 = east, growing clockwise."""
        steps = max(4, int(abs(a2 - a1) / 4))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a1 + (a2 - a1) * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.path(pts, width, color, alpha)

    def ring(self, cx, cy, r, width, color, alpha=1.0):
        self.arc(cx, cy, r, 0, 360, width, color, alpha)


def write_png(canvas, path):
    """Box-downsample the supersampled canvas and encode a PNG."""
    raw = bytearray()
    px = canvas.px
    for y in range(SIZE):
        raw.append(0)  # filter: none
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            raw.append((px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2)
            raw.append((px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2)
            raw.append((px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- palette

SKY_TOP = (16, 32, 66)
SKY_LOW = (52, 84, 134)
MOON = (250, 240, 205)
STAR = (235, 242, 255)
SNOW = (238, 245, 252)
SNOW_SHADE = (196, 216, 238)
PINE = (24, 74, 66)
PINE_DARK = (16, 54, 50)
TRUNK = (92, 58, 38)
FUR = (158, 102, 62)
FUR_DARK = (122, 74, 42)
FUR_LIGHT = (196, 140, 92)
CREAM = (246, 226, 190)
ANTLER = (214, 182, 138)
NOSE = (226, 44, 44)
RED = (196, 34, 40)
RED_DARK = (150, 24, 32)
GREEN = (34, 112, 70)
GOLD = (240, 184, 64)
TEAL = (36, 138, 150)
PURPLE = (116, 78, 160)
INK = (38, 30, 34)
SKIN = (246, 196, 158)
WHITE = (252, 250, 246)
SLEEP = (168, 205, 245)
GLOW = (255, 196, 96)


class Rng:
    """Tiny seeded generator so two runs draw the identical sky."""

    def __init__(self, seed):
        self.state = seed

    def next(self):
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return self.state / 0x7FFFFFFF


# ---------------------------------------------------------------- scene

def pine(c, x, base_y, h):
    c.rect(x - 7, base_y - h * 0.14, 14, h * 0.16, TRUNK)
    for i, (w_frac, y_frac) in enumerate(
            [(0.46, 0.10), (0.38, 0.38), (0.28, 0.64)]):
        w = h * w_frac
        top = base_y - h * (y_frac + 0.38)
        bot = base_y - h * y_frac
        c.poly([(x - w, bot), (x + w, bot), (x, top)],
               PINE if i % 2 == 0 else PINE_DARK)
        # A dusting of snow along the top edges only, not a white triangle.
        c.path([(x - w * 0.62, bot - h * 0.15), (x, top + h * 0.02),
                (x + w * 0.62, bot - h * 0.15)], 9, SNOW, alpha=0.75)


def gift(c, x, y, w, h, box, ribbon):
    c.rect(x, y, w, h, box)
    c.rect(x, y, w, 10, ribbon)
    c.rect(x + w / 2 - 6, y, 12, h, ribbon)
    c.ellipse(x + w / 2 - 14, y - 8, 16, 9, ribbon)
    c.ellipse(x + w / 2 + 14, y - 8, 16, 9, ribbon)


def draw():
    c = Canvas()
    rng = Rng(20261224)

    # Night sky, graded toward the horizon.
    for y in range(0, 700, 4):
        t = y / 700.0
        col = tuple(int(SKY_TOP[i] + (SKY_LOW[i] - SKY_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, SIZE, 4, col)
    c.rect(0, 700, SIZE, SIZE - 700, SKY_LOW)

    # Stars and the moon.
    for _ in range(150):
        x, y = rng.next() * SIZE, rng.next() * 560
        r = 1.2 + rng.next() * 2.2
        c.circle(x, y, r, STAR, alpha=0.45 + rng.next() * 0.55)
    for r in range(124, 66, -6):
        c.circle(148, 138, r, MOON, alpha=0.035)
    c.circle(148, 138, 64, MOON)
    c.circle(126, 118, 11, (232, 218, 178))
    c.circle(168, 156, 8, (232, 218, 178))
    c.circle(150, 104, 6, (232, 218, 178))

    # Distant snowy hills, then the ground.
    c.ellipse(180, 760, 430, 190, (206, 224, 242))
    c.ellipse(880, 740, 460, 210, (214, 230, 246))
    c.rect(0, 688, SIZE, SIZE - 688, SNOW)
    c.ellipse(512, 700, 640, 90, SNOW)

    # Pines framing the clearing.
    pine(c, 66, 720, 380)
    pine(c, 150, 700, 270)
    pine(c, 990, 700, 300)

    # Warm pool of lantern light on the snow, right of centre.
    c.ellipse(790, 760, 300, 90, GLOW, alpha=0.20)
    c.ellipse(790, 756, 190, 56, GLOW, alpha=0.18)

    # ---- The waiting sleigh (back right), loaded with gifts. ----
    # It sits high and to the right so its hull and cargo stay visible
    # behind Santa, who stands in front of its left end.
    gift(c, 812, 330, 92, 76, TEAL, GOLD)
    gift(c, 898, 306, 104, 92, PURPLE, (250, 214, 120))
    gift(c, 858, 250, 84, 68, RED, CREAM)
    # Gift sack bulging behind the seat.
    c.ellipse(968, 392, 58, 80, GREEN)
    c.poly([(942, 338), (994, 338), (978, 298), (958, 298)], GREEN)
    c.rect(950, 326, 36, 14, GOLD)
    # Sleigh body: a swooping red hull with a curled front.
    c.poly([(748, 428), (798, 518), (872, 562), (978, 562), (1016, 498),
            (1018, 412), (966, 430), (846, 452), (782, 460)], RED)
    c.poly([(748, 428), (798, 518), (872, 562), (978, 562), (994, 524),
            (880, 524), (812, 488), (774, 438)], RED_DARK)
    c.arc(756, 426, 32, 90, 330, 15, GOLD)          # curled prow
    c.circle(756, 394, 12, GOLD)
    c.path([(782, 460), (846, 452), (966, 430), (1018, 412)], 10, GOLD)
    # Lantern hanging off the stern, where Santa cannot hide it.
    c.line((1006, 420), (1006, 452), 5, INK)
    c.circle(1006, 476, 30, GLOW, alpha=0.45)
    c.rect(992, 458, 28, 38, INK)
    c.rect(997, 463, 18, 28, (255, 214, 120))
    # Runners and struts.
    c.path([(736, 632), (816, 656), (978, 656), (1022, 622)], 11, GOLD)
    c.line((816, 562), (828, 648), 10, GOLD)
    c.line((952, 562), (954, 648), 10, GOLD)
    # Slack reins drooping from the prow to the snow. Drawn before Santa
    # so he stands in front of them instead of wearing one as a stripe.
    c.curve((756, 486), (636, 640), (618, 842), 8, (120, 72, 44))
    c.curve((766, 510), (664, 676), (646, 848), 8, (150, 96, 58))

    # ---- Santa, standing over the sleeper, clock in hand. ----
    sx = 742  # Santa's centre line, clear of the sleeper and its sleep marks
    # Tapping boot (raised toe, motion arcs) and planted boot.
    c.poly([(sx - 44, 782), (sx - 6, 782), (sx - 6, 812), (sx - 58, 812)],
           INK)
    # Right boot caught mid-tap: heel down, toe lifted off the snow.
    c.poly([(sx + 16, 776), (sx + 50, 776), (sx + 80, 786), (sx + 78, 802),
            (sx + 24, 806)], INK)
    c.arc(sx + 86, 796, 24, -55, 35, 6, SNOW_SHADE)
    c.arc(sx + 86, 796, 40, -48, 30, 6, SNOW_SHADE)
    # Legs and coat.
    c.rect(sx - 42, 716, 34, 72, RED_DARK)
    c.rect(sx + 10, 712, 34, 70, RED_DARK)
    c.poly([(sx - 62, 520), (sx + 62, 520), (sx + 74, 742), (sx - 74, 742)],
           RED)
    c.rect(sx - 74, 716, 148, 26, WHITE)            # coat hem
    c.rect(sx - 8, 520, 16, 200, WHITE)             # coat front trim
    c.rect(sx - 68, 622, 136, 30, INK)              # belt
    c.rect(sx - 20, 626, 40, 22, GOLD)
    c.rect(sx - 11, 631, 22, 12, INK)
    # Right arm akimbo: hand on hip, elbow out.
    c.path([(sx + 56, 548), (sx + 112, 612), (sx + 64, 652)], 34, RED)
    c.circle(sx + 62, 654, 17, SKIN)
    # Left arm reaching down toward the reindeer's nose, holding the clock
    # (the clock itself is drawn last, in front of everything).
    c.path([(sx - 54, 548), (sx - 108, 612), (sx - 104, 668)], 34, RED)
    c.circle(sx - 104, 672, 16, SKIN)
    # Beard, face, hat.
    c.ellipse(sx, 512, 62, 78, WHITE)
    c.poly([(sx - 58, 470), (sx + 58, 470), (sx, 606)], WHITE)
    c.ellipse(sx, 446, 48, 42, SKIN)
    c.ellipse(sx - 34, 462, 13, 9, (244, 160, 140))  # cheeks
    c.ellipse(sx + 34, 462, 13, 9, (244, 160, 140))
    c.circle(sx, 458, 11, (238, 150, 128))           # nose
    c.circle(sx - 18, 442, 5, INK)                   # eyes, glancing down-left
    c.circle(sx + 16, 442, 5, INK)
    c.arc(sx - 18, 428, 13, 200, 335, 6, WHITE)      # raised brows
    c.arc(sx + 16, 428, 13, 205, 340, 6, WHITE)
    c.line((sx - 14, 496), (sx + 12, 496), 6, (190, 120, 110))  # unimpressed
    c.poly([(sx - 56, 424), (sx + 56, 424), (sx + 30, 338), (sx - 6, 322)],
           RED)
    c.path([(sx + 30, 338), (sx + 66, 356), (sx + 74, 398)], 26, RED)
    c.circle(sx + 76, 404, 19, WHITE)                # pom-pom
    c.rect(sx - 60, 408, 120, 28, WHITE)             # hat brim

    # ---- The reindeer, fast asleep in the foreground. ----
    # Shadow and the gift box it uses as a pillow.
    c.ellipse(330, 856, 290, 52, SNOW_SHADE, alpha=0.8)
    gift(c, 408, 764, 156, 96, TEAL, GOLD)
    # Tail puff and body.
    c.circle(116, 672, 34, CREAM)
    c.ellipse(312, 720, 218, 128, FUR)
    c.ellipse(306, 778, 168, 72, CREAM)              # belly
    # A cosy blanket draped over the rear half: it follows the curve of
    # the back, ends in a wavy hem with fringe, and carries two thin
    # stripes -- cloth, not another gift box.
    # The top edge is sampled along the body's own arc so the blanket
    # hugs the back instead of sitting on it like a signboard.
    blanket_top = [(128 + 220 * t / 8.0,
                    720 - 128 * math.sin(math.pi * (0.12 + 0.76 * t / 8.0)))
                   for t in range(9)]
    hem = [(348, 752), (300, 736), (262, 758), (224, 738), (186, 760),
           (150, 740), (126, 754)]
    c.poly(blanket_top + hem, GREEN)
    c.path(blanket_top, 10, CREAM)
    # Stripes sampled on the same arc, offset down, so they drape with
    # the cloth instead of pointing like chevrons.
    for drop in (52, 80):
        stripe = [(x, y + drop) for (x, y) in blanket_top[1:-1]]
        c.path(stripe, 7, (240, 220, 160))
    for fx in range(150, 331, 24):
        c.line((fx, 752), (fx - 4, 774), 6, CREAM)
    # A few pale spots on the exposed shoulder.
    for (px_, py_, pr) in [(372, 648, 10), (398, 684, 8), (356, 692, 7)]:
        c.circle(px_, py_, pr, FUR_LIGHT, alpha=0.8)
    # Legs: one stretched out in front on the snow, one folded under,
    # both drawn over the belly so the lying pose reads.
    c.path([(420, 812), (520, 838), (584, 834)], 40, FUR)
    c.ellipse(600, 832, 30, 19, FUR_DARK)            # hoof
    c.path([(186, 824), (266, 848), (332, 842)], 42, FUR_DARK)
    c.ellipse(348, 840, 30, 19, INK)
    # Neck rising, then the head drooping onto the pillow.
    c.path([(442, 684), (488, 654)], 92, FUR)
    # Antlers first (behind the head), one strung with lights.
    for bx, lean in [(484, -1), (528, 1)]:
        c.path([(bx, 600), (bx + 38 * lean, 502), (bx + 66 * lean, 418)],
               17, ANTLER)
        c.path([(bx + 26 * lean, 532), (bx + 84 * lean, 484)], 12, ANTLER)
        c.path([(bx + 48 * lean, 468), (bx + 108 * lean, 440)], 12, ANTLER)
        c.path([(bx + 66 * lean, 418), (bx + 62 * lean, 362)], 12, ANTLER)
    bulb_cols = [RED, GOLD, TEAL, PURPLE, (120, 220, 140)]
    wire = [(424, 418), (476, 452), (528, 430), (580, 450), (626, 416)]
    c.path(wire, 4, INK)
    for i, (bx, by) in enumerate(wire):
        c.circle(bx, by + 13, 10, bulb_cols[i % len(bulb_cols)])
        c.circle(bx - 3, by + 9, 3, WHITE, alpha=0.8)
    c.circle(424, 504, 15, RED)                      # one bauble on an antler
    c.circle(419, 498, 4, WHITE, alpha=0.85)
    # Ears, flopped with sleep.
    c.ellipse(468, 616, 34, 16, FUR_DARK)
    c.ellipse(468, 616, 20, 9, (232, 170, 150))
    c.ellipse(552, 606, 30, 14, FUR_DARK)
    c.ellipse(552, 606, 17, 8, (232, 170, 150))
    # Head and muzzle.
    c.ellipse(512, 660, 78, 66, FUR)
    c.ellipse(578, 696, 52, 38, FUR_LIGHT)
    c.circle(624, 682, 32, NOSE, alpha=0.25)         # nose glow
    c.circle(624, 682, 22, NOSE)                     # the famous nose, dimmed
    c.circle(617, 674, 6, WHITE, alpha=0.85)
    c.arc(586, 710, 20, 15, 120, 6, FUR_DARK)        # contented smile
    c.arc(504, 652, 20, 15, 165, 8, INK)             # closed, sleeping eye
    c.path([(488, 666), (478, 676)], 6, INK)         # lashes
    c.path([(506, 672), (500, 684)], 6, INK)
    c.ellipse(528, 694, 20, 12, (244, 160, 140), alpha=0.75)  # blush

    # Harness, half on: one strap buckled with bells across the chest...
    c.path([(400, 616), (442, 720), (424, 824)], 26, RED)
    for bx, by in [(418, 668), (436, 728), (430, 786)]:
        c.circle(bx, by, 13, GOLD)
        c.line((bx - 8, by + 4), (bx + 8, by + 4), 4, RED_DARK)
    # ...the other unclipped and slipped down off the shoulder, dragging
    # in the snow with its buckle open beside the stretched-out hoof.
    c.path([(464, 646), (500, 756), (552, 826), (622, 856)], 20, RED_DARK)
    c.rect(612, 840, 34, 26, GOLD)
    c.rect(620, 847, 18, 12, SNOW)
    # The loose end of the reins lies in loops on the snow:
    # nobody is holding it, and it shows.
    c.arc(612, 856, 46, 0, 360, 8, (150, 96, 58))
    c.arc(612, 856, 28, 0, 360, 8, (120, 72, 44))

    # The ringing alarm clock, dangled by the sleeper's nose and drawn
    # in front of everything so the punchline cannot hide.
    cx, cy = sx - 90, 744
    c.line((sx - 104, 672), (cx, cy - 52), 6, INK)   # Santa's grip on it
    c.line((cx, cy - 52), (cx, cy - 36), 6, INK)
    c.ellipse(cx - 34, cy - 40, 19, 13, GOLD)        # bells
    c.ellipse(cx + 34, cy - 40, 19, 13, GOLD)
    c.circle(cx, cy, 48, RED_DARK)
    c.circle(cx, cy, 39, CREAM)
    c.line((cx, cy), (cx, cy - 28), 7, INK)          # both hands near twelve
    c.line((cx, cy), (cx + 10, cy - 26), 7, INK)
    c.circle(cx, cy, 6, RED)
    c.line((cx - 30, cy + 42), (cx - 38, cy + 60), 8, INK)
    c.line((cx + 30, cy + 42), (cx + 38, cy + 60), 8, INK)
    c.arc(cx, cy, 66, 125, 220, 8, GOLD)             # ringing arcs
    c.arc(cx, cy, 86, 135, 212, 8, GOLD)

    # Sleep marks drifting up from the sleeper's head, kept clear of
    # Santa's face so both halves of the gag stay readable.
    for (zx, zy, s) in [(584, 572, 16), (618, 508, 22), (660, 430, 29)]:
        c.path([(zx - s, zy - s), (zx + s, zy - s), (zx - s, zy + s),
                (zx + s, zy + s)], 10, SLEEP)

    # Falling snow in the foreground.
    for _ in range(90):
        x, y = rng.next() * SIZE, rng.next() * SIZE
        c.circle(x, y, 2.5 + rng.next() * 3.5, WHITE,
                 alpha=0.35 + rng.next() * 0.5)

    # Sleigh tracks curving away behind, and a few hoofprints.
    for i in range(9):
        t = i / 8.0
        x = 120 + 560 * t
        y = 918 - 60 * math.sin(t * 2.2)
        c.ellipse(x, y, 26, 7, SNOW_SHADE, alpha=0.7)
        c.ellipse(x, y + 34, 26, 7, SNOW_SHADE, alpha=0.7)

    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        write_png(draw(), path)
    except OSError:
        # Local run without a writable /output: write beside the program.
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        write_png(draw(), path)
    print(path)


if __name__ == "__main__":
    main()
