"""
Generates a 1080x1350 (4:5 portrait) LinkedIn infographic card PNG
for any post dict using Pillow + crisp TrueType fonts (Windows & Ubuntu).
"""

import os
from PIL import Image, ImageDraw, ImageFont

PALETTES = [
    # Deep Slate & Cyan
    {"bg": (15, 23, 42), "card": (26, 37, 56), "border": (51, 65, 85), "accent": (56, 189, 248), "text": (248, 250, 252), "muted": (148, 163, 184), "badge_text": (15, 23, 42)},
    # Deep Navy & Emerald
    {"bg": (11, 22, 34), "card": (19, 36, 54), "border": (40, 68, 92), "accent": (52, 211, 153), "text": (248, 250, 252), "muted": (148, 163, 184), "badge_text": (11, 22, 34)},
    # Charcoal & Amber
    {"bg": (20, 20, 24), "card": (33, 33, 40), "border": (60, 60, 72), "accent": (251, 191, 36), "text": (250, 250, 250), "muted": (161, 161, 170), "badge_text": (20, 20, 24)},
    # Clean Editorial Light & LinkedIn Blue
    {"bg": (245, 247, 250), "card": (255, 255, 255), "border": (203, 213, 225), "accent": (10, 102, 194), "text": (15, 23, 42), "muted": (71, 85, 105), "badge_text": (255, 255, 255)},
]

FONT_CANDIDATES_BOLD = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

FONT_CANDIDATES_REG = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]


def load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""
    for w in words:
        test = f"{current} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = test
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


def generate_card_png(post, out_path):
    width, height = 1080, 1350
    pal = PALETTES[post.get("day_number", 1) % len(PALETTES)]

    img = Image.new("RGB", (width, height), pal["bg"])
    draw = ImageDraw.Draw(img)

    f_badge = load_font(FONT_CANDIDATES_BOLD, 24)
    f_title = load_font(FONT_CANDIDATES_BOLD, 46)
    f_sub = load_font(FONT_CANDIDATES_REG, 26)
    f_num = load_font(FONT_CANDIDATES_BOLD, 28)
    f_point = load_font(FONT_CANDIDATES_REG, 27)
    f_footer = load_font(FONT_CANDIDATES_BOLD, 22)

    # Outer frame
    draw.rounded_rectangle([32, 32, width - 32, height - 32], radius=28, outline=pal["border"], width=3)

    # Top bar: Pillar pill + Day tag
    pillar_text = (post.get("pillar") or "ENGINEERING").upper()
    day_text = f"DAY {post.get('day_number', 1)}"

    p_bbox = draw.textbbox((0, 0), pillar_text, font=f_badge)
    p_w = (p_bbox[2] - p_bbox[0]) + 44
    draw.rounded_rectangle([72, 72, 72 + p_w, 120], radius=24, fill=pal["accent"])
    draw.text((94, 83), pillar_text, fill=pal["badge_text"], font=f_badge)

    d_bbox = draw.textbbox((0, 0), day_text, font=f_badge)
    d_w = (d_bbox[2] - d_bbox[0]) + 36
    draw.rounded_rectangle([width - 72 - d_w, 72, width - 72, 120], radius=24, outline=pal["accent"], width=2)
    draw.text((width - 72 - d_w + 18, 83), day_text, fill=pal["accent"], font=f_badge)

    # Title
    title_text = post.get("base_title") or post.get("topic") or "Engineering Blueprint"
    title_lines = wrap_text(draw, title_text, f_title, width - 144)[:3]
    y = 152
    for line in title_lines:
        draw.text((72, y), line, fill=pal["text"], font=f_title)
        y += 58

    # Subtitle from hook second line
    hook_lines = [ln.strip() for ln in (post.get("hook") or "").splitlines() if ln.strip()]
    subtitle = hook_lines[1] if len(hook_lines) > 1 else "Actionable checklist worth saving for your next sprint."
    sub_lines = wrap_text(draw, subtitle, f_sub, width - 144)[:2]
    y += 12
    for line in sub_lines:
        draw.text((72, y), line, fill=pal["muted"], font=f_sub)
        y += 36

    # Extract 4 points
    points = post.get("card_points")
    if not points:
        points = []
        for ln in (post.get("full_text") or "").splitlines():
            s = ln.strip()
            if s and (s[0].isdigit() and ". " in s[:4] or s.startswith("→ ") or s.startswith("• ")):
                cleaned = s.split(". ", 1)[1] if (s[0].isdigit() and ". " in s[:4]) else s[2:]
                points.append(cleaned)
        points = points[:4]

    # Render points as clean elevated cards
    y = max(y + 28, 380)
    card_bottom_limit = 1140
    available_h = card_bottom_limit - y
    num_pts = max(len(points), 1)
    gap = 20
    card_h = min(172, (available_h - gap * (num_pts - 1)) // num_pts)

    for idx, pt in enumerate(points[:4]):
        draw.rounded_rectangle([72, y, width - 72, y + card_h], radius=18, fill=pal["card"], outline=pal["border"], width=2)
        if post.get("card_style") == "editorial":
            # Sleek vertical accent bar for editorial / career playbooks
            draw.rounded_rectangle([96, y + 24, 108, y + card_h - 24], radius=6, fill=pal["accent"])
            text_x = 136
            wrap_w = width - 236
        else:
            # Number badge for technical blueprints
            badge_size = 52
            bx, by = 96, y + (card_h - badge_size) // 2
            draw.rounded_rectangle([bx, by, bx + badge_size, by + badge_size], radius=12, fill=pal["accent"])
            num_str = str(idx + 1)
            nb = draw.textbbox((0, 0), num_str, font=f_num)
            nw, nh = nb[2] - nb[0], nb[3] - nb[1]
            draw.text((bx + (badge_size - nw) // 2, by + (badge_size - nh) // 2 - 4), num_str, fill=pal["badge_text"], font=f_num)
            text_x = 172
            wrap_w = width - 270

        # Point text
        wrapped = wrap_text(draw, pt, f_point, wrap_w)[:3]
        line_h = 34
        total_txt_h = len(wrapped) * line_h
        ty = y + (card_h - total_txt_h) // 2
        for line in wrapped:
            draw.text((text_x, ty), line, fill=pal["text"], font=f_point)
            ty += line_h

        y += card_h + gap

    # Company spotlight + Footer
    draw.line([72, 1188, width - 72, 1188], fill=pal["border"], width=2)
    companies = post.get("tagged_companies") or []
    if companies:
        comp_str = "Ecosystem:  " + "  •  ".join(companies)
        draw.text((72, 1212), comp_str, fill=pal["accent"], font=f_footer)
    draw.text((72, 1255), "Akhil Roy  |  Save for later & follow for daily tech notes", fill=pal["muted"], font=f_footer)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path
