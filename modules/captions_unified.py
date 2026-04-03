"""
captions_unified.py — Unified caption rendering system for reels_editor.
Replaces: captions_pil.py (buggy), captions_animated.py (inefficient)

Features:
- Multiple themes: bold, neon, retro, minimal, gradient
- Multiple animations: pop, bounce, karaoke, typewriter, slide_fade, ripple
- Auto-sizing based on text length
- Smart multi-line word wrapping
- Smart positioning based on content type
- Single-pass rendering via FFmpeg (efficient)
"""

import os
import subprocess
import textwrap
import re
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from config import WIDTH, HEIGHT, KEYWORDS

_HAS_DRAWTEXT = None

def has_drawtext() -> bool:
    global _HAS_DRAWTEXT
    if _HAS_DRAWTEXT is not None:
        return _HAS_DRAWTEXT
    try:
        r = subprocess.run(["ffmpeg", "-filters"], capture_output=True, text=True)
        _HAS_DRAWTEXT = "drawtext" in r.stdout
    except:
        _HAS_DRAWTEXT = False
    return _HAS_DRAWTEXT

def has_audio_stream(video_path: str) -> bool:
    """Check if a video file has an audio stream."""
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_streams",
            "-select_streams", "a", "-of", "csv=p=0", video_path
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return len(r.stdout.strip()) > 0
    except:
        return False

# ─────────────────────────────────────────────
# FONT LOADING
# ─────────────────────────────────────────────

FONT_PATHS = {
    "helvetica":         "/System/Library/Fonts/Helvetica.ttc",
    "helvetica_neue":    "/System/Library/Fonts/HelveticaNeue.ttc",
    "sf_compact":        "/System/Library/Fonts/SFCompact.ttf",
    "sf_compact_rounded": "/System/Library/Fonts/SFCompactRounded.ttf",
    "sf_ns":            "/System/Library/Fonts/SFNS.ttf",
    "sf_ns_rounded":    "/System/Library/Fonts/SFNSRounded.ttf",
    "arial":            "/System/Library/Fonts/Supplemental/Arial.ttf",
    "arial_bold":       "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
}

def load_font(name: str = "sf_compact_rounded", size: int = 64):
    path = FONT_PATHS.get(name)
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()

# ─────────────────────────────────────────────
# COLOR HELPERS
# ─────────────────────────────────────────────

def hex_to_rgb(hex_color: str):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hex(r, g, b):
    return f"#{r:02x}{g:02x}{b:02x}"

def brighten_color(color, factor=1.2):
    if isinstance(color, str):
        r, g, b = hex_to_rgb(color)
    else:
        r, g, b = color
    return (
        min(255, int(r * factor)),
        min(255, int(g * factor)),
        min(255, int(b * factor))
    )

# ─────────────────────────────────────────────
# THEME DEFINITIONS
# ─────────────────────────────────────────────

THEMES = {
    "bold": {
        "font_name":     "sf_compact_rounded",
        "base_size":     76,
        "min_size":      46,
        "max_size":      96,
        "color":         "#FFFFFF",
        "highlight":    "#FFD60A",
        "shadow":        True,
        "shadow_alpha":  0.5,
        "shadow_blur":   4,
        "pill_bg":       (10, 10, 10, 220),
        "pill_radius":   14,
        "pill_border":   0,
        "animation":     "pop",
        "y_position":    0.75,
        "auto_size":     True,
        "split_words":   True,       # caption.io style - words pop individually
        "word_gap":      8,          # gap between words
        "pop_duration":  0.15,       # each word pops for this long
        "pop_scale":     1.12,       # scale factor when word pops
    },
    "neon": {
        "font_name":     "sf_compact_rounded",
        "base_size":     80,
        "min_size":      50,
        "max_size":      100,
        "color":         "#E0E0E0",
        "highlight":     "#00FFFF",
        "glow":          True,
        "glow_color":    "#00FFFF",
        "glow_intensity": 0.8,
        "shadow":        True,
        "shadow_alpha":  0.3,
        "pill_bg":       (5, 5, 15, 200),
        "pill_radius":   12,
        "animation":     "bounce",
        "y_position":    0.75,
        "auto_size":     True,
        "split_words":   True,
        "word_gap":      8,
        "pop_duration":  0.18,
        "pop_scale":     1.15,
    },
    "retro": {
        "font_name":     "helvetica_neue",
        "base_size":     70,
        "min_size":      42,
        "max_size":      88,
        "color":         "#FFE4B5",
        "highlight":     "#FF6B35",
        "shadow":        False,
        "vignette":      True,
        "vignette_strength": 0.3,
        "pill_bg":       (60, 40, 15, 210),
        "pill_radius":   8,
        "animation":     "typewriter",
        "y_position":    0.78,
        "auto_size":     True,
        "split_words":   False,
        "word_gap":      6,
        "pop_duration":  0.12,
        "pop_scale":     1.08,
    },
    "minimal": {
        "font_name":     "helvetica",
        "base_size":     62,
        "min_size":      38,
        "max_size":      82,
        "color":         "#FFFFFF",
        "highlight":     "#FFFFFF",
        "shadow":        False,
        "pill_bg":       (0, 0, 0, 0),  # transparent bg
        "pill_radius":   0,
        "underline":     True,
        "underline_color": "#FF6B35",
        "underline_height": 3,
        "animation":     "slide_fade",
        "y_position":    0.80,
        "auto_size":     True,
        "split_words":   True,
        "word_gap":      10,
        "pop_duration":  0.14,
        "pop_scale":     1.05,
    },
    "gradient": {
        "font_name":     "sf_compact_rounded",
        "base_size":     78,
        "min_size":      48,
        "max_size":      98,
        "color":         "#FFFFFF",
        "highlight":     "#FFD60A",
        "gradient_start": "#FF6B6B",
        "gradient_end":  "#4ECDC4",
        "gradient_angle": 15,        # degrees
        "shadow":        True,
        "shadow_alpha":  0.35,
        "shadow_blur":   6,
        "pill_bg":       (0, 0, 0, 170),
        "pill_radius":   16,
        "animation":     "pop",
        "y_position":    0.75,
        "auto_size":     True,
        "split_words":   True,
        "word_gap":      8,
        "pop_duration":  0.16,
        "pop_scale":     1.12,
    },
    "behooked": {
        "font_name":     "sf_compact_rounded",
        "base_size":     82,
        "min_size":      52,
        "max_size":      110,
        "color":         "#FFFFFF",
        "highlight":     "#00FFFF",  # BeHooked Cyan
        "secondary":     "#FFD60A",  # Yellow for major keywords
        "shadow":        True,
        "shadow_alpha":  0.6,
        "shadow_blur":   6,
        "pill_bg":       (0, 0, 0, 180),
        "pill_radius":   20,
        "animation":     "grouped_pop",
        "y_position":    0.72,
        "auto_size":     True,
        "split_words":   True,
        "words_per_line": 3,         # Crucial for BeHooked style
        "pop_scale":      1.25,
        "dim_opacity":    140,
    },
}

DEFAULT_THEME = "bold"

# ─────────────────────────────────────────────
# TEXT MEASUREMENT & WRAPPING
# ─────────────────────────────────────────────

def measure_text(text: str, font) -> tuple:
    dummy = Image.new("RGBA", (1, 1))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]

def auto_size_text(text: str, theme: dict, max_width: int) -> int:
    """Binary search for optimal font size that fits text within max_width."""
    base_size = theme.get("base_size", 80)
    min_size  = theme.get("min_size", 48)
    max_size  = theme.get("max_size", 100)

    # Quick check if base size already fits
    font = load_font(theme["font_name"], base_size)
    w, _ = measure_text(text, font)
    if w <= max_width:
        return base_size

    # Binary search
    low, high = min_size, base_size
    while low < high - 2:
        mid = (low + high) // 2
        font = load_font(theme["font_name"], mid)
        w, _ = measure_text(text, font)
        if w < max_width:
            low = mid
        else:
            high = mid - 1
    return low

def wrap_text(text: str, theme: dict, max_width: int) -> list:
    """Wrap text into lines that fit within max_width using word-aware wrapping."""
    base_size = theme.get("base_size", 80)
    font_name = theme.get("font_name", "sf_compact_rounded")

    # Start with base size and work down if needed
    font_size = auto_size_text(text, theme, max_width)
    font = load_font(font_name, font_size)

    # Split into words
    words = text.split()
    lines = []
    current_line = []

    for word in words:
        test_line = " ".join(current_line + [word])
        w, _ = measure_text(test_line, font)
        if w <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
            # If single word is too wide, force it (break character)
            if not current_line:
                # Break the long word
                while word:
                    test = ""
                    for i, ch in enumerate(word):
                        test_with_ch = test + ch
                        tw, _ = measure_text(test_with_ch, font)
                        if tw > max_width:
                            if test:
                                lines.append(test)
                                word = word[len(test):]
                                test = ""
                            else:
                                lines.append(word[:1])
                                word = word[1:]
                            break
                        test = test_with_ch
                    else:
                        lines.append(test)
                        word = ""
            current_line = []

    if current_line:
        lines.append(" ".join(current_line))

    return lines if lines else [text]

# ─────────────────────────────────────────────
# SMART POSITIONING
# ─────────────────────────────────────────────

def get_caption_position(text: str, theme: dict, canvas_width: int, canvas_height: int) -> int:
    """Decide Y position based on content type. Returns y pixel value."""
    # Numbers/stats → bottom (leave top clear for visuals)
    if re.search(r'\d+%|\d+M|\d+B|\$\d+|\d+K|\d{3,}', text):
        return int(canvas_height * 0.82)
    # Questions/hooks → center or top
    if '?' in text or any(w in text.lower() for w in ['wait', 'imagine', 'what if', 'stop']):
        return int(canvas_height * 0.5)
    # CTA/prompts → center
    if any(w in text.lower() for w in ['click', 'subscribe', 'follow', 'check out', 'link', 'tap']):
        return int(canvas_height * 0.6)
    # Default: use theme position
    return int(canvas_height * theme.get("y_position", 0.78))

# ─────────────────────────────────────────────
# CAPTION PILL CREATION (PIL-based)
# ─────────────────────────────────────────────

def make_rounded_rect(img: Image.Image, w: int, h: int, radius: int, fill: tuple) -> Image.Image:
    """Draw a rounded rectangle on the image."""
    if radius <= 0:
        return
    mask = Image.new("L", (w, h), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle([(0, 0), (w-1, h-1)], radius=radius, fill=255)
    img.paste(fill, (0, 0), mask)

def create_caption_pill(
    text: str,
    theme: dict,
    is_keyword: bool = False,
    is_active: bool = False,
    font_size: int = None,
    glow_color: str = None,
    is_past: bool = False,
) -> Image.Image:
    """Create a styled caption pill image from a theme."""
    font_name = theme.get("font_name", "sf_compact_rounded")
    if font_size is None:
        font_size = theme.get("base_size", 76)

    font = load_font(font_name, font_size)

    # Color: highlight if keyword/active, else base color
    if is_keyword or is_active:
        color_hex = theme.get("highlight", "#FFD60A")
    else:
        color_hex = theme.get("color", "#FFFFFF")

    color = hex_to_rgb(color_hex)

    # Brighten/dim based on state
    if is_active:
        color = brighten_color(color, 1.2)
    elif is_past:
        # Dim past words slightly
        color = tuple(max(150, c) for c in color)

    # Measure text
    tw, th = measure_text(text, font)
    px = theme.get("padding_x", 30)
    py = theme.get("padding_y", 14)
    word_gap = theme.get("word_gap", 8)

    # For single word, add padding
    w = tw + px * 2
    h = th + py * 2

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Glow effect (neon style)
    if theme.get("glow") and glow_color:
        glow_col = hex_to_rgb(glow_color)
        intensity = theme.get("glow_intensity", 0.8)
        for blur in range(12, 0, -2):
            alpha = int((40 * intensity) / blur)
            glow_img = Image.new("RGBA", (w + blur*2, h + blur*2), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow_img)
            bg = (*glow_col, alpha)
            glow_rounded = make_rounded_rect(Image.new("L", (w, h), 255), w, h, theme.get("pill_radius", 12), 255)
            glow_img.paste(bg, (blur, blur), glow_rounded)
            for dx in range(-blur, blur+1, 2):
                for dy in range(-blur, blur+1, 2):
                    img.alpha_composite(glow_img, (blur+dx, blur+dy))

    # Gradient background (gradient theme)
    if theme.get("gradient_start") and theme.get("gradient_end"):
        from PIL import ImageGradient
        gradient = _create_gradient_image(
            w, h,
            theme.get("gradient_start", "#FF6B6B"),
            theme.get("gradient_end", "#4ECDC4"),
            theme.get("gradient_angle", 0),
            theme.get("pill_radius", 16)
        )
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([(0, 0), (w-1, h-1)], radius=theme.get("pill_radius", 16), fill=255)
        img.paste(gradient, (0, 0), mask)
    else:
        # Solid background pill
        pill_bg = theme.get("pill_bg", (10, 10, 10, 220))
        if is_active and isinstance(pill_bg, tuple) and len(pill_bg) == 4:
            bg_alpha = min(255, int(pill_bg[3] * 1.05))
            bg_color = (*pill_bg[:3], bg_alpha)
        else:
            bg_color = pill_bg

        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([(0, 0), (w-1, h-1)], radius=theme.get("pill_radius", 14), fill=255)
        img.paste(bg_color, (0, 0), mask)

    # Shadow
    if theme.get("shadow"):
        shadow_alpha = int(200 * theme.get("shadow_alpha", 0.5))
        shadow_blur = theme.get("shadow_blur", 4)
        shadow_offset = theme.get("shadow_offset", (0, 3))
        shadow_mask = Image.new("RGBA", (w + shadow_blur*2, h + shadow_blur*2), (0, 0, 0, 0))
        smd = ImageDraw.Draw(shadow_mask)
        # Create blurred shadow
        shadow_box = Image.new("L", (w, h), shadow_alpha)
        shadow_box = shadow_box.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
        shadow_rounded = make_rounded_rect(Image.new("L", (w, h), 255), w, h, theme.get("pill_radius", 14), shadow_alpha)
        img.paste(shadow_box, (shadow_offset[0], shadow_offset[1]), shadow_rounded)

    # Vignette effect (retro theme)
    if theme.get("vignette"):
        vignette_strength = theme.get("vignette_strength", 0.3)
        vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        vd = ImageDraw.Draw(vignette)
        # Draw darker edges
        for i in range(min(w, h) // 4):
            alpha = int(vignette_strength * 255 * (i / (min(w, h) / 4)))
            vd.rectangle([(i, i), (w-1-i, h-1-i)], outline=(0, 0, 0, alpha))
        img = Image.alpha_composite(img, vignette)

    # Text
    draw.text((px, py), text, font=font, fill=(*color, 255))

    # Underline (minimal theme)
    if theme.get("underline") and not theme.get("split_words"):
        line_color = hex_to_rgb(theme.get("underline_color", "#FFD60A"))
        underline_y = py + th + 4
        line_h = theme.get("underline_height", 3)
        line_w = tw
        line_x = px + (tw - line_w) // 2
        draw.rectangle([(line_x, underline_y), (line_x + line_w, underline_y + line_h)],
                      fill=(*line_color, 200))

    return img


def _create_gradient_image(w: int, h: int, start_hex: str, end_hex: str,
                          angle: float, radius: int) -> Image.Image:
    """Create a rounded rectangle with gradient fill."""
    from PIL import ImageDraw

    start_rgb = hex_to_rgb(start_hex)
    end_rgb = hex_to_rgb(end_hex)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Simple vertical gradient
    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(start_rgb[0] + t * (end_rgb[0] - start_rgb[0]))
        g = int(start_rgb[1] + t * (end_rgb[1] - start_rgb[1]))
        b = int(start_rgb[2] + t * (end_rgb[2] - start_rgb[2]))
        alpha = 220
        draw.line([(0, y), (w, y)], fill=(r, g, b, alpha))

    return img

# ─────────────────────────────────────────────
# ANIMATION HELPERS
# ─────────────────────────────────────────────

def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3

def ease_out_back(t: float) -> float:
    """Overshoot bounce effect."""
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * ((t - 1) ** 3) + c1 * ((t - 1) ** 2)

def ease_in_out(t: float) -> float:
    return t * t * (3 - 2 * t)

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

# ─────────────────────────────────────────────
# WORD TIMELINE BUILDER
# ─────────────────────────────────────────────

def build_word_timeline(segments: list) -> list:
    """Flatten segments into per-word timeline with start/end/is_keyword."""
    words = []
    for seg in segments:
        seg_words = seg.get("words", [])
        if seg_words:
            for i, w in enumerate(seg_words):
                end = (seg_words[i+1]["start"]
                       if i < len(seg_words)-1 else w["end"])
                end = max(end, w["start"] + 0.3)
                word_text = w["word"].strip(".,!?\"'")
                if word_text:
                    words.append({
                        "word": word_text,
                        "start": float(w["start"]),
                        "end": float(end),
                        "is_keyword": word_text.lower() in KEYWORDS
                    })
        else:
            text_words = seg["text"].split()
            if not text_words:
                continue
            dur = max(seg["duration"] / len(text_words), 0.3)
            for j, tw in enumerate(text_words):
                word_text = tw.strip(".,!?\"'")
                if word_text:
                    words.append({
                        "word": word_text,
                        "start": float(seg["start"] + j * dur),
                        "end": float(seg["start"] + (j+1) * dur),
                        "is_keyword": word_text.lower() in KEYWORDS
                    })
    return words

# ─────────────────────────────────────────────
# MAIN CAPTION COMPOSITOR
# ─────────────────────────────────────────────

def composite_captions_onto_video(
    video_path: str,
    segments: list,
    output_path: str,
    theme_name: str = "bold",
    animation: str = None,
    y_position: float = None,
) -> bool:
    """
    Main entry point. Composites animated captions onto video.

    Args:
        video_path:   Input video path
        segments:     List of transcript segments
        output_path:  Output video path
        theme_name:   Theme key (bold, neon, retro, minimal, gradient)
        animation:    Override animation type (pop, bounce, karaoke, typewriter, slide_fade, ripple)
        y_position:   Override Y position (0.0-1.0)
    """
    theme = THEMES.get(theme_name, THEMES[DEFAULT_THEME]).copy()
    if animation:
        theme["animation"] = animation
    if y_position is not None:
        theme["y_position"] = y_position

    anim_type = theme.get("animation", "pop")

    # Build word timeline
    word_times = build_word_timeline(segments)
    if not word_times:
        # No captions needed — copy video
        subprocess.run(["ffmpeg", "-i", video_path, "-c", "copy", "-y", output_path],
                       capture_output=True)
        return os.path.exists(output_path)

    video_dur = get_duration(video_path)

    bounce = (anim_type == "bounce")

    # Route to appropriate animation renderer
    if anim_type == "karaoke":
        return _composite_karaoke(video_path, word_times, video_dur, theme, output_path)
    elif anim_type == "typewriter":
        return _composite_typewriter(video_path, segments, video_dur, theme, output_path)
    elif anim_type == "slide_fade":
        return _composite_slide_fade(video_path, segments, video_dur, theme, output_path)
    elif anim_type == "bounce":
        if has_drawtext():
             return _composite_pop_ffmpeg(video_path, word_times, video_dur, theme, output_path, bounce=True)
        else:
             return _composite_pop_pil(video_path, word_times, video_dur, theme, output_path, bounce=True)
    elif anim_type == "ripple":
        return _composite_ripple(video_path, word_times, video_dur, theme, output_path)
    elif anim_type == "grouped_pop":
        return _composite_grouped_pop(video_path, word_times, video_dur, theme, output_path)
    else:  # pop (default)
        if has_drawtext():
             return _composite_pop_ffmpeg(video_path, word_times, video_dur, theme, output_path, bounce=False)
        else:
             return _composite_pop_pil(video_path, word_times, video_dur, theme, output_path, bounce=False)

# ─────────────────────────────────────────────
# POP ANIMATION (FFpmeg version - fast but needs drawtext)
# ─────────────────────────────────────────────

def _composite_pop_ffmpeg(video_path, word_times, video_dur, theme, output_path, bounce=False):
    """Word-by-word pop animation via FFmpeg drawtext."""
    font_name = theme.get("font_name", "sf_compact_rounded")
    font_path = FONT_PATHS.get(font_name, FONT_PATHS["helvetica"])
    if not os.path.exists(font_path):
        font_path = FONT_PATHS["arial_bold"]

    base_size = theme.get("base_size", 80)
    color_hex = theme.get("color", "#FFFFFF")
    highlight_hex = theme.get("highlight", "#FFD60A")
    y_pos = int(HEIGHT * theme.get("y_position", 0.78))
    pop_dur = 0.12

    filter_parts = []
    input_files = ["-i", video_path]

    for i, w in enumerate(word_times):
        word = w["word"].replace("'", "\\'").replace(":", "\\:")
        start = w["start"]
        end = w["end"]
        color = highlight_hex if w["is_keyword"] else color_hex

        # Pop animation: scale from 0.5 to 1.0 (with optional bounce)
        if bounce:
            # Bounce: overshoot to 1.15 then settle to 1.0
            scale_expr = (
                f"if(lt(t,{start}),0,"
                f"if(lt(t,{start}+{pop_dur}),"
                f"{1.15}-0.15*sin((t-{start})/{pop_dur}*PI),1))"
            )
        else:
            # Standard pop: 0.5 → 1.0 ease-out
            scale_expr = (
                f"if(lt(t,{start}),0,"
                f"if(lt(t,{start}+{pop_dur}),"
                f"0.5+0.5*(t-{start})/{pop_dur},1))"
            )

        # Box styling
        box_color = "black@0.75"
        box_border = 18
        box_radius = theme.get("pill_radius", 18)

        filter_parts.append(
            f"drawtext=text='{word}':"
            f"fontfile='{font_path}':"
            f"fontsize={base_size}:"
            f"fontcolor={color}:"
            f"x=(w-text_w)/2:y={y_pos}:"
            f"enable='between(t,{start},{end})':"
            f"scale={scale_expr}:{scale_expr}"
        )

    # Build command
    full_filter = ",".join(filter_parts)
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", full_filter,
        "-c:a", "copy" if has_audio_stream(video_path) else "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)

    if r.returncode != 0:
        print(f"    pop animation failed: {r.stderr[:200]}")
        return _composite_pop_pil(video_path, word_times, video_dur, theme, output_path, bounce=bounce)

    return True

# ─────────────────────────────────────────────
# POP ANIMATION (PIL version - reliable, works everywhere)
# ─────────────────────────────────────────────

def _composite_pop_pil(video_path, word_times, video_dur, theme, output_path, bounce=False):
    """Word-by-word pop animation via PIL (rendering frame by frame)."""
    frames_dir = f"/tmp/captions_pop_pil"
    os.makedirs(frames_dir, exist_ok=True)

    fps = 25
    # Extract frames
    subprocess.run([
        "ffmpeg", "-i", video_path,
        "-vf", f"fps={fps},scale={WIDTH}:{HEIGHT}",
        "-y", f"{frames_dir}/frame_%06d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    font_name = theme.get("font_name", "sf_compact_rounded")
    base_size = theme.get("base_size", 80)
    y_pos = int(HEIGHT * theme.get("y_position", 0.78))
    pop_dur = 0.12

    print(f"  Pop (PIL): processing {len(frames)} frames...")

    for fi, frame_name in enumerate(frames):
        t = fi / fps
        # Find current word
        current_word = None
        for w in word_times:
            if w["start"] <= t < w["end"]:
                current_word = w
                break

        if not current_word:
            continue

        frame_path = os.path.join(frames_dir, frame_name)
        img = Image.open(frame_path).convert("RGBA")

        # Create word pill
        start = current_word["start"]
        local_t = t - start
        
        # Pop scale
        if bounce:
            if local_t < pop_dur:
                progress = local_t / pop_dur
                scale = 1.15 * math.sin(progress * math.pi)
                if scale < 1.0 and progress > 0.5: scale = 1.0
            else:
                scale = 1.0
        else:
            scale = min(1.0, 0.5 + 0.5 * (local_t / pop_dur))

        pill = create_caption_pill(
            current_word["word"],
            theme,
            is_keyword=current_word["is_keyword"],
            is_active=True,
            font_size=int(base_size * scale)
        )

        # Paste pill
        px = (WIDTH - pill.width) // 2
        py = y_pos - pill.height // 2
        img.alpha_composite(pill, (px, py))
        
        img.convert("RGB").save(frame_path)

    # Reassemble
    cmd = [
        "ffmpeg", "-r", str(fps),
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", video_path,
        "-map", "0:v"
    ]
    if has_audio_stream(video_path):
        cmd += ["-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac"]

    cmd += ["-shortest", "-y", output_path]
    r = subprocess.run(cmd, capture_output=True)

    # Cleanup
    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0

# ─────────────────────────────────────────────
# KARAOKE ANIMATION (current word highlighted, others dimmed)
# ─────────────────────────────────────────────

def _composite_karaoke(video_path, word_times, video_dur, theme, output_path):
    """Karaoke style: current word highlighted, all words visible, others dimmed."""
    frames_dir = f"/tmp/captions_karaoke"
    os.makedirs(frames_dir, exist_ok=True)

    font_name = theme.get("font_name", "sf_compact_rounded")
    base_size = theme.get("base_size", 80)
    color_hex = theme.get("color", "#FFFFFF")
    highlight_hex = theme.get("highlight", "#FFD60A")
    y_pos_pct = theme.get("y_position", 0.78)
    y_pos = int(HEIGHT * y_pos_pct)
    font = load_font(font_name, base_size)

    # First pass: extract frames
    subprocess.run([
        "ffmpeg", "-i", video_path,
        "-vf", f"fps=25,scale={WIDTH}:{HEIGHT}",
        "-y", f"{frames_dir}/frame_%06d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    fps = 25
    print(f"  Karaoke: processing {len(frames)} frames...")

    # Build word positions (all words laid out)
    # Pre-compute all word positions
    all_words_text = " ".join(w["word"] for w in word_times)
    max_width = WIDTH - 160
    lines = wrap_text(all_words_text, theme, max_width)

    # Get line height
    _, line_h = measure_text("Ay", font)
    line_spacing = 10
    total_h = len(lines) * (line_h + line_spacing)
    start_y = y_pos

    # Per-word x positions
    word_x = []
    word_y = []
    current_y = start_y
    for line in lines:
        words_in_line = line.split()
        line_w, _ = measure_text(line, font)
        x = (WIDTH - line_w) // 2
        for w_in_line in words_in_line:
            word_x.append(x)
            word_y.append(current_y)
            ww, _ = measure_text(w_in_line + " ", font)
            x += ww
        current_y += line_h + line_spacing

    # Process each frame
    for fi, frame_name in enumerate(frames):
        frame_time = fi / fps
        frame_path = os.path.join(frames_dir, frame_name)
        img = Image.open(frame_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        # Find current word index
        current_idx = -1
        for wi, w in enumerate(word_times):
            if w["start"] <= frame_time < w["end"]:
                current_idx = wi
                break

        # Draw all words
        wi = 0
        for line in lines:
            words_in_line = line.split()
            line_w, _ = measure_text(line, font)
            lx = (WIDTH - line_w) // 2
            for w_text in words_in_line:
                is_current = (wi == current_idx)
                is_past = (wi < current_idx)
                is_kw = word_times[wi]["is_keyword"] if wi < len(word_times) else False

                # Color
                if is_current:
                    col = hex_to_rgb(highlight_hex)
                    scale = 1.1
                elif is_past:
                    col = hex_to_rgb(color_hex)
                    scale = 1.0
                else:
                    col = hex_to_rgb(color_hex)
                    col = tuple(max(80, c) for c in col)  # dim future words
                    scale = 1.0

                ww, wh = measure_text(w_text, font)

                # Shadow
                if theme.get("shadow"):
                    draw.text((lx + 2, word_y[wi] + 2), w_text, font=font,
                              fill=(0, 0, 0, 100))

                # Scale for current word
                if is_current and abs(scale - 1.0) > 0.01:
                    # Render to temp and scale
                    tmp_img = Image.new("RGBA", (ww + 20, wh + 20), (0, 0, 0, 0))
                    tmp_draw = ImageDraw.Draw(tmp_img)
                    tmp_draw.text((10, 5), w_text, font=font, fill=(*col, 255))
                    scaled = tmp_img.resize((int((ww+20)*scale), int((wh+20)*scale)), Image.LANCZOS)
                    ox = lx - (scaled.width - ww) // 2
                    oy = word_y[wi] - (scaled.height - wh) // 2
                    img.paste(scaled, (max(0, ox), max(0, oy)), scaled)
                else:
                    draw.text((lx, word_y[wi]), w_text, font=font, fill=(*col, 220))

                ww_space, _ = measure_text(" ", font)
                lx += ww + ww_space
                wi += 1

        img.convert("RGB").save(frame_path)

    # Reassemble video
    cmd = [
        "ffmpeg", "-r", str(fps),
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", video_path,
        "-map", "0:v"
    ]
    if has_audio_stream(video_path):
        cmd += ["-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac"]
        
    cmd += ["-shortest", "-y", output_path]
    r = subprocess.run(cmd, capture_output=True)

    # Cleanup
    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0

# ─────────────────────────────────────────────
# TYPEWRITER ANIMATION
# ─────────────────────────────────────────────

def _composite_typewriter(video_path, segments, video_dur, theme, output_path):
    """Character-by-character typewriter reveal."""
    frames_dir = f"/tmp/captions_typewriter"
    os.makedirs(frames_dir, exist_ok=True)

    font_name = theme.get("font_name", "helvetica_neue")
    base_size = theme.get("base_size", 72)
    color_hex = theme.get("color", "#FFFFFF")
    y_pos_pct = theme.get("y_position", 0.82)
    font = load_font(font_name, base_size)

    # Extract frames
    subprocess.run([
        "ffmpeg", "-i", video_path,
        "-vf", f"fps=25,scale={WIDTH}:{HEIGHT}",
        "-y", f"{frames_dir}/frame_%06d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    fps = 25
    max_width = WIDTH - 160

    # Build full text from segments
    full_text = " ".join(seg["text"] for seg in segments)
    lines = wrap_text(full_text, theme, max_width)
    _, line_h = measure_text("Ay", font)
    line_spacing = 10
    total_h = len(lines) * (line_h + line_spacing)
    start_y = int(HEIGHT * y_pos_pct) - total_h // 2

    # Flatten characters with positions
    char_pos = []
    for line in lines:
        line_w, _ = measure_text(line, font)
        lx = (WIDTH - line_w) // 2
        for ch in line:
            char_pos.append((ch, lx, start_y + len(char_pos) // 30 * (line_h + line_spacing)))
            cw, _ = measure_text(ch, font)
            lx += cw

    chars_per_frame = 2  # typing speed

    for fi, frame_name in enumerate(frames):
        frame_time = fi / fps
        visible_chars = min(len(char_pos), int(frame_time * fps * chars_per_frame / fps))

        frame_path = os.path.join(frames_dir, frame_name)
        img = Image.open(frame_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        for ci in range(visible_chars):
            ch, cx, cy = char_pos[ci]
            draw.text((cx + 2, cy + 2), ch, font=font, fill=(0, 0, 0, 80))
            draw.text((cx, cy), ch, font=font, fill=(*hex_to_rgb(color_hex), 255))

        img.convert("RGB").save(frame_path)

    # Reassemble
    cmd = [
        "ffmpeg", "-r", str(fps),
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", video_path,
        "-map", "0:v"
    ]
    if has_audio_stream(video_path):
        cmd += ["-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac"]

    cmd += ["-shortest", "-y", output_path]
    r = subprocess.run(cmd, capture_output=True)

    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0

# ─────────────────────────────────────────────
# SLIDE/FADE ANIMATION
# ─────────────────────────────────────────────

def _composite_slide_fade(video_path, segments, video_dur, theme, output_path):
    """Line-by-line slide in with fade."""
    frames_dir = f"/tmp/captions_slidefade"
    os.makedirs(frames_dir, exist_ok=True)

    font_name = theme.get("font_name", "sf_compact")
    base_size = theme.get("base_size", 80)
    color_hex = theme.get("color", "#FFFFFF")
    y_pos_pct = theme.get("y_position", 0.78)
    direction = theme.get("slide_direction", "up")
    font = load_font(font_name, base_size)

    subprocess.run([
        "ffmpeg", "-i", video_path,
        "-vf", f"fps=25,scale={WIDTH}:{HEIGHT}",
        "-y", f"{frames_dir}/frame_%06d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    fps = 25
    max_width = WIDTH - 160

    full_text = " ".join(seg["text"] for seg in segments)
    lines = wrap_text(full_text, theme, max_width)
    _, line_h = measure_text("Ay", font)
    line_spacing = 10
    total_h = len(lines) * (line_h + line_spacing)
    start_y = int(HEIGHT * y_pos_pct) - total_h // 2

    # Slide direction offsets
    offsets = {"up": 60, "down": -60, "left": 80, "right": -80}
    slide_dist = offsets.get(direction, 60)
    dx = slide_dist if direction in ("left", "right") else 0
    dy = slide_dist if direction in ("up", "down") else 0

    for fi, frame_name in enumerate(frames):
        frame_time = fi / fps
        frame_path = os.path.join(frames_dir, frame_name)
        img = Image.open(frame_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        current_y = start_y
        for li, line in enumerate(lines):
            line_w, _ = measure_text(line, font)
            lx = (WIDTH - line_w) // 2

            # Stagger: each line starts later
            stagger_delay = li * 0.15
            local_t = max(0, frame_time - stagger_delay)
            fade_dur = 0.4
            progress = min(1.0, local_t / fade_dur)
            eased = ease_out_cubic(progress)

            alpha = int(255 * eased)
            ox = int(lerp(dx, 0, eased))
            oy = int(lerp(dy, 0, eased))

            # Shadow
            if theme.get("shadow"):
                draw.text((lx + ox + 2, current_y + oy + 2), line, font=font,
                          fill=(0, 0, 0, int(alpha * 0.4)))
            draw.text((lx + ox, current_y + oy), line, font=font,
                      fill=(*hex_to_rgb(color_hex), alpha))

            current_y += line_h + line_spacing

        img.convert("RGB").save(frame_path)

    cmd = [
        "ffmpeg", "-r", str(fps),
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", video_path,
        "-map", "0:v"
    ]
    if has_audio_stream(video_path):
        cmd += ["-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac"]

    cmd += ["-shortest", "-y", output_path]
    r = subprocess.run(cmd, capture_output=True)

    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0

# ─────────────────────────────────────────────
# RIPPLE ANIMATION
# ─────────────────────────────────────────────

def _composite_ripple(video_path, word_times, video_dur, theme, output_path):
    """Wave/ripple effect where characters appear in a wave."""
    frames_dir = f"/tmp/captions_ripple"
    os.makedirs(frames_dir, exist_ok=True)

    font_name = theme.get("font_name", "sf_compact_rounded")
    base_size = theme.get("base_size", 80)
    color_hex = theme.get("color", "#FFFFFF")
    highlight_hex = theme.get("highlight", "#FFD60A")
    y_pos_pct = theme.get("y_position", 0.78)
    font = load_font(font_name, base_size)

    subprocess.run([
        "ffmpeg", "-i", video_path,
        "-vf", f"fps=25,scale={WIDTH}:{HEIGHT}",
        "-y", f"{frames_dir}/frame_%06d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    fps = 25
    max_width = WIDTH - 160
    full_text = " ".join(w["word"] for w in word_times)
    lines = wrap_text(full_text, theme, max_width)

    _, line_h = measure_text("Ay", font)
    line_spacing = 10
    total_h = len(lines) * (line_h + line_spacing)
    start_y = int(HEIGHT * y_pos_pct) - total_h // 2

    # Flatten chars
    flat_chars = []
    for line in lines:
        line_w, _ = measure_text(line, font)
        lx = (WIDTH - line_w) // 2
        for ch in line:
            flat_chars.append((ch, lx, start_y + len(flat_chars) // 25 * (line_h + line_spacing)))
            cw, _ = measure_text(ch, font)
            lx += cw

    wave_length = 8  # chars in wave

    for fi, frame_name in enumerate(frames):
        frame_time = fi / fps
        frame_path = os.path.join(frames_dir, frame_name)
        img = Image.open(frame_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        # Find which word is current
        current_word_idx = -1
        for wi, w in enumerate(word_times):
            if w["start"] <= frame_time < w["end"]:
                current_word_idx = wi
                break

        # Find char index for current word
        char_idx = 0
        for wi, w in enumerate(word_times):
            if wi == current_word_idx:
                break
            char_idx += len(w["word"]) + 1  # +1 for space

        visible_chars = min(len(flat_chars), char_idx + wave_length)

        for ci in range(visible_chars):
            ch, cx, cy = flat_chars[ci]
            is_current_word = (ci >= char_idx and ci < char_idx + wave_length)

            # Wave offset
            wave_pos = ci - char_idx
            wave_factor = max(0, 1 - wave_pos / wave_length)
            char_y = cy - int(10 * wave_factor)

            # Color
            if is_current_word:
                col = hex_to_rgb(highlight_hex)
            else:
                col = hex_to_rgb(color_hex)

            alpha = 255 if is_current_word else 180

            draw.text((cx + 2, char_y + 2), ch, font=font, fill=(0, 0, 0, 60))
            draw.text((cx, char_y), ch, font=font, fill=(*col, alpha))

        img.convert("RGB").save(frame_path)

    cmd = [
        "ffmpeg", "-r", str(fps),
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", video_path,
        "-map", "0:v"
    ]
    if has_audio_stream(video_path):
        cmd += ["-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac"]

    cmd += ["-shortest", "-y", output_path]
    r = subprocess.run(cmd, capture_output=True)

    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0

# ─────────────────────────────────────────────
# SIMPLE STATIC FALLBACK
# ─────────────────────────────────────────────

def _composite_simple_captions(video_path, word_times, theme, output_path):
    """Static captions — use pop PIL without animation for reliability."""
    return _composite_pop_pil(video_path, word_times, video_dur=0, theme=theme, output_path=output_path, bounce=False)

# ─────────────────────────────────────────────
# UTILITIES
# ─────────────────────────────────────────────

def get_duration(media_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        media_path
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except:
        return 0.0

def add_theme(name: str, theme_def: dict):
    """Register a new theme at runtime."""
    THEMES[name] = theme_def

# ─────────────────────────────────────────────
# BEHOOKED / VIDURUSH GROUPED POP ANIMATION
# ─────────────────────────────────────────────

def _composite_grouped_pop(video_path, word_times, video_dur, theme, output_path):
    """
    Vidurush / BeHooked style: 
    - Words shown in groups of 3-4
    - Current word highlighted + scaled (pop)
    - Past words in group stay but dim
    - Group clears when new group starts
    """
    frames_dir = f"/tmp/captions_grouped_pop"
    os.makedirs(frames_dir, exist_ok=True)
    
    fps = 25
    # Extract frames
    subprocess.run([
        "ffmpeg", "-i", video_path,
        "-vf", f"fps={fps},scale={WIDTH}:{HEIGHT}",
        "-y", f"{frames_dir}/frame_%06d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    font_name = theme.get("font_name", "sf_compact_rounded")
    base_size = theme.get("base_size", 82)
    y_pos = int(HEIGHT * theme.get("y_position", 0.72))
    pop_dur = 0.12
    max_scale = theme.get("pop_scale", 1.25)
    words_per_chunk = theme.get("words_per_line", 3)

    # Chunk word_times into groups
    chunks = []
    for i in range(0, len(word_times), words_per_chunk):
        chunks.append(word_times[i : i + words_per_chunk])

    # Pre-render pills for each word in each chunk to avoid redundancy
    # We need: active scaled pill, and dimmed base pill for each word
    chunk_meta = []
    for chunk in chunks:
        meta = []
        # Calculate full line width to center the chunk
        full_line_text = " ".join(w["word"] for w in chunk)
        font = load_font(font_name, base_size)
        lw, lh = measure_text(full_line_text, font)
        
        start_x = (WIDTH - lw) // 2
        cx = start_x
        
        for w in chunk:
            # Active (Highlighted Cyan)
            active_pill = create_caption_pill(
                w["word"], theme, is_keyword=w["is_keyword"], 
                is_active=True, font_size=base_size
            )
            # Dimmed (Base text dimmed)
            dim_pill = create_caption_pill(
                w["word"], theme, is_keyword=False, 
                is_active=False, font_size=base_size,
                is_past=True
            )
            
            ww, _ = measure_text(w["word"] + " ", font)
            meta.append({
                "word": w,
                "x": cx,
                "w": ww,
                "active": active_pill,
                "dim": dim_pill
            })
            cx += ww
        chunk_meta.append(meta)

    print(f"  Grouped Pop: processing {len(frames)} frames in {len(chunks)} groups...")

    for fi, frame_name in enumerate(frames):
        t = fi / fps
        
        # Determine which chunk we are in
        current_chunk_idx = -1
        for ci, chunk in enumerate(chunks):
            if chunk[0]["start"] <= t < chunk[-1]["end"]:
                current_chunk_idx = ci
                break
        
        if current_chunk_idx == -1:
             continue

        frame_path = os.path.join(frames_dir, frame_name)
        img = Image.open(frame_path).convert("RGBA")
        
        # Render the current chunk
        meta_list = chunk_meta[current_chunk_idx]
        for mi, m in enumerate(meta_list):
            w_data = m["word"]
            is_active = (w_data["start"] <= t < w_data["end"])
            is_past = (t >= w_data["end"])
            
            if is_active:
                # Calculate pop scaling
                local_t = t - w_data["start"]
                scale = 1.0
                if local_t < pop_dur:
                    progress = local_t / pop_dur
                    scale = 1.0 + (max_scale - 1.0) * math.sin(progress * math.pi)
                
                # Use scaled active pill
                pill = m["active"]
                if scale > 1.05:
                    nw = int(pill.width * scale)
                    nh = int(pill.height * scale)
                    pill = pill.resize((nw, nh), Image.LANCZOS)
                
                px = m["x"] - (pill.width - m["active"].width) // 2
                py = y_pos - (pill.height - m["active"].height) // 2
                img.alpha_composite(pill, (px, py))
            elif is_past:
                # Use dimmed pill
                pill = m["dim"]
                img.alpha_composite(pill, (m["x"], y_pos))
            else:
                # Pre-spoken: just show dimmed but maybe even lighter
                pill = m["dim"]
                img.alpha_composite(pill, (m["x"], y_pos))

        img.convert("RGB").save(frame_path)

    # Reassemble video
    cmd = [
        "ffmpeg", "-r", str(fps),
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", video_path,
        "-map", "0:v"
    ]
    if has_audio_stream(video_path):
        cmd += ["-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac"]

    cmd += ["-shortest", "-y", output_path]
    r = subprocess.run(cmd, capture_output=True)

    # Cleanup
    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0
