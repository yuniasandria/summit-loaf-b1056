"""Summit Loaf: a tiny robot hoists a giant lopsided sourdough like a trophy.

Stdlib-only, deterministic. Renders at 2x and box-downsamples to 1024x1024 PNG.
"""
import math
import os
import struct
import zlib
from pathlib import Path

SS = 2
W = H = 1024 * SS
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    row = bytes(c) * (x1 - x0 + 1)
    buf[i:i + len(row)] = row


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * SS), int(y1 * SS)):
        span(y, int(x0 * SS), int(x1 * SS), c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.hypot(rx, ry)
    x_lo, x_hi = int((cx - ext) * SS), int((cx + ext) * SS)
    y_lo, y_hi = int((cy - ext) * SS), int((cy + ext) * SS)
    for y in range(y_lo, y_hi + 1):
        py = y / SS - cy
        # solve the rotated-ellipse row span analytically
        # ((dx*ca+py*sa)/rx)^2 + ((-dx*sa+py*ca)/ry)^2 <= 1  -> quadratic in dx
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * py * sa * ca * (1 / rx ** 2 - 1 / ry ** 2)
        C = (py * sa / rx) ** 2 + (py * ca / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        d0 = (-B - root) / (2 * A)
        d1 = (-B + root) / (2 * A)
        span(y, int((cx + d0) * SS), int((cx + d1) * SS), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, int(nodes[i]), int(nodes[i + 1]), c)


def capsule(x0, y0, x1, y1, r, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 4))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def sparkle(cx, cy, r, c):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], c)


CREAM = (255, 243, 214)
TEAL = (23, 126, 137)
TEAL_L = (42, 157, 143)
INK = (38, 48, 64)
CRUST = (217, 130, 43)
CRUST_D = (166, 84, 24)
CRUST_L = (242, 169, 80)
CRUMB = (255, 224, 168)
WHITE = (252, 250, 244)
CORAL = (228, 87, 46)
RED = (214, 40, 57)
PINK = (255, 150, 150)
YELLOW = (255, 209, 102)
STEEL = (84, 96, 110)


def draw():
    # warm gradient backdrop
    for y in range(H):
        t = y / H
        c = tuple(int(CREAM[i] + ((255, 205, 140)[i] - CREAM[i]) * t) for i in range(3))
        span(y, 0, W - 1, c)
    # big teal arch disc for silhouette contrast
    circle(512, 468, 452, TEAL)
    circle(512, 468, 416, TEAL_L)
    circle(512, 468, 416, TEAL_L)
    # floor
    rect(0, 848, 1024, 1024, (181, 101, 29))
    rect(0, 848, 1024, 866, (146, 74, 20))
    for x in range(90, 1024, 150):
        capsule(x, 880, x - 46, 1024, 5, (146, 74, 20))
    ellipse(512, 952, 330, 52, (146, 74, 20))
    ellipse(512, 946, 330, 50, (205, 128, 52))

    # ---- giant lopsided loaf, tilted, drooping lobe on the right ----
    ellipse(522, 312, 372, 228, CRUST_D, rot=-16)
    ellipse(796, 452, 128, 176, CRUST_D, rot=18)
    ellipse(512, 300, 360, 216, CRUST, rot=-16)
    ellipse(788, 444, 116, 164, CRUST, rot=18)
    ellipse(430, 232, 250, 128, CRUST_L, rot=-16)
    ellipse(770, 420, 72, 110, CRUST_L, rot=18)
    # scoring slashes
    for (x0, y0, x1, y1) in ((300, 300, 420, 238), (450, 330, 580, 262), (600, 352, 716, 292)):
        capsule(x0, y0, x1, y1, 17, CRUST_D)
        capsule(x0, y0 - 6, x1, y1 - 6, 12, CRUMB)
    capsule(742, 392, 812, 486, 13, CRUST_D)
    capsule(742, 386, 812, 480, 9, CRUMB)
    # flour dusting on the crust
    for cx, cy, r in ((356, 196, 26), (520, 168, 20), (648, 226, 16), (282, 330, 15), (700, 150, 13)):
        circle(cx, cy, r, (255, 240, 210))
    # summit flag planted in the peak
    capsule(646, 196, 646, 66, 7, INK)
    poly([(646, 66), (762, 92), (646, 124)], RED)
    circle(646, 62, 13, YELLOW)

    # ---- tray held overhead ----
    ellipse(512, 552, 342, 44, INK)
    ellipse(512, 544, 342, 42, STEEL)
    ellipse(512, 536, 300, 32, (150, 163, 178))

    # ---- arms up, straining proudly, red oven mitts on the tray ----
    capsule(398, 780, 300, 592, 34, INK)
    capsule(626, 780, 724, 592, 34, INK)
    capsule(398, 780, 300, 592, 26, TEAL)
    capsule(626, 780, 724, 592, 26, TEAL)
    circle(292, 578, 52, INK)
    circle(732, 578, 52, INK)
    circle(292, 572, 46, RED)
    circle(732, 572, 46, RED)
    circle(268, 548, 20, RED)
    circle(756, 548, 20, RED)

    # ---- tiny robot body with coral apron ----
    rrect(376, 716, 648, 946, 76, INK)
    rrect(388, 726, 636, 936, 66, WHITE)
    poly([(440, 760), (584, 760), (616, 936), (408, 936)], CORAL)
    poly([(440, 760), (584, 760), (592, 812), (432, 812)], (196, 64, 32))
    rrect(468, 856, 556, 918, 16, (196, 64, 32))
    # wheat stalk emblem on the apron
    capsule(512, 848, 512, 788, 5, YELLOW)
    for dy in (0, 22, 44):
        ellipse(494, 800 + dy, 20, 10, YELLOW, rot=-38)
        ellipse(530, 800 + dy, 20, 10, YELLOW, rot=38)
    # feet
    ellipse(442, 958, 66, 26, INK)
    ellipse(582, 958, 66, 26, INK)

    # ---- head: big earnest face gazing up at the loaf ----
    circle(330, 648, 34, INK)
    circle(694, 648, 34, INK)
    circle(330, 648, 24, YELLOW)
    circle(694, 648, 24, YELLOW)
    rrect(338, 528, 686, 752, 96, INK)
    rrect(350, 538, 674, 742, 88, WHITE)
    rrect(382, 568, 642, 716, 64, INK)
    # eyes looking up
    circle(458, 632, 40, WHITE)
    circle(566, 632, 40, WHITE)
    circle(458, 618, 21, INK)
    circle(566, 618, 21, INK)
    circle(450, 610, 8, WHITE)
    circle(558, 610, 8, WHITE)
    # proud raised brows
    capsule(420, 578, 494, 566, 9, WHITE)
    capsule(530, 566, 604, 578, 9, WHITE)
    # open delighted smile
    ellipse(512, 688, 44, 28, (120, 32, 40))
    ellipse(512, 700, 28, 14, PINK)
    rrect(484, 664, 540, 682, 8, WHITE)
    # rosy cheeks + flour smudge
    ellipse(412, 682, 30, 18, PINK)
    ellipse(612, 682, 30, 18, PINK)
    circle(628, 560, 22, (255, 240, 210))
    circle(402, 724, 16, (255, 240, 210))
    # tilted chef hat flopped to one side
    ellipse(368, 540, 74, 52, INK, rot=-24)
    ellipse(368, 532, 68, 47, WHITE, rot=-24)
    circle(330, 500, 42, WHITE)
    circle(384, 488, 48, WHITE)
    circle(428, 512, 38, WHITE)
    capsule(318, 552, 436, 512, 13, (226, 232, 240))

    # arms redrawn over the body so the hoist reads at thumbnail size
    capsule(402, 796, 298, 596, 36, INK)
    capsule(622, 796, 726, 596, 36, INK)
    capsule(402, 796, 298, 596, 27, TEAL)
    capsule(622, 796, 726, 596, 27, TEAL)
    circle(292, 578, 54, INK)
    circle(732, 578, 54, INK)
    circle(292, 572, 47, RED)
    circle(732, 572, 47, RED)
    circle(266, 546, 20, RED)
    circle(758, 546, 20, RED)
    capsule(262, 584, 322, 560, 7, (160, 24, 40))
    capsule(762, 584, 702, 560, 7, (160, 24, 40))

    # flour clouds + sparkles around the triumph
    for cx, cy, r in ((196, 620, 34), (240, 646, 26), (828, 620, 34), (784, 648, 25),
                      (150, 420, 24), (876, 400, 26)):
        circle(cx, cy, r, (255, 248, 230))
    for cx, cy, r in ((150, 210, 34), (884, 180, 40), (920, 330, 26), (104, 340, 24)):
        sparkle(cx, cy, r, YELLOW)


def png_bytes():
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch] + 2) // 4)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    out = os.environ.get("ENTRY_OUT") or os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out:
        path = Path(out)
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            path = path / "entry.png"
    elif Path("/output").is_dir():
        path = Path("/output/entry.png")
    else:
        path = Path("entry.png")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes())
    print(path)


if __name__ == "__main__":
    main()
