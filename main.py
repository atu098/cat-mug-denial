#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

A square visual gag drawn with nothing but the Python standard library:
an orange tabby sits bolt upright beside a tipped-over mug, paws neat,
eyes enormous, while a trail of coffee paw-prints leads straight to it.
"""

# Draft notes (cat-mug-denial):
# 1. The joke must read in one glance: calm cat, fallen mug, brown spill.
# 2. Cat goes left-of-centre and big; the mug gets the right third.
# 3. Innocence is sold by scale: huge white eyes, tiny mouth, raised brows.
# 4. Pupils glance away from the mug, never at it -- classic denial.
# 5. One front paw is raised beside the cheek, like swearing an oath.
# 6. The other paw sits neatly on top of its pair, suspiciously tidy.
# 7. Coffee paw-prints walk from the puddle to the cat: damning evidence.
# 8. A coffee smudge on the raised paw contradicts the whole performance.
# 9. The mug lies on its side with its mouth facing the spill, handle up.
# 10. Spill is a glossy blob with highlights, splashes and table-edge drips.
# 11. Warm cream wall and wood table keep the orange cat the loudest shape.
# 12. Teal mug contrasts with orange fur so both actors pop at thumbnail size.
# 13. A speech bubble says WASN'T ME. -- the caption the face is already making.
# 14. Thick dark-brown outlines keep every shape legible when shrunk.
# 15. Blush cheeks and a curled tail keep it cute, not guilty-scary.
# 16. Everything is flat shapes with scanline fills; no image assets at all.
# 17. Rendered at 2x and box-downsampled for smooth edges without PIL.
# 18. Output is a hand-encoded PNG (zlib + struct), 1024x1024, well under 1 MiB.

import math
import os
import struct
import zlib

W = 1024          # logical canvas, square as the brief asks
SS = 2            # supersampling factor for anti-aliased edges
CW = W * SS       # physical canvas width/height

# Palette: warm kitchen, orange cat, teal mug, coffee brown.
INK = (74, 44, 32)
WALL_TOP = (253, 238, 205)
WALL_BOT = (246, 205, 155)
TABLE_TOP = (196, 128, 76)
TABLE_BOT = (150, 88, 50)
TABLE_LINE = (122, 68, 38)
FUR = (244, 150, 62)
FUR_DARK = (214, 108, 40)
FUR_LIGHT = (255, 186, 105)
CREAM = (255, 240, 214)
PINK = (244, 130, 140)
BLUSH = (250, 165, 150)
TEAL = (32, 150, 155)
TEAL_DARK = (20, 110, 118)
TEAL_LIGHT = (96, 196, 198)
COFFEE = (92, 52, 28)
COFFEE_DARK = (64, 34, 18)
COFFEE_LIGHT = (150, 96, 52)
WHITE = (255, 253, 248)
BLACK = (38, 28, 26)


class Canvas:
    """Tiny RGB rasteriser: scanline shapes on a bytearray."""

    def __init__(self):
        self.px = bytearray(CW * CW * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= CW:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            r, g, b = color
            for i in range(base, base + n * 3, 3):
                self.px[i] = (r * alpha + self.px[i] * inv) // 255
                self.px[i + 1] = (g * alpha + self.px[i + 1] * inv) // 255
                self.px[i + 2] = (b * alpha + self.px[i + 2] * inv) // 255

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if y1 == y2:
                    continue
                if min(y1, y2) <= yy < max(y1, y2):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        """Thick round-capped line: a quad plus a disc at each end.

        Scanline fills keep this fast enough to run in a couple of
        seconds, where a per-pixel distance test took twenty.
        """
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
        self.circle(x1, y1, width / 2, color, alpha)
        self.circle(x2, y2, width / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        """Elliptical arc stroke, angles in degrees (0 = east, clockwise)."""
        steps = max(24, int(abs(a1 - a0) * 2))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], pt[0], pt[1], width, color, alpha)
            prev = pt

    def rounded_rect(self, x, y, w, h, r, color, alpha=255):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color, alpha)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, outline=INK, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, fill)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# 5x7 bitmap glyphs for the speech bubble, drawn as chunky blocks.
FONT = {
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}


def draw_text(c, text, cx, cy, scale, color):
    width = len(text) * 6 * scale - scale
    x = cx - width / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    # Full-size blocks merge into solid strokes; inset
                    # blocks read as dotted printer text at a glance.
                    c.rect(x + col * scale, y + row * scale, scale, scale, color)
        x += 6 * scale


def paw_print(c, cx, cy, size, angle_deg, color=COFFEE, alpha=235):
    """One coffee paw-print: a pad plus four toes, rotated as a group."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca

    px, py = place(0, size * 0.22)
    c.ellipse(px, py, size * 0.66, size * 0.52, color, alpha)
    # Toes huddle close to the pad; spread wider they read as beans.
    for dx, dy, s in ((-0.62, -0.38, 0.30), (-0.22, -0.62, 0.34),
                      (0.22, -0.62, 0.34), (0.62, -0.38, 0.30)):
        tx, ty = place(dx * size, dy * size)
        c.ellipse(tx, ty, size * s, size * s * 1.25, color, alpha)


def draw_background(c):
    # Wall gradient, then a soft spotlight halo behind the cat.
    for y in range(0, 640):
        c.rect(0, y, W, 1, lerp(WALL_TOP, WALL_BOT, y / 640))
    c.ellipse(380, 470, 360, 360, (255, 246, 220), alpha=70)
    c.ellipse(380, 470, 280, 280, (255, 250, 232), alpha=60)
    # Framed picture of a fish, hung slightly crooked -- another alibi prop.
    c.polygon([(92, 108), (292, 92), (300, 252), (100, 268)], INK)
    c.polygon([(106, 120), (280, 106), (287, 240), (113, 254)], (214, 238, 240))
    c.ellipse(196, 178, 62, 30, TEAL)
    c.polygon([(248, 178), (282, 150), (282, 206)], TEAL_DARK)
    c.circle(162, 168, 7, WHITE)
    c.circle(162, 168, 3.5, BLACK)
    c.arc(150, 182, 16, 10, 300, 60, 5, TEAL_DARK)
    # Table: warm wood with plank seams and a darker front edge.
    for y in range(640, W):
        c.rect(0, y, W, 1, lerp(TABLE_TOP, TABLE_BOT, (y - 640) / 384))
    c.rect(0, 636, W, 10, TABLE_LINE)
    for y in (730, 828, 926):
        c.rect(0, y, W, 5, TABLE_LINE, alpha=130)
    for x in (150, 520, 860):
        c.rect(x, 646, 5, 378, TABLE_LINE, alpha=70)
    for x, y, ln in ((90, 700, 180), (640, 790, 220), (180, 890, 260),
                     (700, 960, 200), (60, 985, 150)):
        c.line(x, y, x + ln, y + 6, 4, TABLE_LINE, alpha=60)


def draw_spill(c):
    # Soft shadow, then the glossy puddle sprawling left from the mug.
    # Kept right and low so the cat's body does not swallow the spill.
    c.ellipse(770, 872, 250, 46, (90, 50, 26), alpha=55)
    blobs = [(730, 838, 185, 50), (615, 862, 140, 42), (835, 822, 135, 42),
             (525, 884, 88, 30), (690, 886, 165, 38), (895, 858, 88, 30),
             (580, 832, 76, 24)]
    for cx, cy, rx, ry in blobs:
        c.ellipse(cx, cy, rx, ry, COFFEE)
    for cx, cy, rx, ry in blobs[:4]:
        c.ellipse(cx - rx * 0.25, cy - ry * 0.3, rx * 0.55, ry * 0.45,
                  COFFEE_LIGHT, alpha=90)
    # Splash droplets flung clear of the main puddle.
    for cx, cy, r in ((430, 800, 13), (472, 762, 9), (905, 760, 11),
                      (940, 812, 8), (395, 852, 8), (660, 742, 8),
                      (760, 730, 6), (520, 720, 6)):
        c.circle(cx, cy, r, COFFEE)
        c.circle(cx - r * 0.3, cy - r * 0.3, r * 0.35, COFFEE_LIGHT)
    # No drips or tendrils below the puddle: with no table front face
    # in frame, anything hanging under it reads as a table leg or a
    # separate dark oval instead of coffee.


def draw_mug(c):
    # Tipped on its side: mouth at left facing the spill, base at right,
    # handle arched on top like it is waving for help.
    c.arc(838, 668, 74, 58, 180, 360, 30, INK)          # handle outline
    c.arc(838, 668, 74, 58, 180, 360, 17, TEAL_DARK)    # handle
    body = [(706, 668), (918, 640), (936, 806), (724, 838)]
    c.polygon([(x + (6 if x > 820 else -6), y + (6 if y > 740 else -6))
               for x, y in body], INK)
    c.polygon(body, TEAL)
    # Belly band and a cream stripe, now running sideways.
    c.polygon([(792, 656), (848, 649), (858, 822), (802, 829)], TEAL_LIGHT)
    c.polygon([(852, 648), (868, 646), (878, 820), (862, 822)], CREAM)
    # Base rim at the right end.
    c.ellipse(926, 724, 26, 84, INK)
    c.ellipse(926, 724, 18, 76, TEAL_DARK)
    # Mouth: dark coffee still clinging inside the rim.
    c.ellipse(714, 753, 34, 88, INK)
    c.ellipse(714, 753, 26, 80, CREAM)
    c.ellipse(710, 760, 20, 68, COFFEE_DARK)
    c.ellipse(704, 724, 8, 26, COFFEE_LIGHT, alpha=160)
    # A last dribble escaping the lower lip.
    c.line(706, 830, 668, 852, 16, COFFEE)
    c.circle(662, 856, 12, COFFEE)


def draw_cat(c):
    # Tail curling around the right side, tip twitching up.
    c.arc(560, 838, 150, 84, -30, 190, 58, INK)
    c.arc(560, 838, 150, 84, -30, 190, 44, FUR)
    for a in (10, 55, 100, 145):
        x = 560 + 150 * math.cos(math.radians(a))
        y = 838 + 84 * math.sin(math.radians(a))
        c.line(x, y - 18, x, y + 18, 13, FUR_DARK)
    # Raised arm first, elbow kicked out past the silhouette, so the
    # body covers its shoulder end and the forearm emerges beside the
    # cheek instead of floating or showing a rounded stump on the belly.
    for x1, y1, x2, y2 in ((500, 700, 648, 648), (648, 648, 614, 556)):
        c.line(x1, y1, x2, y2, 66, INK)
    for x1, y1, x2, y2 in ((500, 700, 648, 648), (648, 648, 614, 556)):
        c.line(x1, y1, x2, y2, 52, FUR)
    # Sitting body: a plump pear with a cream belly.
    c.outlined_ellipse(382, 726, 208, 224, FUR, ow=8)
    c.ellipse(382, 766, 128, 158, CREAM)
    for sx, sy in ((212, 640), (200, 716), (552, 640), (564, 716)):
        c.line(sx, sy, sx + (34 if sx < 382 else -34), sy + 12, 15, FUR_DARK)
    # Haunches and the two neat front paws planted in front.
    c.outlined_ellipse(232, 896, 96, 62, FUR, ow=7)
    c.outlined_ellipse(532, 896, 96, 62, FUR, ow=7)
    for px in (232, 532):
        for dx in (-34, 0, 34):
            c.line(px + dx, 874, px + dx, 900, 6, INK)
    c.rounded_rect(314, 742, 62, 196, 31, INK)
    c.rounded_rect(322, 750, 46, 188, 23, FUR_LIGHT)
    c.rounded_rect(390, 742, 62, 196, 31, INK)
    c.rounded_rect(398, 750, 46, 188, 23, FUR_LIGHT)
    c.outlined_ellipse(345, 942, 52, 34, CREAM, ow=7)
    c.outlined_ellipse(421, 942, 52, 34, CREAM, ow=7)
    for px in (345, 421):
        for dx in (-20, 0, 20):
            c.line(px + dx, 924, px + dx, 946, 6, INK)

    # Ears first (behind the head), pink inners.
    for pts, inner in (
            ([(238, 330), (262, 168), (392, 252)], [(272, 302), (284, 214), (356, 262)]),
            ([(526, 330), (502, 168), (372, 252)], [(492, 302), (480, 214), (408, 262)])):
        c.polygon([(x + (8 if x < 382 else -8), y - 4) for x, y in pts], INK)
        c.polygon(pts, FUR)
        c.polygon(inner, PINK)
    # Head: big, round, impossible to suspect.
    c.outlined_ellipse(382, 438, 196, 178, FUR, ow=8)
    c.ellipse(382, 512, 128, 92, CREAM)  # muzzle patch
    # Forehead tabby stripes.
    for dx, ln in ((-64, 44), (0, 56), (64, 44)):
        c.line(382 + dx, 282, 382 + dx, 282 + ln, 15, FUR_DARK)
    for sx, sy, ex in ((208, 420, 248), (556, 420, 516)):
        c.line(sx, sy, ex, sy + 16, 13, FUR_DARK)
        c.line(sx, sy + 52, ex, sy + 62, 13, FUR_DARK)
    # Raised innocent brows.
    c.arc(306, 352, 52, 30, 195, 340, 11, INK)
    c.arc(458, 352, 52, 30, 200, 345, 11, INK)
    # Enormous eyes, pupils glancing up-left, away from the crime scene.
    for ex in (306, 458):
        c.outlined_ellipse(ex, 438, 56, 68, WHITE, ow=7)
        c.circle(ex - 18, 414, 27, (64, 140, 90))     # green iris
        c.circle(ex - 18, 414, 15, BLACK)             # pupil
        c.circle(ex - 27, 402, 9, WHITE)              # sparkle
        c.circle(ex - 6, 428, 4.5, WHITE)
    # Blush, nose, and the tiniest 'o' of a mouth.
    c.ellipse(252, 528, 40, 24, BLUSH, alpha=170)
    c.ellipse(512, 528, 40, 24, BLUSH, alpha=170)
    c.polygon([(360, 516), (404, 516), (382, 542)], INK)
    c.polygon([(366, 519), (398, 519), (382, 538)], PINK)
    c.outlined_ellipse(382, 566, 15, 18, (120, 60, 55), ow=5)
    # Whiskers, fanned wide and trembling with virtue.
    for sx, sy, ex, ey in ((268, 520, 128, 492), (266, 546, 122, 546),
                           (270, 570, 140, 602), (496, 520, 636, 492),
                           (498, 546, 642, 546), (494, 570, 624, 602)):
        c.line(sx, sy, ex, ey, 6, INK, alpha=200)

    # The raised paw of oath, up beside the right cheek -- coffee-stained.
    c.outlined_ellipse(614, 522, 52, 60, CREAM, ow=7)
    for dx, dy in ((-30, -34), (0, -44), (30, -34)):
        c.circle(614 + dx, 522 + dy, 15, CREAM)
        c.arc(614 + dx, 522 + dy, 15, 15, 180, 360, 5, INK)
    c.ellipse(614, 536, 24, 18, PINK)                 # paw pad
    for dx in (-28, 0, 28):
        c.ellipse(614 + dx, 500, 10, 13, PINK)
    c.ellipse(590, 560, 20, 13, COFFEE, alpha=210)    # the stain gives it away
    c.circle(576, 576, 8, COFFEE, alpha=210)


def draw_bubble(c):
    # Speech bubble, tail pointing down-left at the accused.
    c.polygon([(640, 216), (596, 300), (706, 232)], INK)
    c.polygon([(646, 210), (612, 278), (700, 224)], WHITE)
    c.rounded_rect(584, 66, 398, 168, 52, INK)
    c.rounded_rect(592, 74, 382, 152, 46, WHITE)
    draw_text(c, "WASN'T", 783, 122, 9, INK)
    draw_text(c, "ME.", 783, 188, 9, INK)


def render():
    c = Canvas()
    draw_background(c)
    draw_spill(c)
    draw_cat(c)
    draw_mug(c)
    draw_bubble(c)
    # Paw-prints last, on open wood in the foreground where they cannot
    # hide under the cat: the trail walks from the puddle to its feet.
    # Toes point up-left, toward the cat: the classic paw-print icon
    # reads instantly, where a sideways print dissolved into beans.
    paw_print(c, 668, 958, 36, -25)
    paw_print(c, 568, 986, 34, -10)
    paw_print(c, 762, 980, 30, -35, alpha=195)
    paw_print(c, 468, 984, 30, -18, alpha=215)
    return c


def downsample(c):
    """Box-filter the 2x canvas down to 1024x1024 RGB rows."""
    rows = []
    src = c.px
    for y in range(W):
        row = bytearray(W * 3)
        top = (2 * y) * CW * 3
        bot = top + CW * 3
        for x in range(W):
            i = top + 2 * x * 3
            j = bot + 2 * x * 3
            o = x * 3
            row[o] = (src[i] + src[i + 3] + src[j] + src[j + 3]) // 4
            row[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4]) // 4
            row[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5]) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample(render()))
    print(f"wrote {path}: {W}x{W}, {size} bytes")


if __name__ == "__main__":
    main()
