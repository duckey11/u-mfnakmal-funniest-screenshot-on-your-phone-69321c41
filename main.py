# makefun anchor 1f22369eb41f99442ab3d7785bef0fd2a8724098 round 34562717
"""Funniest Screenshot On Your Phone.

Draws one 576x1024 PNG that looks like a genuine Android phone screenshot:
a 1% battery status bar, an alarm notification firing on a national holiday,
and a family WhatsApp group with 47 unread messages that are all just "wkwk".

Stdlib + Pillow only, no network, no external images, fully deterministic.
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 576, 1024
OUT_DIR = "/output"
OUT_PATH = "/output/entry.png"

FONT_DIR = "/usr/share/fonts/truetype/dejavu"

# Palette (WhatsApp-like, real-app colours)
CHAT_BG = (236, 229, 221)        # #ECE5DD
BUBBLE_IN = (255, 255, 255)
BUBBLE_OUT = (220, 248, 198)     # #DCF8C6
WA_DARK = (7, 94, 84)            # #075E54
WA_GREEN = (18, 140, 126)        # #128C7E
SHADE_BG = (38, 38, 38)
STATUS_BG = (20, 20, 20)
RED = (211, 47, 47)
DARK_TEXT = (32, 32, 32)
GRAY_TEXT = (102, 102, 102)
TIME_GRAY = (138, 138, 138)
INPUT_BG = (240, 240, 240)


def load_font(bold, size):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    except Exception:
        try:
            return ImageFont.load_default(size=size)
        except Exception:
            return ImageFont.load_default()


def text_w(font, s):
    return font.getlength(s)


def rounded(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_laugh_face(draw, cx, cy, r=13):
    """Small hand-drawn laughing-crying face (stands in for the emoji)."""
    # Face
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 217, 59),
                 outline=(224, 168, 0), width=2)
    # Closed laughing eyes: two short angled strokes like > <
    draw.line([cx - r + 3, cy - 5, cx - r + 8, cy - 2, cx - r + 3, cy + 1],
              fill=(60, 40, 0), width=2)
    draw.line([cx + r - 3, cy - 5, cx + r - 8, cy - 2, cx + r - 3, cy + 1],
              fill=(60, 40, 0), width=2)
    # Open laughing mouth
    draw.ellipse([cx - 6, cy + 1, cx + 6, cy + 9], fill=(90, 40, 20))
    # Tears of joy
    draw.ellipse([cx - r - 2, cy - 6, cx - r + 3, cy + 1], fill=(66, 165, 245))
    draw.ellipse([cx + r - 3, cy - 6, cx + r + 2, cy + 1], fill=(66, 165, 245))


def draw_status_bar(draw):
    draw.rectangle([0, 0, W, 40], fill=STATUS_BG)
    f_time = load_font(True, 24)
    draw.text((18, 7), "07:00", font=f_time, fill=(255, 255, 255))
    # Signal bars (ascending, right side)
    bx = 384
    for i, h in enumerate((7, 11, 15, 19)):
        draw.rectangle([bx + i * 8, 30 - h, bx + i * 8 + 5, 30], fill=(255, 255, 255))
    # WiFi arcs
    cx, cy = 448, 31
    for r in (7, 12, 17):
        draw.arc([cx - r, cy - r, cx + r, cy + r], start=225, end=315,
                 fill=(255, 255, 255), width=2)
    draw.ellipse([cx - 2, cy - 3, cx + 2, cy + 1], fill=(255, 255, 255))
    # Battery percentage + red battery icon
    f_pct = load_font(True, 20)
    draw.text((470, 9), "1%", font=f_pct, fill=(255, 255, 255))
    draw.rounded_rectangle([512, 12, 550, 28], radius=4, outline=RED, width=2)
    draw.rectangle([514, 14, 516, 26], fill=RED)  # 1% sliver of charge
    draw.rectangle([552, 17, 556, 23], fill=RED)  # battery nub


def draw_alarm_card(draw, img):
    # Soft drop shadow on its own layer (blurred, composited under the card)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([16, 58, 560, 172], radius=20, fill=(0, 0, 0, 90))
    layer = layer.filter(ImageFilter.GaussianBlur(6))
    base = img.convert("RGBA")
    base.alpha_composite(layer)
    img.paste(base.convert("RGB"), (0, 0))
    draw = ImageDraw.Draw(img)
    rounded(draw, [16, 54, 560, 168], 20, fill=(255, 255, 255))
    # Alarm-clock icon: red circle, white clock face + bells
    draw.ellipse([36, 85, 88, 137], fill=RED)
    draw.ellipse([47, 96, 77, 126], outline=(255, 255, 255), width=3)
    draw.line([52, 97, 46, 90], fill=(255, 255, 255), width=3)
    draw.line([72, 97, 78, 90], fill=(255, 255, 255), width=3)
    draw.line([62, 111, 62, 101], fill=(255, 255, 255), width=3)
    draw.line([62, 111, 70, 111], fill=(255, 255, 255), width=3)
    # Texts
    f_title = load_font(True, 25)
    draw.text((100, 74), "Alarm 06:30 berbunyi", font=f_title, fill=DARK_TEXT)
    f_sub = load_font(False, 20)
    draw.text((100, 112), "Hari ini libur nasional", font=f_sub, fill=GRAY_TEXT)
    # "Matikan" button
    rounded(draw, [436, 88, 548, 130], 21, fill=RED)
    f_btn = load_font(True, 20)
    label = "Matikan"
    tw = text_w(f_btn, label)
    draw.text((492 - tw / 2, 99), label, font=f_btn, fill=(255, 255, 255))


def draw_wa_header(draw):
    draw.rectangle([0, 182, W, 252], fill=WA_DARK)
    # Avatar circle with initials
    draw.ellipse([28, 193, 76, 241], fill=(37, 211, 102))
    f_av = load_font(True, 22)
    label = "KB"
    tw = text_w(f_av, label)
    draw.text((52 - tw / 2, 206), label, font=f_av, fill=(255, 255, 255))
    # Title + unread subtitle
    f_title = load_font(True, 26)
    draw.text((88, 190), "Keluarga Besar", font=f_title, fill=(255, 255, 255))
    f_sub = load_font(False, 18)
    draw.text((88, 222), "(47 pesan belum dibaca)", font=f_sub, fill=(191, 227, 222))
    # Video-call icon
    draw.rounded_rectangle([462, 205, 494, 229], radius=4, outline=(255, 255, 255), width=2)
    draw.polygon([(494, 210), (510, 217), (494, 224)], fill=(255, 255, 255))
    # Phone icon: curved handset (C-shape) with earpiece dots at both ends
    draw.arc([518, 202, 550, 234], start=90, end=270, fill=(255, 255, 255), width=4)
    draw.ellipse([531, 199, 539, 207], fill=(255, 255, 255))
    draw.ellipse([531, 229, 539, 237], fill=(255, 255, 255))


def draw_pill(draw, cx, y, text, font, fill, text_fill):
    tw = text_w(font, text)
    w = int(tw) + 28
    x0 = int(cx - w / 2)
    rounded(draw, [x0, y, x0 + w, y + 30], 15, fill=fill)
    draw.text((x0 + 14, y + 4), text, font=font, fill=text_fill)


def draw_bubble(draw, y, name, name_color, message, time_str, with_face=False):
    """One incoming chat bubble. Returns the y just below the bubble."""
    f_name = load_font(True, 17)
    f_msg = load_font(False, 24)
    f_time = load_font(False, 15)
    msg_w = text_w(f_msg, message)
    if with_face:
        msg_w += 40  # room for the drawn laughing face
    time_w = text_w(f_time, time_str)
    name_w = text_w(f_name, name)
    inner_w = max(name_w, msg_w + 10 + time_w)
    bw = int(inner_w) + 24
    bh = 78
    x0, y0 = 14, y
    # Tail (points left)
    draw.polygon([(x0, y0 + 12), (x0, y0 + 30), (x0 - 10, y0 + 16)], fill=BUBBLE_IN)
    rounded(draw, [x0, y0, x0 + bw, y0 + bh], 14, fill=BUBBLE_IN)
    draw.text((x0 + 12, y0 + 9), name, font=f_name, fill=name_color)
    mx = x0 + 12
    my = y0 + 36
    draw.text((mx, my), message, font=f_msg, fill=DARK_TEXT)
    tx = mx + msg_w + 10
    if with_face:
        draw_laugh_face(draw, int(mx + text_w(f_msg, message) + 22), int(my + 13))
    draw.text((tx, my + 9), time_str, font=f_time, fill=TIME_GRAY)
    return y0 + bh


def draw_bubble_out(draw, y, message, time_str):
    """One outgoing (own) chat bubble, right-aligned. Returns y below it."""
    f_msg = load_font(False, 24)
    f_time = load_font(False, 15)
    f_check = load_font(True, 16)
    msg_w = text_w(f_msg, message)
    time_w = text_w(f_time, time_str)
    checks_w = text_w(f_check, "✓✓")
    bw = int(msg_w + 10 + time_w + 6 + checks_w) + 24
    bh = 54
    x1, y0 = 562, y
    x0 = x1 - bw
    # Tail (points right)
    draw.polygon([(x1, y0 + 12), (x1, y0 + 30), (x1 + 10, y0 + 16)], fill=BUBBLE_OUT)
    rounded(draw, [x0, y0, x1, y0 + bh], 14, fill=BUBBLE_OUT)
    draw.text((x0 + 12, y0 + 12), message, font=f_msg, fill=DARK_TEXT)
    tx = x0 + 12 + msg_w + 10
    draw.text((tx, y0 + 21), time_str, font=f_time, fill=TIME_GRAY)
    draw.text((tx + time_w + 6, y0 + 20), "✓✓", font=f_check, fill=(83, 189, 235))
    return y0 + bh


def draw_chat(draw):
    draw.rectangle([0, 252, W, 884], fill=CHAT_BG)
    f_pill = load_font(True, 16)
    draw_pill(draw, W / 2, 264, "HARI INI", f_pill, (214, 234, 243), (90, 90, 90))
    f_unread = load_font(True, 18)
    draw_pill(draw, W / 2, 302, "47 pesan belum dibaca", f_unread,
              WA_GREEN, (255, 255, 255))

    y = 344
    chats = [
        ("Ayah", (30, 136, 229), "wkwk", "06:58", False),
        ("Kakak", (67, 160, 71), "wkwkwk", "06:58", False),
        ("Paman", (239, 108, 0), "WKWK", "06:59", True),
        ("Bude", (142, 36, 170), "wkwkwkwk", "06:59", False),
        ("Ibu", (216, 27, 96), "yang penting hadir, nak", "07:00", False),
    ]
    for name, color, msg, t, face in chats:
        y = draw_bubble(draw, y, name, color, msg, t, with_face=face) + 10

    # Own reply, then Ibu typing again
    y = draw_bubble_out(draw, y, "wkwk", "07:00") + 10

    # "Ibu sedang mengetik..." indicator
    f_typ = load_font(False, 18)
    draw.text((18, y + 6), "Ibu sedang mengetik", font=f_typ, fill=(110, 110, 110))
    tw = text_w(f_typ, "Ibu sedang mengetik")
    for i in range(3):
        cx = int(18 + tw + 12 + i * 12)
        draw.ellipse([cx, y + 11, cx + 7, y + 18], fill=(110, 110, 110))


def draw_input_bar(draw):
    draw.rectangle([0, 884, W, 952], fill=INPUT_BG)
    rounded(draw, [16, 898, 500, 942], 22, fill=(255, 255, 255))
    # Smiley inside the field
    draw.ellipse([28, 908, 48, 928], outline=(150, 150, 150), width=2)
    draw.ellipse([33, 914, 36, 917], fill=(150, 150, 150))
    draw.ellipse([41, 914, 44, 917], fill=(150, 150, 150))
    draw.arc([33, 913, 43, 924], start=20, end=160, fill=(150, 150, 150), width=2)
    f_hint = load_font(False, 22)
    draw.text((56, 906), "Ketik pesan...", font=f_hint, fill=(153, 153, 153))
    # Mic button
    draw.ellipse([507, 897, 549, 939], fill=WA_GREEN)
    draw.rounded_rectangle([522, 905, 534, 924], radius=6, fill=(255, 255, 255))
    draw.arc([518, 912, 538, 930], start=0, end=180, fill=(255, 255, 255), width=2)
    draw.line([528, 930, 528, 934], fill=(255, 255, 255), width=2)


def draw_nav_bar(draw):
    draw.rectangle([0, 952, W, H], fill=(0, 0, 0))
    # Back: left-pointing triangle outline
    draw.line([(120, 988), (94, 974), (94, 1002), (120, 988)],
              fill=(255, 255, 255), width=3, joint="curve")
    # Home: circle outline
    draw.ellipse([275, 975, 301, 1001], outline=(255, 255, 255), width=3)
    # Recent apps: rounded-square outline
    draw.rounded_rectangle([452, 975, 478, 1001], radius=4,
                           outline=(255, 255, 255), width=3)


def main():
    img = Image.new("RGB", (W, H), CHAT_BG)
    draw = ImageDraw.Draw(img)
    draw_status_bar(draw)
    draw_alarm_card(draw, img)
    draw_wa_header(draw)
    draw_chat(draw)
    draw_input_bar(draw)
    draw_nav_bar(draw)

    # Create /output if missing. Never inspect or change /output's own mode:
    # on the grader it is a 0777 root-owned mount; only the file mode is ours.
    os.makedirs(OUT_DIR, exist_ok=True)
    img.save(OUT_PATH, format="PNG")
    os.chmod(OUT_PATH, 0o644)


if __name__ == "__main__":
    main()
