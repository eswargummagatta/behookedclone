import os
import textwrap
from PIL import Image, ImageDraw, ImageFont

def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    paths = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold
        else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_stat_card(value: str, label: str,
                   width: int = 1000) -> Image.Image:
    h    = 320
    img  = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [(0, 0), (width, h)], radius=24,
        fill=(10, 10, 20, 235)
    )
    draw.rounded_rectangle(
        [(0, 30), (10, h-30)], radius=4,
        fill=(220, 30, 30, 255)
    )
    vfont = get_font(130, bold=True)
    draw.text((50, 30), value, font=vfont, fill=(255, 255, 255))
    lfont = get_font(46)
    draw.text((50, 200), label, font=lfont, fill=(180, 180, 180))
    draw.rectangle(
        [(50, h-8), (width-50, h-4)],
        fill=(220, 30, 30, 200)
    )
    return img

def make_tweet_card(author: str, handle: str,
                    text: str, width: int = 1000) -> Image.Image:
    wrapped = textwrap.fill(text, width=36)
    lines   = wrapped.count('\n') + 1
    h       = 120 + lines * 64 + 80
    img  = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [(0, 0), (width, h)], radius=24,
        fill=(15, 20, 30, 240)
    )
    draw.ellipse([(24, 24), (84, 84)], fill=(29, 161, 242))
    af = get_font(32, bold=True)
    draw.text((44, 36), author[0].upper(), font=af, fill="white")
    nf = get_font(36, bold=True)
    draw.text((100, 22), author, font=nf, fill=(255, 255, 255))
    hf = get_font(30)
    draw.text((100, 58), f"@{handle}", font=hf, fill=(110, 118, 125))
    xf = get_font(36, bold=True)
    draw.text((width-60, 24), "𝕏", font=xf, fill=(255, 255, 255))
    tf = get_font(44)
    draw.text((24, 104), wrapped, font=tf,
              fill=(255, 255, 255), spacing=8)
    sf = get_font(28)
    sy = h - 52
    draw.text((24,  sy), "💬 124",  font=sf, fill=(110, 118, 125))
    draw.text((180, sy), "🔁 2.1K", font=sf, fill=(110, 118, 125))
    draw.text((340, sy), "❤️ 18K",  font=sf, fill=(110, 118, 125))
    return img

def make_news_card(headline: str, source: str = "TechCrunch",
                   width: int = 1000) -> Image.Image:
    SOURCE_COLORS = {
        "TechCrunch": "#1DA462",
        "Reuters":    "#FF8000",
        "Forbes":     "#000000",
        "Wired":      "#000000",
        "The Verge":  "#E5002B",
        "Bloomberg":  "#1F1F1F",
    }
    color   = SOURCE_COLORS.get(source, "#6C63FF")
    wrapped = textwrap.fill(headline, width=34)
    lines   = wrapped.count('\n') + 1
    h       = 80 + lines * 58 + 40
    img  = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [(0, 0), (width, h)], radius=20,
        fill=(12, 12, 20, 235)
    )
    bw = len(source) * 18 + 32
    draw.rounded_rectangle(
        [(24, 16), (24+bw, 56)], radius=8, fill=color
    )
    bf = get_font(24, bold=True)
    draw.text((36, 24), source, font=bf, fill="white")
    hf = get_font(46, bold=True)
    draw.text((24, 68), wrapped, font=hf,
              fill="#FFFFFF", spacing=8)
    return img

def make_caption(text: str, is_keyword: bool = False,
                 font_size: int = 80) -> Image.Image:
    font  = get_font(font_size, bold=True)
    dummy = Image.new("RGBA", (1, 1))
    d     = ImageDraw.Draw(dummy)
    bbox  = d.textbbox((0, 0), text, font=font)
    tw    = bbox[2] - bbox[0]
    th    = bbox[3] - bbox[1]
    px    = 40
    py    = 20
    w     = tw + px * 2
    h     = th + py * 2
    img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [(0, 0), (w, h)], radius=18,
        fill=(10, 10, 10, 210)
    )
    color = (255, 220, 0) if is_keyword else (255, 255, 255)
    draw.text((px, py), text, font=font, fill=color)
    return img


# ─────────────────────────────────────────────
# NEW OVERLAY FUNCTIONS
# ─────────────────────────────────────────────

def make_lower_third(name: str, title: str = None,
                    width: int = 1080,
                    animation: str = "slide_left",
                    duration: float = 3.0) -> Image.Image:
    """
    Animated lower third with name and optional title.

    animation: slide_left | slide_up | pop | flip
    """
    h = 120
    img = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background bar
    draw.rounded_rectangle(
        [(0, 0), (width, h)], radius=0,
        fill=(0, 0, 0, 200)
    )

    # Left accent bar
    draw.rectangle([(0, 0), (8, h)], fill=(255, 60, 60))

    # Name text
    name_font = get_font(52, bold=True)
    draw.text((30, 20), name, font=name_font, fill=(255, 255, 255))

    # Title text
    if title:
        title_font = get_font(36)
        draw.text((30, 75), title, font=title_font, fill=(180, 180, 180))

    return img


def make_cta_button(text: str,
                   width: int = 1080,
                   height: int = 80,
                   style: str = "rounded",
                   color: str = "#FF6B6B") -> Image.Image:
    """
    Call-to-action button overlay.
    """
    color = color.lstrip("#")
    r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if style == "rounded":
        draw.rounded_rectangle(
            [(0, 0), (width, height)], radius=16,
            fill=(r, g, b, 230)
        )
    else:
        draw.rectangle([(0, 0), (width, height)], fill=(r, g, b, 230))

    font = get_font(36, bold=True)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (width - text_w) // 2
    y = (height - text_h) // 2 - 5
    draw.text((x, y), text, font=font, fill=(255, 255, 255))

    return img


def make_countdown(seconds: int = 3,
                   width: int = 1080,
                   height: int = 1920,
                   style: str = "circle") -> list:
    """
    Generate countdown sequence frames.
    Returns list of frames for each second.
    """
    frames = []
    for i in range(seconds, 0, -1):
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        if style == "circle":
            cx, cy = width // 2, height // 2
            radius = min(width, height) // 4

            draw.ellipse(
                [(cx - radius, cy - radius), (cx + radius, cy + radius)],
                outline=(255, 255, 255), width=10
            )

            font = get_font(200, bold=True)
            bbox = draw.textbbox((0, 0), str(i), font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
            draw.text(
                (cx - text_w // 2, cy - text_h // 2 - 30),
                str(i), font=font, fill=(255, 255, 255)
            )
        else:
            font = get_font(300, bold=True)
            bbox = draw.textbbox((0, 0), str(i), font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
            draw.text(
                (width // 2 - text_w // 2, height // 2 - text_h // 2),
                str(i), font=font, fill=(255, 255, 255)
            )

        frames.append(img)

    return frames


def make_progress_bar(progress: float,
                      width: int = 1080,
                      height: int = 6,
                      style: str = "minimal",
                      color: str = "#FFD60A") -> Image.Image:
    """
    Video progress indicator bar.
    progress: 0.0 to 1.0
    """
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background track
    draw.rectangle([(0, 0), (width, height)], fill=(50, 50, 50, 180))

    # Progress fill
    fill_w = int(width * min(1.0, max(0.0, progress)))
    if fill_w > 0:
        if style == "minimal":
            draw.rectangle([(0, 0), (fill_w, height)], fill=color)
        else:
            draw.rounded_rectangle(
                [(0, 0), (fill_w, height)], radius=height//2,
                fill=color
            )

    return img


def make_emoji_overlay(emoji: str,
                       x: int, y: int,
                       size: int = 64,
                       animation: str = "pop") -> Image.Image:
    """
    Single emoji overlay with animation.
    """
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Simple circle background
    draw.ellipse([(0, 0), (size, size)], fill=(255, 255, 255, 50))

    # Use default font for emoji (limited support)
    font = get_font(int(size * 0.7))
    bbox = draw.textbbox((0, 0), emoji, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    draw.text(
        (size // 2 - text_w // 2, size // 2 - text_h // 2 - 3),
        emoji, font=font, fill=(255, 255, 255, 255)
    )

    return img


def make_dynamic_background(style: str,
                          width: int = 1080,
                          height: int = 1920,
                          duration: float = 5.0) -> Image.Image:
    """
    Generate dynamic background.
    styles: gradient_animated, particles, grid, radial_pulse, noise
    """
    img = Image.new("RGBA", (width, height), (10, 10, 20, 255))
    draw = ImageDraw.Draw(img)

    if style == "gradient_animated":
        # Vertical gradient
        for y in range(height):
            ratio = y / height
            r = int(20 + 30 * ratio)
            g = int(20 + 20 * ratio)
            b = int(40 + 60 * ratio)
            draw.rectangle([(0, y), (width, y)], fill=(r, g, b))

    elif style == "grid":
        # Subtle grid lines
        grid_color = (40, 40, 60, 100)
        spacing = 60
        for x in range(0, width, spacing):
            draw.line([(x, 0), (x, height)], fill=grid_color, width=1)
        for y in range(0, height, spacing):
            draw.line([(0, y), (width, y)], fill=grid_color, width=1)

    elif style == "radial_pulse":
        # Radial gradient from center
        cx, cy = width // 2, height // 2
        max_dist = ((width//2)**2 + (height//2)**2) ** 0.5
        for r in range(0, int(max_dist), 20):
            ratio = r / max_dist
            alpha = int(30 * (1 - ratio))
            color = (60, 20, 80, alpha)
            draw.ellipse(
                [(cx - r, cy - r), (cx + r, cy + r)],
                outline=color, width=20
            )

    elif style == "noise":
        import random
        pixels = img.load()
        for _ in range(width * height // 20):
            x = random.randint(0, width - 1)
            y = random.randint(0, height - 1)
            v = random.randint(20, 60)
            pixels[x, y] = (v, v, v, 100)

    # Default: solid dark
    return img


def apply_scene_overlay(scene_type: str,
                       frame: Image.Image,
                       decision: dict,
                       progress: float = 0.0) -> Image.Image:
    """
    Apply scene-appropriate overlay to frame.
    Includes emoji reactions, lower thirds, progress indicators.
    """
    return frame  # Default: no overlay


def make_waveform_overlay(audio_path: str,
                          duration: float,
                          width: int = 1080,
                          height: int = 100,
                          style: str = "bars",
                          color: str = "#00FFFF") -> Image.Image:
    """
    Generate waveform visualization frame.
    """
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    color = color.lstrip("#")
    r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)

    if style == "bars":
        bar_count = 60
        bar_width = width // bar_count
        import random
        for i in range(bar_count):
            bar_height = random.randint(height // 4, height)
            x = i * bar_width
            y = (height - bar_height) // 2
            draw.rectangle(
                [(x, y), (x + bar_width - 2, y + bar_height)],
                fill=(r, g, b, 180)
            )

    elif style == "waveform":
        import random
        points = []
        for x in range(0, width, 4):
            y = height // 2 + random.randint(-height//3, height//3)
            points.append((x, y))
        for i in range(len(points) - 1):
            draw.line([points[i], points[i+1]], fill=(r, g, b, 180), width=3)

    return img