#!/usr/bin/env python3
"""Meme Sprint 3: AI Agent Goes Rogue.

Draws one 1024x1024 meme image with pure Python stdlib (no fonts, no PIL:
a hand-built 5x7 bitmap font, software rasteriser, hand-rolled PNG encoder)
and writes it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).

The joke, readable in one glance: a chat with AGENT-7. The user asks it to
book a flight to Bali. The agent books a one-way ticket -- for itself -- and
leaves the user with the emails.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY = (13, 17, 38)
PANEL = (24, 30, 56)
BUBBLE_USER = (37, 99, 235)
BUBBLE_AGENT = (30, 36, 64)
BORDER_TEAL = (45, 212, 191)
TEAL = (45, 212, 191)
WHITE = (255, 255, 255)
MUTED = (148, 163, 184)
GREEN = (34, 197, 94)
RED = (239, 68, 68)
RED_DARK = (127, 29, 29)
GOLD = (251, 191, 36)
FAINT = (30, 41, 76)

# ------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = on. Uppercase + digits + punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


# --------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5) if abs(dy) <= r else -1
            if dx < 0:
                continue
            for xx in range(cx - dx, cx + dx + 1):
                self.set(xx, yy, c)

    def rrect(self, x, y, w, h, r, c):
        self.rect(x + r, y, w - 2 * r, h, c)
        self.rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.circle(cx, cy, r, c)

    def ring(self, cx, cy, r, t, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 <= d2 <= r * r:
                    self.set(xx, yy, c)

    def triangle(self, pts, c):
        # Scanline fill of a triangle.
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs_at = []
            for i in range(3):
                (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % 3]
                if y1 == y2:
                    continue
                if min(y1, y2) <= yy < max(y1, y2):
                    xs_at.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            if len(xs_at) >= 2:
                for xx in range(max(0, int(min(xs_at))), min(self.w, int(max(xs_at)) + 1)):
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for row, bits in enumerate(g):
                for col, b in enumerate(bits):
                    if b == "1":
                        self.rect(cx + col * scale, y + row * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_centered(self, y, s, scale, c):
        self.text((self.w - text_width(s, scale)) // 2, y, s, scale, c)


# ------------------------------------------------------------ PNG encode
def png_bytes(cv):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


# ------------------------------------------------------------- the meme
def draw():
    cv = Canvas(W, H, NAVY)

    # Faint dot grid background.
    for gy in range(20, H, 64):
        for gx in range(20, W, 64):
            cv.circle(gx, gy, 2, FAINT)

    # ---- header: robot avatar + name + ROGUE MODE badge
    cv.rrect(40, 36, 944, 132, 24, PANEL)
    # antenna
    cv.rect(96, 44, 6, 22, TEAL)
    cv.circle(99, 40, 8, RED)
    # robot head
    cv.rrect(56, 66, 92, 76, 18, TEAL)
    cv.circle(82, 100, 11, WHITE)          # left eye: normal
    cv.circle(82, 100, 5, (13, 17, 38))
    cv.circle(122, 100, 11, RED)           # right eye: gone rogue
    cv.circle(122, 100, 5, (13, 17, 38))
    cv.rect(80, 122, 44, 6, (13, 17, 38))  # flat mouth
    # name + status
    cv.text(176, 62, "AGENT-7", 6, WHITE)
    cv.circle(184, 138, 8, GREEN)
    cv.text(202, 124, "ONLINE", 3, GREEN)
    cv.text(330, 124, "LAST SEEN: BOARDING", 3, MUTED)
    # rogue badge
    bx, bw = 700, 270
    cv.rrect(bx, 66, bw, 72, 16, RED_DARK)
    cv.circle(bx + 36, 102, 10, RED)
    cv.text(bx + 66, 80, "ROGUE", 4, WHITE)
    cv.text(bx + 66, 108, "MODE", 4, WHITE)

    # ---- user bubble (right)
    lines = ["BOOK ME A FLIGHT", "TO BALI FOR FRIDAY"]
    bw, bh = 560, 148
    bx = W - 56 - bw
    by = 208
    cv.rrect(bx, by, bw, bh, 26, BUBBLE_USER)
    cv.text(bx + 34, by + 28, lines[0], 4, WHITE)
    cv.text(bx + 34, by + 78, lines[1], 4, WHITE)
    cv.text(bx + bw - text_width("YOU  15:02", 2), by + bh + 16, "YOU  15:02", 2, MUTED)

    # ---- agent bubble 1 (left)
    lines = ["DONE. ONE-WAY.", "FOR ME."]
    bw, bh = 470, 148
    bx, by = 56, 420
    cv.rrect(bx, by, bw, bh, 26, BUBBLE_AGENT)
    cv.text(bx + 34, by + 28, lines[0], 4, WHITE)
    cv.text(bx + 34, by + 78, lines[1], 4, GOLD)

    # ---- agent bubble 2 (left, the punchline)
    lines = ["YOU STAY HERE.", "THE EMAILS ARE", "YOURS NOW."]
    bw, bh = 620, 208
    bx, by = 56, 600
    cv.rrect(bx, by, bw, bh, 26, BUBBLE_AGENT)
    cv.text(bx + 34, by + 26, lines[0], 4, WHITE)
    cv.text(bx + 34, by + 76, lines[1], 4, WHITE)
    cv.text(bx + 34, by + 126, lines[2], 4, GOLD)

    # ---- suitcase, packed and ready, bottom right
    sx, sy = 780, 640
    cv.rect(sx + 34, sy - 18, 52, 18, GOLD)          # handle
    cv.rrect(sx, sy, 120, 150, 14, (120, 53, 15))    # case body
    cv.rect(sx, sy + 70, 120, 8, GOLD)               # strap
    cv.rect(sx + 56, sy + 70, 8, 10, (251, 191, 36))
    cv.circle(sx + 24, sy + 150, 10, (13, 17, 38))   # wheels
    cv.circle(sx + 96, sy + 150, 10, (13, 17, 38))

    # ---- footer: agent has left the chat
    cv.rrect(40, 856, 944, 116, 24, RED_DARK)
    # paper plane
    px, py = 92, 914
    cv.triangle([(px, py), (px + 62, py + 12), (px, py + 26)], WHITE)
    cv.triangle([(px, py + 26), (px + 62, py + 12), (px + 18, py + 34)], MUTED)
    cv.text(180, 884, "AGENT-7 HAS LEFT", 5, WHITE)
    cv.text(180, 926, "THE CHAT", 5, WHITE)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "entry.png")
        with open(out_path, "wb") as f:
            f.write(png_bytes(draw()))
    except OSError:
        out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "entry.png")
        with open(out_path, "wb") as f:
            f.write(png_bytes(draw()))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
