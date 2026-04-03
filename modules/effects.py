"""
effects.py — Advanced visual effects for scene types.
Glitch, light leak, film burn, mirror, zoom blur, countdown.
"""

import os
import subprocess
import random
import math
from PIL import Image, ImageDraw, ImageFilter
from config import WIDTH, HEIGHT


def apply_glitch_effect(
    input_path: str,
    output_path: str,
    intensity: float = 0.5,
    duration: float = None
) -> bool:
    """
    Apply glitch effect to a video clip.
    RGB split, horizontal displacement, pixel sort simulation.
    """
    if duration is None:
        duration = get_duration(input_path)

    # Create glitch frames
    frames_dir = f"/tmp/effects_glitch"
    os.makedirs(frames_dir, exist_ok=True)

    subprocess.run([
        "ffmpeg", "-i", input_path,
        "-vf", f"fps=12",
        "-y", f"{frames_dir}/frame_%04d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    for fname in frames:
        frame_path = os.path.join(frames_dir, fname)
        img = Image.open(frame_path).convert("RGB")
        w, h = img.size

        # RGB split
        if random.random() < intensity:
            img_array = img.copy()
            pixels = img_array.load()
            offset = int(10 * intensity * random.random())

            for x in range(w):
                for y in range(h):
                    r = pixels[x, y][0]
                    if x + offset < w:
                        pixels[x, y] = (pixels[x + offset, y][0], pixels[x, y][1], pixels[x, y][2])

            # Horizontal slice displacement
            if random.random() < 0.3:
                slice_y = random.randint(0, h - h//10)
                slice_h = random.randint(h//20, h//5)
                slice_img = img_array.crop((0, slice_y, w, slice_y + slice_h))
                shift = int(random.uniform(-50, 50) * intensity)
                new_slice = Image.new("RGB", (w, slice_h))
                new_slice.paste(slice_img, (shift, 0))
                img_array.paste(new_slice, (0, slice_y))

            img = img_array

        # Noise
        if random.random() < intensity * 0.5:
            noise_array = img.copy()
            npixels = noise_array.load()
            for _ in range(int(w * h * 0.01 * intensity)):
                x, y = random.randint(0, w-1), random.randint(0, h-1)
                npixels[x, y] = (
                    random.randint(0, 255),
                    random.randint(0, 255),
                    random.randint(0, 255)
                )
            img = noise_array

        img.save(frame_path)

    cmd = [
        "ffmpeg", "-r", "12",
        "-i", f"{frames_dir}/frame_%04d.png",
        "-i", input_path,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-c:a", "aac",
        "-shortest", "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)

    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0


def apply_light_leak(
    output_path: str,
    color: str = "#FF6B6B",
    position: str = "random",
    size: float = 0.3
) -> bool:
    """
    Generate a light leak overlay image.
    Can be composited over video using blend mode.
    """
    leak_w = int(WIDTH * size)
    leak_h = int(HEIGHT * size)

    if position == "random":
        x = random.randint(0, WIDTH - leak_w)
        y = random.randint(0, HEIGHT - leak_h)
    elif position == "top_left":
        x, y = 0, 0
    elif position == "top_right":
        x, y = WIDTH - leak_w, 0
    elif position == "bottom_left":
        x, y = 0, HEIGHT - leak_h
    else:  # bottom_right or center
        x, y = WIDTH - leak_w, HEIGHT - leak_h

    # Parse color
    color = color.lstrip("#")
    r = int(color[0:2], 16)
    g = int(color[2:4], 16)
    b = int(color[4:6], 16)

    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Radial gradient leak
    for i in range(100, 0, -2):
        alpha = int(50 * (1 - i/100) * 0.6)
        radius = int(leak_w * (i/100) * 0.5)
        draw.ellipse(
            [(x + leak_w//2 - radius, y + leak_h//2 - radius),
             (x + leak_w//2 + radius, y + leak_h//2 + radius)],
            fill=(r, g, b, alpha)
        )

    img.save(output_path)
    return True


def apply_film_burn(
    base_clip_path: str,
    output_path: str,
    burn_color: str = "#FF4500"
) -> bool:
    """
    Apply film burn effect overlay.
    Bright warm colors burning through the clip.
    """
    dur = get_duration(base_clip_path)
    if dur == 0:
        return False

    # Generate burn overlay frames
    frames_dir = f"/tmp/effects_filmburn"
    os.makedirs(frames_dir, exist_ok=True)

    subprocess.run([
        "ffmpeg", "-i", base_clip_path,
        "-vf", "fps=12",
        "-y", f"{frames_dir}/frame_%04d.png"
    ], capture_output=True)

    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    if not frames:
        return False

    burn_color = burn_color.lstrip("#")
    br = int(burn_color[0:2], 16)
    bg = int(burn_color[2:4], 16)
    bb = int(burn_color[4:6], 16)

    total = len(frames)
    for fi, fname in enumerate(frames):
        progress = fi / total
        frame_path = os.path.join(frames_dir, fname)
        img = Image.open(frame_path).convert("RGB")

        # Additive blend with burn color based on progress
        burn_alpha = int(80 * (1 - abs(progress - 0.5) * 2))
        burn_img = Image.new("RGB", (WIDTH, HEIGHT), (br, bg, bb))
        img = Image.blend(img, burn_img, burn_alpha / 255 * 0.5)

        img.save(frame_path)

    cmd = [
        "ffmpeg", "-r", "12",
        "-i", f"{frames_dir}/frame_%04d.png",
        "-i", base_clip_path,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-c:a", "aac",
        "-shortest", "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)

    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return r.returncode == 0


def apply_mirror_effect(
    input_path: str,
    output_path: str,
    axis: str = "vertical"
) -> bool:
    """
    Apply mirror/reflect effect.
    axis: 'vertical' (left-right mirror) or 'horizontal' (top-bottom mirror)
    """
    if axis == "vertical":
        flip = "hflip"
    else:
        flip = "vflip"

    cmd = [
        "ffmpeg", "-i", input_path,
        "-vf", f"split[main][mirr];[mirr]{flip}[mirror];[main][mirror]blend=all_expr='if(lt(X,W/2),A,B)':shortest=1[out]",
        "-map", "[out]",
        "-map", "0:a?",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def apply_zoom_blur(
    input_path: str,
    output_path: str,
    zoom_factor: float = 1.5,
    duration: float = None
) -> bool:
    """
    Apply zoom blur motion effect.
    Creates a sense of forward motion.
    """
    if duration is None:
        duration = get_duration(input_path)

    # Use FFmpeg zoompan filter for zoom blur effect
    zoom_factor_str = f"min(zoom+0.01*{zoom_factor}, {zoom_factor})"

    cmd = [
        "ffmpeg", "-i", input_path,
        "-vf",
        f"zoompan=z='min(zoom+0.005,{zoom_factor})':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_countdown_video(
    seconds: int = 3,
    width: int = WIDTH,
    height: int = HEIGHT,
    style: str = "circle",
    output_path: str = "/tmp/countdown.mp4"
) -> str:
    """
    Generate a countdown intro video.
    Returns path to the generated video.
    """
    frames_dir = f"/tmp/effects_countdown"
    os.makedirs(frames_dir, exist_ok=True)

    for i in range(seconds, 0, -1):
        for frame_num in range(25):  # 1 second at 25fps
            img = Image.new("RGB", (width, height), (10, 10, 20))
            draw = ImageDraw.Draw(img)

            if style == "circle":
                # Draw countdown number in a circle
                cx, cy = width // 2, height // 2
                radius = min(width, height) // 4

                # Outer circle
                draw.ellipse(
                    [(cx - radius, cy - radius), (cx + radius, cy + radius)],
                    outline=(255, 255, 255), width=8
                )

                # Number
                try:
                    from PIL import ImageFont
                    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 200)
                except:
                    font = ImageFont.load_default()

                # Get text bounding box for centering
                bbox = draw.textbbox((0, 0), str(i), font=font)
                text_w = bbox[2] - bbox[0]
                text_h = bbox[3] - bbox[1]
                draw.text(
                    (cx - text_w//2, cy - text_h//2 - 20),
                    str(i),
                    font=font,
                    fill=(255, 255, 255)
                )

            elif style == "digital":
                # Large number with glow
                try:
                    from PIL import ImageFont
                    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 300)
                except:
                    font = ImageFont.load_default()

                bbox = draw.textbbox((0, 0), str(i), font=font)
                text_w = bbox[2] - bbox[0]
                text_h = bbox[3] - bbox[1]
                cx, cy = width // 2, height // 2

                # Glow
                for blur in range(20, 0, -2):
                    alpha = 255 // blur
                    glow_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                    gd = ImageDraw.Draw(glow_img)
                    gd.text(
                        (cx - text_w//2, cy - text_h//2 - 20),
                        str(i), font=font, fill=(255, 200, 0, alpha)
                    )
                    img.paste(glow_img, (0, 0), glow_img)

                draw.text(
                    (cx - text_w//2, cy - text_h//2 - 20),
                    str(i),
                    font=font,
                    fill=(255, 255, 255)
                )

            img.save(f"{frames_dir}/countdown_{i:02d}_{frame_num:04d}.png")

    cmd = [
        "ffmpeg", "-r", "25",
        "-i", f"{frames_dir}/countdown_%02d_%04d.png",
        "-vf", f"scale={width}:{height}",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)

    try:
        import shutil
        shutil.rmtree(frames_dir)
    except:
        pass

    return output_path if r.returncode == 0 else None


def get_duration(media_path: str) -> float:
    """Get media duration in seconds."""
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
