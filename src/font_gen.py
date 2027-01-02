#!/usr/bin/env python3
"""
Japanese Glyph Costume Generator & Raster Image Asset Generator for ScratchChrome.

Generates:
  - `g_<char>` costumes: 24x24 RGBA PNG (#FF0000 with antialiased alpha, bitmapResolution=2 -> 12x12 Scratch units).
    Scratch 3.0 costume names are case-sensitive (`g_A` != `g_a`), and #FF0000 can be tinted to any hue/gray/black/white
    with `looks_seteffectto` (`color`, `brightness`, `ghost`).
  - `g_unknown`: fallback box glyph `□`.
  - `px`: 1x1 transparent pixel costume for pen drawing.
  - `img_logo`, `img_fuji`, `img_space`, `img_cat`, `img_city`, `img_chart`: crisp raster PNGs for `<img>`.
"""
from __future__ import annotations

import io
import math
import pathlib
from typing import Iterable

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\BIZ-UDGothicB.ttc",
    r"C:\Windows\Fonts\meiryob.ttc",
    r"C:\Windows\Fonts\YuGothB.ttc",
    r"C:\Windows\Fonts\BIZ-UDGothicR.ttc",
    r"C:\Windows\Fonts\YuGothM.ttc",
    r"C:\Windows\Fonts\meiryo.ttc",
    r"C:\Windows\Fonts\msgothic.ttc",
    str(pathlib.Path(__file__).resolve().parent.parent / "fonts" / "NotoSansJP-Regular.otf"),
]


# Nyquist-safe 24x24 HD bold glyphs at bitmapResolution=2 -> 12x12 Scratch units (50%-75% downscale at DT_SZ=6..9, zero dropped strokes)
GLYPH_PX = 24
GLYPH_RES = 2


def load_japanese_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in FONT_CANDIDATES:
        path = pathlib.Path(p)
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render_glyph_png(ch: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, size: int = 36) -> bytes:
    # Draw onto grayscale alpha mask first for crisp HD antialiasing
    if ch == " " or ch == "\u3000":
        return _png_bytes(Image.new("RGBA", (size, size), (0, 0, 0, 0)))

    # Crisp vector-drawn monochrome icons (authored in 24x24 space, upscaled cleanly to `size`x`size`)
    icon_mask = Image.new("L", (24, 24), 0)
    d = ImageDraw.Draw(icon_mask)
    icon_drawn = True
    if ch == "↻":
        d.arc((4, 4, 20, 20), 40, 320, fill=255, width=3)
        d.polygon([(19, 3), (22, 10), (14, 9)], fill=255)
    elif ch == "🔄":
        d.arc((4, 4, 20, 20), 25, 165, fill=255, width=3)
        d.arc((4, 4, 20, 20), 205, 345, fill=255, width=3)
        d.polygon([(19, 4), (22, 11), (15, 10)], fill=255)
        d.polygon([(5, 20), (2, 13), (9, 14)], fill=255)
    elif ch == "◐":
        d.ellipse((4, 4, 20, 20), outline=255, width=2)
        d.pieslice((4, 4, 20, 20), 90, 270, fill=255)
    elif ch == "◓":
        d.ellipse((4, 4, 20, 20), outline=255, width=2)
        d.pieslice((4, 4, 20, 20), 180, 360, fill=255)
    elif ch == "◑":
        d.ellipse((4, 4, 20, 20), outline=255, width=2)
        d.pieslice((4, 4, 20, 20), 270, 90, fill=255)
    elif ch == "◒":
        d.ellipse((4, 4, 20, 20), outline=255, width=2)
        d.pieslice((4, 4, 20, 20), 0, 180, fill=255)
    elif ch == "📑":
        d.rectangle((5, 3, 19, 21), outline=255, width=2)
        d.polygon([(9, 3), (15, 3), (15, 13), (12, 10), (9, 13)], fill=255)
    elif ch == "🗑":
        d.line((5, 6, 19, 6), fill=255, width=2)
        d.rectangle((9, 3, 15, 6), outline=255, width=2)
        d.rectangle((6, 6, 18, 21), outline=255, width=2)
        d.line((10, 9, 10, 18), fill=255, width=2)
        d.line((14, 9, 14, 18), fill=255, width=2)
    elif ch == "🔍":
        d.ellipse((4, 4, 15, 15), outline=255, width=3)
        d.line((14, 14, 20, 20), fill=255, width=3)
    elif ch == "🖼":
        d.rectangle((3, 5, 21, 19), outline=255, width=2)
        d.polygon([(5, 17), (10, 11), (14, 15), (17, 12), (20, 17)], fill=255)
    elif ch == "⚡":
        d.polygon([(14, 2), (5, 13), (11, 13), (9, 22), (19, 10), (13, 10)], fill=255)
    elif ch == "🎨":
        d.ellipse((3, 4, 21, 20), outline=255, width=2)
        for px, py in [(9, 9), (14, 8), (16, 13), (10, 15)]:
            d.ellipse((px - 1, py - 1, px + 1, py + 1), fill=255)
    elif ch == "📰":
        d.rectangle((4, 4, 20, 20), outline=255, width=2)
        d.line((7, 9, 17, 9), fill=255, width=2)
        d.line((7, 13, 17, 13), fill=255, width=2)
        d.line((7, 17, 13, 17), fill=255, width=2)
    elif ch == "💻":
        d.rectangle((4, 5, 20, 15), outline=255, width=2)
        d.polygon([(2, 19), (22, 19), (20, 16), (4, 16)], fill=255)
    elif ch == "✏":
        d.polygon([(5, 19), (6, 14), (16, 4), (20, 8), (10, 18)], fill=255)
    elif ch == "⚙":
        d.ellipse((6, 6, 18, 18), outline=255, width=3)
        for px, py in [(12, 3), (12, 21), (3, 12), (21, 12)]:
            d.ellipse((px - 2, py - 2, px + 2, py + 2), fill=255)
    elif ch == "✓":
        d.line([(4, 13), (10, 19), (20, 6)], fill=255, width=3)
    elif ch == "•":
        d.ellipse((8, 8, 16, 16), fill=255)
    elif ch == "●":
        d.ellipse((5, 5, 19, 19), fill=255)
    elif ch == "○":
        d.ellipse((5, 5, 19, 19), outline=255, width=2)
    elif ch == "▼":
        d.polygon([(5, 8), (19, 8), (12, 18)], fill=255)
    elif ch == "▶":
        d.polygon([(7, 5), (19, 12), (7, 19)], fill=255)
    elif ch == "▾":
        d.polygon([(6, 9), (18, 9), (12, 16)], fill=255)
    elif ch == "▸":
        d.polygon([(8, 6), (17, 12), (8, 18)], fill=255)
    elif ch == "📅":
        d.rounded_rectangle((3, 5, 21, 21), radius=2, outline=255, width=2)
        d.rectangle((3, 5, 21, 10), fill=255)
        d.line((8, 3, 8, 7), fill=255, width=2)
        d.line((16, 3, 16, 7), fill=255, width=2)
        for rx in (7, 12, 17):
            for ry in (14, 18):
                d.ellipse((rx - 1, ry - 1, rx + 1, ry + 1), fill=255)
    elif ch == "🕒":
        d.ellipse((3, 3, 21, 21), outline=255, width=2)
        d.line((12, 12, 12, 7), fill=255, width=2)
        d.line((12, 12, 17, 12), fill=255, width=2)
    elif ch == "📝":
        d.rectangle((4, 3, 18, 21), outline=255, width=2)
        d.line((7, 8, 15, 8), fill=255, width=2)
        d.line((7, 12, 15, 12), fill=255, width=2)
        d.line((7, 16, 12, 16), fill=255, width=2)
        d.line((14, 18, 21, 11), fill=255, width=3)
    elif ch == "👁":
        d.arc((2, 6, 22, 18), 0, 360, fill=255, width=2)
        d.ellipse((9, 9, 15, 15), fill=255)
    elif ch == "📋":
        d.rounded_rectangle((5, 5, 19, 21), radius=2, outline=255, width=2)
        d.rounded_rectangle((8, 2, 16, 7), radius=1, fill=255)
        d.line((8, 11, 16, 11), fill=255, width=2)
        d.line((8, 15, 16, 15), fill=255, width=2)
    elif ch == "🌐":
        d.ellipse((3, 3, 21, 21), outline=255, width=2)
        d.ellipse((8, 3, 16, 21), outline=255, width=2)
        d.line((3, 12, 21, 12), fill=255, width=2)
    elif ch == "±":
        d.line((12, 5, 12, 15), fill=255, width=2)
        d.line((7, 10, 17, 10), fill=255, width=2)
        d.line((7, 19, 17, 19), fill=255, width=2)
    else:
        icon_drawn = False

    if icon_drawn:
        mask = icon_mask.resize((size, size), Image.Resampling.LANCZOS) if size != 24 else icon_mask
    else:
        mask = Image.new("L", (size, size), 0)
        try:
            # Render onto a 36x36 pad so tall/wide glyphs never clip, then center inside 24x24
            pad_n = 36
            pad = Image.new("L", (pad_n, pad_n), 0)
            pdraw = ImageDraw.Draw(pad)
            pdraw.text((pad_n // 2, pad_n // 2), ch, fill=255, font=font, anchor="mm")
            bb = pad.getbbox()
            if bb:
                crop = pad.crop(bb)
                cw, chh = crop.size
                max_dim = 22
                if cw > max_dim or chh > max_dim:
                    sc = min(max_dim / cw, max_dim / chh)
                    crop = crop.resize((max(1, int(round(cw * sc))), max(1, int(round(chh * sc)))), Image.Resampling.LANCZOS)
                    cw, chh = crop.size
                ox = (size - cw) // 2
                oy = (size - chh) // 2
                mask.paste(crop, (ox, oy))
        except Exception:
            dm = ImageDraw.Draw(mask)
            dm.rectangle((5, 5, size - 6, size - 6), outline=255, width=2)

    # Light 3x3 dilation blend preserves sub-pixel sharpness while ensuring thin strokes stay crisp under WebGL downscaling
    dilated = mask.filter(ImageFilter.MaxFilter(3))
    mask = Image.blend(mask, dilated, 0.28)
    sharp_mask = mask.point(lambda a: 0 if a < 14 else min(255, int(round(((a - 14) / 241.0) ** 0.48 * 255))))

    # Pure red RGB with alpha mask so Scratch color/brightness/ghost effects tint cleanly
    rgba = Image.new("RGBA", (size, size), (255, 0, 0, 0))
    rgba.putalpha(sharp_mask)
    return _png_bytes(rgba)


def make_pixel_png() -> bytes:
    return _png_bytes(Image.new("RGBA", (2, 2), (0, 0, 0, 0)))


def make_img_logo() -> bytes:
    w, h = 96, 96
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, r = w // 2, h // 2, 42
    # Chrome-like tri-color ring
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 210, 330, fill=(234, 67, 53, 255))
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 330, 90, fill=(251, 188, 4, 255))
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 90, 210, fill=(52, 168, 83, 255))
    r2 = 20
    d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=(255, 255, 255, 255))
    r3 = 16
    d.ellipse((cx - r3, cy - r3, cx + r3, cy + r3), fill=(26, 115, 232, 255))
    return _png_bytes(img)


def make_img_fuji() -> bytes:
    w, h = 240, 144
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    # Sky gradient
    for y in range(h):
        t = y / h
        r = int(95 + 145 * t)
        g = int(155 + 75 * t)
        b = int(235 - 15 * t)
        d.line([(0, y), (w, y)], fill=(r, g, b, 255))
    # Sun
    d.ellipse((172, 18, 214, 60), fill=(255, 110, 95, 255))
    # Mt. Fuji
    d.polygon([(20, 128), (120, 34), (220, 128)], fill=(58, 86, 148, 255))
    # Snow cap
    d.polygon([(92, 60), (120, 34), (148, 60), (134, 68), (120, 58), (106, 68)], fill=(250, 252, 255, 255))
    # Lake
    d.rectangle((0, 120, w, h), fill=(48, 102, 172, 255))
    # Sakura petals foreground
    for px, py, pr in [(18, 24, 14), (36, 18, 12), (24, 42, 10), (222, 100, 10), (206, 112, 9)]:
        d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(255, 192, 210, 235))
    return _png_bytes(img)


def make_img_space() -> bytes:
    w, h = 240, 144
    img = Image.new("RGBA", (w, h), (10, 14, 34, 255))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(10 + 25 * t), int(14 + 20 * t), int(38 + 45 * t), 255))
    # Deterministic stars
    for i in range(60):
        sx = (i * 73 + 17) % w
        sy = (i * 41 + 11) % h
        sr = 1 if i % 5 else 2
        d.ellipse((sx, sy, sx + sr, sy + sr), fill=(255, 250, 220, 255))
    # Ringed planet
    d.ellipse((74, 34, 166, 122), fill=(72, 138, 238, 255))
    d.arc((36, 62, 204, 98), 0, 360, fill=(240, 215, 160, 230), width=5)
    # Moon
    d.ellipse((182, 20, 212, 50), fill=(225, 228, 235, 255))
    return _png_bytes(img)


def make_img_cat() -> bytes:
    w, h = 240, 144
    img = Image.new("RGBA", (w, h), (255, 244, 224, 255))
    d = ImageDraw.Draw(img)
    # Ears
    d.polygon([(78, 52), (90, 18), (114, 42)], fill=(245, 166, 65, 255))
    d.polygon([(162, 52), (150, 18), (126, 42)], fill=(245, 166, 65, 255))
    # Head
    d.ellipse((72, 34, 168, 124), fill=(248, 178, 78, 255))
    # Eyes
    d.ellipse((95, 68, 108, 84), fill=(35, 35, 40, 255))
    d.ellipse((132, 68, 145, 84), fill=(35, 35, 40, 255))
    d.ellipse((98, 71, 102, 75), fill=(255, 255, 255, 255))
    d.ellipse((135, 71, 139, 75), fill=(255, 255, 255, 255))
    # Nose & whiskers
    d.polygon([(115, 88), (125, 88), (120, 95)], fill=(235, 110, 120, 255))
    d.line([(62, 86), (92, 92)], fill=(90, 70, 50, 255), width=2)
    d.line([(60, 96), (92, 98)], fill=(90, 70, 50, 255), width=2)
    d.line([(148, 92), (178, 86)], fill=(90, 70, 50, 255), width=2)
    d.line([(148, 98), (180, 96)], fill=(90, 70, 50, 255), width=2)
    return _png_bytes(img)


def make_img_city() -> bytes:
    w, h = 240, 144
    img = Image.new("RGBA", (w, h), (18, 26, 56, 255))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(18 + 38 * t), int(26 + 30 * t), int(58 + 52 * t), 255))
    buildings = [
        (8, 72, 42, 144, (30, 38, 66)),
        (38, 44, 78, 144, (24, 32, 58)),
        (74, 62, 112, 144, (34, 44, 76)),
        (108, 26, 148, 144, (22, 30, 56)),
        (144, 54, 184, 144, (32, 42, 74)),
        (180, 68, 232, 144, (26, 34, 62)),
    ]
    for x0, y0, x1, y1, col in buildings:
        d.rectangle((x0, y0, x1, y1), fill=col + (255,))
        for wy in range(y0 + 8, y1 - 8, 12):
            for wx in range(x0 + 6, x1 - 6, 10):
                if (wx + wy) % 3 != 0:
                    d.rectangle((wx, wy, wx + 4, wy + 6), fill=(255, 224, 130, 255))
    return _png_bytes(img)


def make_img_chart() -> bytes:
    w, h = 240, 72
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w - 1, h - 1), outline=(218, 220, 224, 255))
    bars = [28, 46, 38, 56, 50, 62, 44]
    colors = [(26, 115, 232), (52, 168, 83), (251, 188, 4), (234, 67, 53), (103, 58, 183), (0, 172, 193), (255, 112, 67)]
    for i, bh in enumerate(bars):
        x0 = 14 + i * 31
        d.rectangle((x0, h - 6 - bh, x0 + 20, h - 6), fill=colors[i] + (255,))
    return _png_bytes(img)


def _load_first_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont | None:
    for p in candidates:
        path = pathlib.Path(p)
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except Exception:
                continue
    return None


def load_multilang_fonts(size: int) -> dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont]:
    jp = load_japanese_font(size)
    kr = _load_first_font([
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\malgun.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ], size) or jp
    zh = _load_first_font([
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ], size) or jp
    intl = _load_first_font([
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ], size) or jp
    thai = _load_first_font([
        r"C:\Windows\Fonts\leelawdb.ttf",
        r"C:\Windows\Fonts\LeelawUI.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/tlwg/Garuda-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",
    ], size) or intl
    return {"jp": jp, "kr": kr, "zh": zh, "intl": intl, "thai": thai}


def _pick_font_for_char(ch: str, fonts: dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont], default_font: ImageFont.FreeTypeFont | ImageFont.ImageFont):
    cp = ord(ch)
    if 0xAC00 <= cp <= 0xD7AF:
        return fonts.get("kr", default_font)
    if 0x0E00 <= cp <= 0x0E7F:
        return fonts.get("thai", default_font)
    if (0x00A1 <= cp <= 0x024F) or (0x0370 <= cp <= 0x052F) or (0x0600 <= cp <= 0x06FF) or (0x1EA0 <= cp <= 0x1EF9):
        return fonts.get("intl", default_font)
    if 0x4E00 <= cp <= 0x9FFF:
        # Prefer JP font for JIS chars, fallback to ZH for Simplified Chinese-only chars
        try:
            ch.encode("cp932")
            return default_font
        except UnicodeEncodeError:
            return fonts.get("zh", default_font)
    return default_font


def generate_all_assets(chars: Iterable[str]) -> tuple[list[tuple[str, bytes, int, int, int]], list[tuple[str, bytes, int, int, int]]]:
    """
    Returns (glyph_costumes, image_costumes) where each item is
    (costume_name, png_bytes, cx, cy, bitmap_res).
    Glyphs are rendered at 36x36 Retina (bitmapResolution=2 -> 18x18 Scratch units)
    using crisp Regular/Medium fonts for razor-sharp 1-char-at-a-time readability.
    """
    fonts = load_multilang_fonts(21)
    font = fonts["jp"]
    glyphs: list[tuple[str, bytes, int, int, int]] = []
    seen: set[str] = set()
    for ch in sorted(set(chars)):
        if ch in seen:
            continue
        seen.add(ch)
        chosen_font = _pick_font_for_char(ch, fonts, font)
        data = render_glyph_png(ch, chosen_font, size=GLYPH_PX)
        glyphs.append((f"g_{ch}", data, GLYPH_PX // 2, GLYPH_PX // 2, GLYPH_RES))
    glyphs.append(("g_unknown", render_glyph_png("□", font, size=GLYPH_PX), GLYPH_PX // 2, GLYPH_PX // 2, GLYPH_RES))

    images: list[tuple[str, bytes, int, int, int]] = [
        ("px", make_pixel_png(), 1, 1, 1),
        ("img_logo", make_img_logo(), 48, 48, 2),
        ("img_fuji", make_img_fuji(), 120, 72, 2),
        ("img_space", make_img_space(), 120, 72, 2),
        ("img_cat", make_img_cat(), 120, 72, 2),
        ("img_city", make_img_city(), 120, 72, 2),
        ("img_chart", make_img_chart(), 120, 36, 2),
    ]
    return glyphs, images
