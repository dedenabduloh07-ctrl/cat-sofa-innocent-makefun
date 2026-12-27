"""Draw one flat-illustration scene and write it as /output/entry.png.

The joke is visual contrast: a cat sits primly beside a sofa with the
widest, most innocent face it can manage, while the sofa carries all
the evidence -- claw scratches, a cat-shaped dent, orange fur, a
toppled cushion and a trail of paw prints leading straight to the cat.

Everything is drawn programmatically with the Python standard library
only (shapes rasterised on a supersampled canvas, PNG encoded with
zlib/struct), so the output is deterministic and byte-identical.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor for anti-aliased edges


class Canvas:
    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.px = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._span(y, x0 * SS, x1 * SS, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % len(pts)]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    nodes.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, nodes[i], nodes[i + 1], color)

    def line(self, x0, y0, x1, y1, width, color):
        """Thick line with round caps, drawn as a chain of circles."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def downsample(self):
        out = bytearray(W * H * 3)
        for y in range(H):
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * self.w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                o = (y * W + x) * 3
                n = SS * SS
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# Palette
WALL = (246, 231, 211)
WALL_SHADE = (238, 216, 188)
FLOOR = (176, 122, 82)
FLOOR_LINE = (154, 102, 66)
RUG = (217, 111, 90)
RUG_IN = (228, 138, 112)
SOFA = (46, 127, 134)
SOFA_LIGHT = (58, 154, 163)
SOFA_DARK = (34, 99, 106)
SOFA_DENT = (29, 84, 91)
CUSHION = (233, 180, 76)
CUSHION_DARK = (205, 152, 52)
CREAM = (255, 243, 222)
CAT = (240, 154, 62)
CAT_DARK = (205, 116, 36)
CAT_CREAM = (255, 233, 200)
PINK = (240, 138, 150)
INK = (58, 40, 34)
WHITE = (255, 255, 255)
STUFFING = (250, 246, 235)


def fur_tuft(c, x, y, s=1.0):
    # A small fluffy clump of shed orange fur.
    c.ellipse(x, y, 15 * s, 6 * s, (246, 175, 96))
    for dx, dy in ((-14, -7), (-7, -10), (1, -11), (9, -9), (15, -5)):
        c.line(x + (dx - 4) * s, y + 3 * s, x + dx * s, y + dy * s,
               3.5 * s, CAT)


def paw_print(c, x, y, s=1.0):
    c.ellipse(x, y, 13 * s, 10 * s, (150, 96, 60))
    for dx, dy in ((-16, -12), (-6, -17), (5, -17), (15, -11)):
        c.ellipse(x + dx * s, y + dy * s, 5.5 * s, 7 * s, (150, 96, 60))


def draw():
    c = Canvas()

    # Room
    c.rect(0, 0, W, 730, WALL)
    c.rect(0, 730, W, H, FLOOR)
    for x in range(-200, 1200, 170):
        c.line(x, 1024, x + 90, 730, 5, FLOOR_LINE)
    c.rect(0, 712, W, 734, WALL_SHADE)
    # A plain framed picture, slightly crooked, for domestic comedy.
    c.polygon([(700, 70), (930, 92), (918, 252), (688, 230)], (120, 84, 58))
    c.polygon([(716, 88), (912, 107), (902, 235), (706, 216)], (190, 220, 222))
    c.circle(858, 140, 30, (250, 205, 90))
    c.polygon([(706, 216), (790, 150), (850, 200), (902, 235)], (120, 175, 140))
    # Rug
    c.ellipse(540, 905, 500, 118, RUG)
    c.ellipse(540, 905, 430, 92, RUG_IN)

    # Sofa shadow and body
    c.ellipse(665, 800, 360, 55, (150, 96, 60))
    c.rounded_rect(375, 300, 975, 660, 70, SOFA_DARK)
    c.rounded_rect(390, 315, 960, 645, 62, SOFA)
    # Back cushions
    c.rounded_rect(455, 340, 665, 605, 45, SOFA_LIGHT)
    c.rounded_rect(680, 340, 895, 605, 45, SOFA_LIGHT)
    # Seat cushions, with a clear seam where seat meets back
    c.rounded_rect(450, 585, 670, 725, 38, (74, 168, 176))
    c.rounded_rect(675, 585, 900, 725, 38, (74, 168, 176))
    c.line(455, 592, 895, 592, 4, SOFA_DARK)
    c.line(672, 600, 672, 715, 4, SOFA_DARK)
    c.rect(375, 700, 975, 765, SOFA_DARK)
    # Armrests
    c.rounded_rect(330, 430, 475, 780, 58, SOFA)
    c.rounded_rect(855, 430, 985, 780, 58, SOFA)
    c.rounded_rect(345, 445, 460, 560, 48, SOFA_LIGHT)
    c.rounded_rect(870, 445, 970, 560, 48, SOFA_LIGHT)
    # Sofa feet
    c.rect(400, 765, 432, 805, (90, 60, 40))
    c.rect(905, 765, 937, 805, (90, 60, 40))

    # Cat-shaped dent pressed into the right seat cushion: a soft
    # indentation (shaded rim, paler pressed centre), not a second cat.
    c.ellipse(790, 658, 92, 48, SOFA)
    c.circle(848, 622, 36, SOFA)
    c.polygon([(826, 602), (834, 576), (850, 598)], SOFA)
    c.polygon([(854, 598), (874, 578), (878, 606)], SOFA)
    c.arc(714, 670, 56, 30, math.radians(120), math.radians(330), 18, SOFA)
    c.ellipse(790, 652, 78, 38, (64, 158, 166))
    c.circle(848, 620, 28, (64, 158, 166))
    c.arc(714, 668, 48, 24, math.radians(120), math.radians(330), 11, (64, 158, 166))
    # Highlight along the lower rim sells the pressed-in hollow.
    c.arc(790, 652, 86, 43, math.radians(25), math.radians(155), 6, (140, 205, 208))
    for x, y in ((725, 625), (770, 600), (835, 665), (880, 630), (745, 690)):
        fur_tuft(c, x, y, 0.9)

    # Claw scratches and escaping stuffing on the near armrest:
    # short diagonal slashes of uneven length, plus a torn slit.
    for i, length in enumerate((82, 98, 66)):
        x = 374 + i * 30
        c.line(x, 602, x + 38, 602 + length, 6, (222, 240, 238))
    c.line(382, 694, 452, 684, 9, SOFA_DENT)
    for x, y, r in ((392, 700, 20), (422, 712, 24), (452, 698, 17)):
        c.circle(x, y, r, STUFFING)
    fur_tuft(c, 410, 540, 1.1)
    fur_tuft(c, 560, 650, 1.0)
    fur_tuft(c, 620, 470, 0.9)

    # Toppled cushion leaning against the sofa front: bulging sides,
    # soft corners, a piped seam and a centre button so it reads as
    # a plump cushion, not a board.
    c.polygon([(600, 760), (835, 690), (895, 865), (660, 940)], CUSHION_DARK)
    c.polygon([(615, 758), (830, 694), (882, 858), (668, 926)], CUSHION)
    c.ellipse(748, 810, 112, 78, (240, 196, 104))
    for x, y in ((615, 758), (830, 694), (882, 858), (668, 926)):
        c.circle(x, y, 11, CUSHION_DARK)  # corner tassels
    c.circle(748, 808, 13, CUSHION_DARK)
    c.circle(748, 808, 6, CUSHION)
    for i, length in enumerate((72, 88, 60)):
        x = 692 + i * 34
        c.line(x, 772, x + 30, 772 + length, 6, (255, 246, 220))
    fur_tuft(c, 792, 848, 1.2)
    fur_tuft(c, 680, 880, 1.0)
    c.circle(858, 878, 18, STUFFING)
    c.circle(632, 922, 15, STUFFING)

    # Paw-print trail from the sofa to the cat
    paw_print(c, 548, 905, 0.95)
    paw_print(c, 468, 938, 1.0)

    # ---- The cat, sitting primly beside the sofa ----
    c.ellipse(240, 915, 175, 42, (196, 96, 76))  # shadow on rug
    # Tail curled neatly around the side, tip twitching up
    c.arc(245, 800, 165, 105, math.radians(15), math.radians(185), 42, CAT)
    c.arc(245, 800, 165, 105, math.radians(15), math.radians(185), 42, CAT)
    for a_deg in (40, 75, 110, 145):
        a = math.radians(a_deg)
        x, y = 245 + 165 * math.cos(a), 800 + 105 * math.sin(a)
        c.line(x, y - 16, x, y + 16, 13, CAT_DARK)
    # Haunches and body
    c.ellipse(150, 790, 82, 105, CAT)
    c.ellipse(335, 790, 82, 105, CAT)
    c.ellipse(242, 715, 148, 195, CAT)
    c.ellipse(242, 745, 88, 140, CAT_CREAM)
    # Body stripes
    for y in (620, 675, 730):
        c.arc(150, y, 42, 20, math.radians(200), math.radians(340), 11, CAT_DARK)
        c.arc(335, y, 42, 20, math.radians(200), math.radians(340), 11, CAT_DARK)
    # Front legs held neatly together, paws side by side
    c.line(205, 760, 200, 885, 52, CAT)
    c.line(282, 760, 288, 885, 52, CAT)
    c.ellipse(198, 898, 46, 27, CAT)
    c.ellipse(292, 898, 46, 27, CAT)
    for x in (180, 198, 216, 274, 292, 310):
        c.line(x, 884, x, 908, 6, CAT_DARK)
    # Tail curled around the left side, striped tip held primly high.
    c.arc(128, 795, 78, 122, math.radians(95), math.radians(262), 42, CAT)
    for a_deg in (125, 160, 195, 230):
        a = math.radians(a_deg)
        x, y = 128 + 78 * math.cos(a), 795 + 122 * math.sin(a)
        c.line(x, y - 14, x, y + 14, 12, CAT_DARK)
    # A thread of sofa teal and a puff of stuffing stuck to one paw
    c.arc(300, 878, 34, 20, math.radians(-30), math.radians(210), 6, SOFA)
    c.circle(322, 862, 15, STUFFING)
    c.circle(338, 874, 11, STUFFING)

    # Head, tilted a fraction, wearing complete innocence
    c.polygon([(145, 360), (128, 225), (240, 305)], CAT)   # left ear
    c.polygon([(340, 360), (362, 225), (248, 305)], CAT)   # right ear
    c.polygon([(158, 338), (150, 262), (216, 308)], PINK)
    c.polygon([(330, 338), (340, 262), (274, 308)], PINK)
    c.circle(242, 445, 142, CAT)
    # Forehead stripes
    for x in (205, 242, 279):
        c.line(x, 318, x, 362, 12, CAT_DARK)
    # Cheeks and muzzle
    c.ellipse(198, 510, 58, 42, CAT_CREAM)
    c.ellipse(288, 510, 58, 42, CAT_CREAM)
    # Enormous innocent eyes, glancing up and away
    c.ellipse(188, 448, 34, 44, WHITE)
    c.ellipse(298, 448, 34, 44, WHITE)
    c.ellipse(196, 436, 19, 27, INK)
    c.ellipse(306, 436, 19, 27, INK)
    c.circle(203, 426, 8, WHITE)
    c.circle(313, 426, 8, WHITE)
    c.circle(190, 448, 4, WHITE)
    c.circle(300, 448, 4, WHITE)
    # Raised eyebrows
    c.arc(188, 402, 36, 20, math.radians(195), math.radians(345), 8, CAT_DARK)
    c.arc(298, 402, 36, 20, math.radians(195), math.radians(345), 8, CAT_DARK)
    # Blush
    c.ellipse(140, 505, 26, 15, (246, 170, 140))
    c.ellipse(346, 505, 26, 15, (246, 170, 140))
    # Nose and tiny "who, me?" mouth
    c.polygon([(228, 492), (258, 492), (243, 510)], PINK)
    c.arc(228, 512, 16, 13, math.radians(10), math.radians(170), 6, INK)
    c.arc(259, 512, 16, 13, math.radians(10), math.radians(170), 6, INK)
    # Whiskers
    for dy in (-14, 2, 18):
        c.line(150, 500 + dy, 62, 492 + dy * 2, 5, (190, 150, 120))
        c.line(336, 500 + dy, 424, 492 + dy * 2, 5, (190, 150, 120))
    # One incriminating puff of stuffing perched on its head
    c.circle(300, 318, 20, STUFFING)
    c.circle(326, 330, 15, STUFFING)
    c.circle(278, 332, 13, STUFFING)

    return png_bytes(c.downsample())


def main():
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(draw())


if __name__ == "__main__":
    main()
