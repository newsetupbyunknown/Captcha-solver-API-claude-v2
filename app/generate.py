from __future__ import annotations
import io
import random
import string

from PIL import Image, ImageDraw, ImageFont, ImageFilter

DEFAULT_CHARSET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I, common real-world choice

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int) -> ImageFont.FreeTypeFont:
    for p in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def generate_captcha(length: int = 5, charset: str = DEFAULT_CHARSET, difficulty: str = "medium",
                      width: int = 220, height: int = 80) -> tuple[str, bytes]:
    cfg = {
        "easy": dict(lines=2, dots=40, rot=6),
        "medium": dict(lines=4, dots=90, rot=12),
        "hard": dict(lines=8, dots=220, rot=22),
    }.get(difficulty, {})
    text = "".join(random.choice(charset) for _ in range(length))

    img = Image.new("RGB", (width, height), (242, 242, 242))
    draw = ImageDraw.Draw(img)
    cell = width / (length + 1.3)
    colors = [(26, 26, 46), (22, 33, 62), (15, 52, 96), (34, 34, 34), (43, 43, 43)]
    for i, ch in enumerate(text):
        size = int(height * random.uniform(0.52, 0.66))
        f = _font(size)
        glyph = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gd.text((size // 2, size // 4), ch, font=f, fill=random.choice(colors))
        angle = random.uniform(-cfg.get("rot", 10), cfg.get("rot", 10))
        glyph = glyph.rotate(angle, resample=Image.BICUBIC, expand=True)
        x = int(cell * (i + 0.8) - glyph.width / 2)
        y = int(height / 2 - glyph.height / 2 + random.randint(-6, 6))
        img.paste(glyph, (x, y), glyph)

    for _ in range(cfg.get("lines", 4)):
        x1, y1, x2, y2 = (random.randint(0, width), random.randint(0, height),
                          random.randint(0, width), random.randint(0, height))
        draw.line((x1, y1, x2, y2), fill=(140, 140, 140), width=random.choice([1, 1, 2]))
    for _ in range(cfg.get("dots", 80)):
        x, y = random.randint(0, width - 1), random.randint(0, height - 1)
        draw.ellipse((x, y, x + 1, y + 1), fill=(150, 150, 150))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return text, buf.getvalue()
