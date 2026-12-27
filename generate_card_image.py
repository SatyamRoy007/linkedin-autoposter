"""
Generates:
1. 1080x1350 (4:5 portrait) single-image infographic card PNGs
2. 6-slide 1080x1350 swipeable LinkedIn PDF Carousels for Technical Blueprints
using Pillow + crisp TrueType fonts (Windows & Ubuntu).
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


def extract_points(post):
    points = post.get("card_points")
    if points:
        return points[:4]
    extracted = []
    for ln in (post.get("full_text") or "").splitlines():
        s = ln.strip()
        if s and ((s[0].isdigit() and ". " in s[:4]) or s.startswith("→ ") or s.startswith("• ")):
            cleaned = s.split(". ", 1)[1] if (s[0].isdigit() and ". " in s[:4]) else s[2:]
            extracted.append(cleaned)
    return extracted[:4]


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

    draw.rounded_rectangle([32, 32, width - 32, height - 32], radius=28, outline=pal["border"], width=3)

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

    title_text = post.get("base_title") or post.get("topic") or "Engineering Blueprint"
    title_lines = wrap_text(draw, title_text, f_title, width - 144)[:3]
    y = 152
    for line in title_lines:
        draw.text((72, y), line, fill=pal["text"], font=f_title)
        y += 58

    hook_lines = [ln.strip() for ln in (post.get("hook") or "").splitlines() if ln.strip()]
    subtitle = hook_lines[1] if len(hook_lines) > 1 else "Actionable checklist worth saving for your next sprint."
    sub_lines = wrap_text(draw, subtitle, f_sub, width - 144)[:2]
    y += 12
    for line in sub_lines:
        draw.text((72, y), line, fill=pal["muted"], font=f_sub)
        y += 36

    points = extract_points(post)
    y = max(y + 28, 380)
    card_bottom_limit = 1140
    available_h = card_bottom_limit - y
    num_pts = max(len(points), 1)
    gap = 20
    card_h = min(172, (available_h - gap * (num_pts - 1)) // num_pts)

    for idx, pt in enumerate(points):
        draw.rounded_rectangle([72, y, width - 72, y + card_h], radius=18, fill=pal["card"], outline=pal["border"], width=2)
        if post.get("card_style") == "editorial":
            draw.rounded_rectangle([96, y + 24, 108, y + card_h - 24], radius=6, fill=pal["accent"])
            text_x = 136
            wrap_w = width - 236
        else:
            badge_size = 52
            bx, by = 96, y + (card_h - badge_size) // 2
            draw.rounded_rectangle([bx, by, bx + badge_size, by + badge_size], radius=12, fill=pal["accent"])
            num_str = str(idx + 1)
            nb = draw.textbbox((0, 0), num_str, font=f_num)
            nw, nh = nb[2] - nb[0], nb[3] - nb[1]
            draw.text((bx + (badge_size - nw) // 2, by + (badge_size - nh) // 2 - 4), num_str, fill=pal["badge_text"], font=f_num)
            text_x = 172
            wrap_w = width - 270

        wrapped = wrap_text(draw, pt, f_point, wrap_w)[:3]
        line_h = 34
        total_txt_h = len(wrapped) * line_h
        ty = y + (card_h - total_txt_h) // 2
        for line in wrapped:
            draw.text((text_x, ty), line, fill=pal["text"], font=f_point)
            ty += line_h

        y += card_h + gap

    draw.line([72, 1188, width - 72, 1188], fill=pal["border"], width=2)
    companies = post.get("tagged_companies") or []
    if companies:
        comp_str = "Ecosystem:  " + "  •  ".join(companies)
        draw.text((72, 1212), comp_str, fill=pal["accent"], font=f_footer)
    draw.text((72, 1255), "Akhil Roy  |  Save this post & follow for daily tech blueprints", fill=pal["muted"], font=f_footer)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def generate_carousel_pdf(post, out_pdf_path):
    """Build a 6-slide 1080x1350 swipeable LinkedIn PDF carousel."""
    width, height = 1080, 1350
    pal = PALETTES[post.get("day_number", 1) % len(PALETTES)]
    points = extract_points(post)

    f_badge = load_font(FONT_CANDIDATES_BOLD, 26)
    f_cover_title = load_font(FONT_CANDIDATES_BOLD, 62)
    f_cover_sub = load_font(FONT_CANDIDATES_REG, 32)
    f_big_num = load_font(FONT_CANDIDATES_BOLD, 88)
    f_slide_body = load_font(FONT_CANDIDATES_BOLD, 42)
    f_slide_hint = load_font(FONT_CANDIDATES_REG, 28)
    f_sum_title = load_font(FONT_CANDIDATES_BOLD, 44)
    f_sum_item = load_font(FONT_CANDIDATES_REG, 26)
    f_footer = load_font(FONT_CANDIDATES_BOLD, 24)

    pillar_text = (post.get("pillar") or "ENGINEERING").upper()
    title_text = post.get("base_title") or post.get("topic") or "Engineering Blueprint"
    hook_lines = [ln.strip() for ln in (post.get("hook") or "").splitlines() if ln.strip()]
    subtitle = hook_lines[1] if len(hook_lines) > 1 else "A practical breakdown worth bookmarking."
    companies = post.get("tagged_companies") or []
    total_slides = 2 + len(points)

    slides = []

    def new_slide(slide_num):
        im = Image.new("RGB", (width, height), pal["bg"])
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([32, 32, width - 32, height - 32], radius=28, outline=pal["border"], width=3)
        # Top header bar
        p_bbox = dr.textbbox((0, 0), pillar_text, font=f_badge)
        p_w = (p_bbox[2] - p_bbox[0]) + 46
        dr.rounded_rectangle([72, 72, 72 + p_w, 122], radius=25, fill=pal["accent"])
        dr.text((95, 84), pillar_text, fill=pal["badge_text"], font=f_badge)

        pg = f"{slide_num} / {total_slides}"
        pg_b = dr.textbbox((0, 0), pg, font=f_badge)
        dr.text((width - 72 - (pg_b[2] - pg_b[0]), 84), pg, fill=pal["muted"], font=f_badge)

        # Progress dots / bar at bottom
        bar_w = width - 144
        filled_w = int(bar_w * (slide_num / total_slides))
        dr.rounded_rectangle([72, height - 92, width - 72, height - 80], radius=6, fill=pal["border"])
        dr.rounded_rectangle([72, height - 92, 72 + filled_w, height - 80], radius=6, fill=pal["accent"])
        dr.text((72, height - 138), "Akhil Roy  •  Swipe ->", fill=pal["muted"], font=f_footer)
        return im, dr

    # Slide 1: Bold Cover Hook
    s1, d1 = new_slide(1)
    y = 290
    for line in wrap_text(d1, title_text, f_cover_title, width - 144)[:5]:
        d1.text((72, y), line, fill=pal["text"], font=f_cover_title)
        y += 78
    y += 28
    for line in wrap_text(d1, subtitle, f_cover_sub, width - 144)[:3]:
        d1.text((72, y), line, fill=pal["muted"], font=f_cover_sub)
        y += 46
    if companies:
        d1.rounded_rectangle([72, 920, width - 72, 1020], radius=20, fill=pal["card"], outline=pal["border"], width=2)
        d1.text((104, 954), "Ecosystem:  " + "  •  ".join(companies), fill=pal["accent"], font=f_footer)
    d1.rounded_rectangle([72, 1056, 440, 1130], radius=37, fill=pal["accent"])
    d1.text((110, 1076), "SWIPE TO LEARN  ->", fill=pal["badge_text"], font=f_badge)
    slides.append(s1)

    # Slides 2..N-1: Individual Deep Point Slides
    for idx, pt in enumerate(points):
        im, dr = new_slide(idx + 2)
        dr.rounded_rectangle([72, 220, width - 72, 1120], radius=26, fill=pal["card"], outline=pal["border"], width=2)
        num_label = f"0{idx + 1}"
        dr.text((116, 275), num_label, fill=pal["accent"], font=f_big_num)
        dr.line([116, 400, 260, 400], fill=pal["accent"], width=6)

        py = 450
        for line in wrap_text(dr, pt, f_slide_body, width - 232)[:6]:
            dr.text((116, py), line, fill=pal["text"], font=f_slide_body)
            py += 58

        dr.text((116, 1015), f"Blueprint: {title_text[:48]}", fill=pal["muted"], font=f_slide_hint)
        slides.append(im)

    # Final Slide: Complete Recap + Follow & Repost CTA
    sf, df = new_slide(total_slides)
    df.text((72, 180), "Quick Recap & Action Steps", fill=pal["accent"], font=f_sum_title)
    sy = 265
    for idx, pt in enumerate(points):
        df.rounded_rectangle([72, sy, width - 72, sy + 145], radius=16, fill=pal["card"], outline=pal["border"], width=2)
        wrapped = wrap_text(df, f"{idx + 1}. {pt}", f_sum_item, width - 190)[:3]
        ty = sy + 24
        for ln in wrapped:
            df.text((98, ty), ln, fill=pal["text"], font=f_sum_item)
            ty += 34
        sy += 165

    df.rounded_rectangle([72, 955, width - 72, 1140], radius=22, fill=pal["accent"])
    df.text((104, 985), "Found this useful?", fill=pal["badge_text"], font=f_sum_title)
    df.text((104, 1052), "Save for later  •  Repost for your team  •  Follow Akhil Roy", fill=pal["badge_text"], font=f_footer)
    slides.append(sf)

    os.makedirs(os.path.dirname(os.path.abspath(out_pdf_path)), exist_ok=True)
    slides[0].save(
        out_pdf_path,
        format="PDF",
        resolution=150.0,
        save_all=True,
        append_images=slides[1:],
    )
    return out_pdf_path
