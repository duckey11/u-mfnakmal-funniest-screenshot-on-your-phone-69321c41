# makefun anchor 1f22369eb41f99442ab3d7785bef0fd2a8724098 round 34562717
"""Funniest Screenshot On Your Phone - pure stdlib PNG renderer.

Draws a single 576x1024 phone screenshot (WhatsApp family group chat
where everyone laughs at an alarm going off on a national holiday)
using only the Python standard library: no Pillow, no fonts from disk,
no network, no files outside this repo. Deterministic: two runs are
byte-identical.
"""

import math
import os
import struct
import zlib

W = 576
H = 1024
OUT_DIR = "/output"
OUT_PATH = "/output/entry.png"


# ---------------------------------------------------------------- raster
def rgb(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


BUF = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        BUF[o] = c[0]
        BUF[o + 1] = c[1]
        BUF[o + 2] = c[2]


def fill_rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        BUF[o:o + len(row)] = row


def blend_rect(x, y, w, h, c, alpha):
    """Flat semi-transparent fill (alpha 0..255) over existing pixels."""
    inv = 255 - alpha
    for yy in range(max(0, y), min(H, y + h)):
        for xx in range(max(0, x), min(W, x + w)):
            o = (yy * W + xx) * 3
            BUF[o] = (c[0] * alpha + BUF[o] * inv) // 255
            BUF[o + 1] = (c[1] * alpha + BUF[o + 1] * inv) // 255
            BUF[o + 2] = (c[2] * alpha + BUF[o + 2] * inv) // 255


def fill_circle(cx, cy, r, c):
    if r <= 0:
        return
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)


def fill_ellipse(cx, cy, rx, ry, c):
    if rx <= 0 or ry <= 0:
        return
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)


def ring(cx, cy, r, thick, c, bg):
    """Ring of colour c on background bg (draw outer, then bg inner)."""
    fill_circle(cx, cy, r, c)
    fill_circle(cx, cy, r - thick, bg)


def rounded_rect(x, y, w, h, r, c):
    if w <= 0 or h <= 0:
        return
    r = min(r, w // 2, h // 2)
    fill_rect(x + r, y, w - 2 * r, h, c)
    fill_rect(x, y + r, w, h - 2 * r, c)
    fill_circle(x + r, y + r, r, c)
    fill_circle(x + w - r - 1, y + r, r, c)
    fill_circle(x + r, y + h - r - 1, r, c)
    fill_circle(x + w - r - 1, y + h - r - 1, r, c)


def draw_line(x0, y0, x1, y1, thick, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    rad = max(1, thick // 2)
    for i in range(steps + 1):
        t = i / float(steps)
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        fill_circle(x, y, rad, c)


def draw_arc(cx, cy, r, a0, a1, c, thick=3):
    rad = max(1, thick // 2)
    a = a0
    while a <= a1:
        th = math.radians(a)
        x = int(round(cx + r * math.cos(th)))
        y = int(round(cy + r * math.sin(th)))
        fill_circle(x, y, rad, c)
        a += 2


def fill_polygon(points, c):
    if not points:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / float(y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(int(round(xs[i])), y, int(round(xs[i + 1])) - int(round(xs[i])) + 1, 1, c)


def draw_check(x, y, s, c):
    """One tick: polyline (0,6)-(4,10)-(11,1), scaled by s."""
    draw_line(x, y + 6 * s, x + 4 * s, y + 10 * s, 2 * s, c)
    draw_line(x + 4 * s, y + 10 * s, x + 11 * s, y + 1 * s, 2 * s, c)


def draw_double_check(x, y, s, c):
    draw_check(x, y, s, c)
    draw_check(x + 8 * s, y, s, c)


# ---------------------------------------------------------------- font
# 5x7 bitmap font, '1' = on. Rows top to bottom.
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
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "01110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "00010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "01110", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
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
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
}


def text_width(s, scale):
    if not s:
        return 0
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, c):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


# ---------------------------------------------------------------- png
def png_chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    row_len = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(BUF[y * row_len:(y + 1) * row_len])
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


# ---------------------------------------------------------------- scene
BLACK = rgb("#111111")
WHITE = rgb("#FFFFFF")
GREY = rgb("#757575")
TIME_GREY = rgb("#8696A0")
CHAT_BG = rgb("#ECE5DD")
GREEN_DARK = rgb("#075E54")
GREEN = rgb("#25D366")
GREEN_LIGHT = rgb("#DCF8C6")
RED = rgb("#E53935")
YELLOW = rgb("#FFD93B")
BLUE_TICK = rgb("#53BDEB")


def laughing_face(cx, cy, r):
    fill_circle(cx, cy, r, YELLOW)
    # closed laughing eyes: two downward arcs
    draw_arc(cx - r // 2, cy - r // 4, r // 4, 200, 340, BLACK, 3)
    draw_arc(cx + r // 2, cy - r // 4, r // 4, 200, 340, BLACK, 3)
    # open mouth
    fill_ellipse(cx, cy + r // 3, r // 2, r // 4, BLACK)
    fill_ellipse(cx, cy + r // 3 + 2, r // 3, r // 6, rgb("#7B1F1F"))
    # tears of joy at the sides
    fill_ellipse(cx - r - 2, cy - r // 4, 3, 5, rgb("#29B6F6"))
    fill_ellipse(cx + r + 2, cy - r // 4, 3, 5, rgb("#29B6F6"))


def bubble_in(y, name, name_color, msg, when, face=False, h=58):
    msg_w = text_width(msg, 3)
    time_w = text_width(when, 2)
    face_w = 52 if face else 0
    content = msg_w + 10 + time_w + face_w
    w = 14 + max(text_width(name, 2), content) + 16
    x = 16
    # soft flat shadow
    rounded_rect(x + 3, y + 3, w, h, 14, rgb("#D8D0C3"))
    rounded_rect(x, y, w, h, 14, WHITE)
    fill_polygon([(x + 2, y + 14), (x - 8, y + 22), (x + 2, y + 32)], WHITE)
    draw_text(x + 14, y + 8, name, 2, name_color)
    mx = x + 14
    draw_text(mx, y + 28, msg, 3, BLACK)
    tx = mx + msg_w + 10
    if face:
        laughing_face(tx + 18, y + 38, 17)
        tx += 52
    draw_text(tx, y + 35, when, 2, TIME_GREY)
    return y + h


def draw_scene():
    # whole phone background: white top, chat cream below
    fill_rect(0, 0, W, H, WHITE)
    fill_rect(0, 252, W, 632, CHAT_BG)

    # ---- a. status bar, y 0-40, dark
    fill_rect(0, 0, W, 40, rgb("#141414"))
    draw_text(18, 9, "07:00", 3, WHITE)
    # signal: 4 rising bars
    for i, bh in enumerate((6, 10, 14, 18)):
        fill_rect(372 + i * 9, 30 - bh, 6, bh, WHITE)
    # wifi: arcs + dot
    draw_arc(440, 30, 14, 200, 340, WHITE, 3)
    draw_arc(440, 30, 9, 200, 340, WHITE, 3)
    fill_circle(440, 29, 2, WHITE)
    # battery 1%
    draw_text(458, 13, "1%", 2, WHITE)
    fill_rect(492, 13, 44, 14, RED)  # outline via red frame
    fill_rect(494, 15, 40, 10, rgb("#141414"))
    fill_rect(494, 15, 2, 10, RED)  # 1% sliver
    fill_rect(538, 17, 4, 6, RED)  # nub

    # ---- b. alarm notification card, y 54-168
    rounded_rect(20, 58, 544, 114, 18, rgb("#DDDDDD"))
    rounded_rect(16, 54, 544, 114, 18, WHITE)
    # alarm clock icon: red circle, white face, black hands
    fill_circle(62, 111, 28, RED)
    fill_circle(62, 111, 20, WHITE)
    draw_line(62, 111, 62, 97, 3, BLACK)
    draw_line(62, 111, 72, 115, 3, BLACK)
    draw_line(42, 88, 36, 82, 3, RED)
    draw_line(82, 88, 88, 82, 3, RED)
    draw_text(104, 68, "Alarm 06:30 berbunyi", 3, BLACK)
    draw_text(104, 102, "Hari ini libur nasional", 2, GREY)
    # red "Matikan" button, bottom right of the card
    rounded_rect(438, 118, 106, 34, 17, RED)
    draw_text(450, 128, "Matikan", 2, WHITE)

    # ---- c. WhatsApp header, y 182-252
    fill_rect(0, 182, W, 70, GREEN_DARK)
    fill_circle(42, 217, 23, GREEN)
    draw_text(26, 207, "KB", 3, WHITE)
    draw_text(80, 194, "Keluarga Besar", 3, WHITE)
    draw_text(80, 222, "(47 pesan belum dibaca)", 2, rgb("#A8D5CE"))
    # video-call icon
    rounded_rect(462, 204, 28, 20, 4, WHITE)
    fill_polygon([(490, 204), (508, 214), (490, 224)], WHITE)
    # phone icon: curved handset (arc + earpiece/mouthpiece ends)
    draw_arc(542, 206, 12, 90, 180, WHITE, 5)
    fill_circle(530, 206, 5, WHITE)
    fill_circle(542, 218, 5, WHITE)

    # ---- d. chat area
    # pill HARI INI
    pill1_w = text_width("HARI INI", 2) + 40
    px = (W - pill1_w) // 2
    rounded_rect(px, 264, pill1_w, 26, 13, rgb("#E8EEF2"))
    draw_text(px + 20, 271, "HARI INI", 2, rgb("#54656F"))
    # pill 47 pesan belum dibaca
    pill2_w = text_width("47 pesan belum dibaca", 2) + 40
    px2 = (W - pill2_w) // 2
    rounded_rect(px2, 298, pill2_w, 26, 13, GREEN)
    draw_text(px2 + 20, 305, "47 pesan belum dibaca", 2, WHITE)

    y = 338
    y = bubble_in(y, "Ayah", rgb("#2E7D32"), "wkwk", "06:58") + 10
    y = bubble_in(y, "Kakak", rgb("#1565C0"), "wkwkwk", "06:58") + 10
    y = bubble_in(y, "Paman", rgb("#E65100"), "WKWK", "06:59", face=True, h=72) + 10
    y = bubble_in(y, "Bude", rgb("#6A1B9A"), "wkwkwkwk", "06:59") + 10
    y = bubble_in(y, "Ibu", rgb("#C2185B"), "yang penting hadir, nak", "07:00") + 12

    # outgoing bubble, right aligned, green, double blue ticks
    msg = "wkwk"
    when = "07:00"
    msg_w = text_width(msg, 3)
    time_w = text_width(when, 2)
    tick_w = 22
    w = 14 + msg_w + 10 + time_w + 8 + tick_w + 16
    x = W - 16 - w
    rounded_rect(x + 3, y + 3, w, 58, 14, rgb("#D8D0C3"))
    rounded_rect(x, y, w, 58, 14, GREEN_LIGHT)
    fill_polygon([(x + w - 2, y + 14), (x + w + 8, y + 22), (x + w - 2, y + 32)], GREEN_LIGHT)
    mx = x + 14
    draw_text(mx, y + 19, msg, 3, BLACK)
    tx = mx + msg_w + 10
    draw_text(tx, y + 26, when, 2, TIME_GREY)
    draw_double_check(tx + time_w + 8, y + 24, 1, BLUE_TICK)
    y += 58 + 18

    # typing indicator
    draw_text(16, y, "Ibu sedang mengetik", 2, GREY)
    dot_x = 16 + text_width("Ibu sedang mengetik", 2) + 14
    for i in range(3):
        fill_circle(dot_x + i * 14, y + 7, 4, GREY)

    # ---- e. typing bar y 884-952, nav bar y 952-1024
    fill_rect(0, 884, W, 68, rgb("#F0F0F0"))
    rounded_rect(16, 898, 448, 40, 20, WHITE)
    draw_text(32, 912, "Ketik pesan...", 2, GREY)
    # smiley inside input
    ring(420, 918, 11, 2, GREY, WHITE)
    fill_circle(416, 915, 1, GREY)
    fill_circle(424, 915, 1, GREY)
    draw_arc(420, 918, 5, 20, 160, GREY, 2)
    # mic button
    fill_circle(520, 918, 20, GREEN)
    rounded_rect(516, 906, 8, 16, 4, WHITE)
    draw_arc(520, 922, 8, 20, 160, WHITE, 3)
    draw_line(520, 930, 520, 936, 2, WHITE)

    fill_rect(0, 952, W, 72, rgb("#000000"))
    # back: triangle pointing left
    fill_polygon([(96, 988), (124, 972), (124, 1004)], WHITE)
    # home: ring
    ring(288, 988, 14, 3, WHITE, rgb("#000000"))
    # recent: square outline
    fill_rect(454, 974, 28, 28, WHITE)
    fill_rect(457, 977, 22, 22, rgb("#000000"))


def main():
    draw_scene()
    os.makedirs(OUT_DIR, exist_ok=True)
    write_png(OUT_PATH)


if __name__ == "__main__":
    main()
