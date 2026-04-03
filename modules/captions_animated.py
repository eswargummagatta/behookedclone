import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont
from config import (
    WIDTH, HEIGHT, FONT_SIZE, FONT_COLOR,
    HIGHLIGHT_COLOR, KEYWORDS
)

os.makedirs("/tmp/reels_captions", exist_ok=True)


def get_font(size: int, bold: bool = False):
    """Load system font with fallback."""
    paths = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold
        else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def create_word_pill(
    word: str,
    is_keyword: bool,
    is_active: bool = False,
    font_size: int = 80
) -> Image.Image:
    """
    Create a pill-shaped caption for a word.
    is_active: when True, word is currently being spoken (brighter)
    """
    from config import PILL_BG, PILL_TEXT, PILL_HIGHLIGHT, PILL_RADIUS

    font = get_font(font_size, bold=True)
    dummy = Image.new("RGBA", (1, 1))
    d = ImageDraw.Draw(dummy)
    bbox = d.textbbox((0, 0), word, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    px, py = 40, 20
    w = tw + px * 2
    h = th + py * 2

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background
    bg_alpha = 230 if is_active else 200
    bg_color = (*PILL_BG[:3], bg_alpha)
    draw.rounded_rectangle(
        [(0, 0), (w, h)],
        radius=PILL_RADIUS,
        fill=bg_color
    )

    # Text color - yellow for keywords, white for normal
    if is_keyword:
        color = PILL_HIGHLIGHT
    else:
        color = PILL_TEXT

    # Brighten active word
    if is_active:
        color = tuple(min(c + 30, 255) for c in color)

    draw.text((px, py), word, font=font, fill=color)
    return img


def generate_caption_frames(
    segments: list,
    output_dir: str,
    fps: int = 25
) -> list:
    """
    Generate individual caption frames for each word.
    Returns list of (frame_path, start_time, end_time, word).
    """
    os.makedirs(output_dir, exist_ok=True)

    # Get all words with timestamps
    words = []
    for seg in segments:
        seg_words = seg.get("words", [])
        if seg_words:
            for w in seg_words:
                words.append({
                    "word": w["word"].strip(".,!?\"'"),
                    "start": w["start"],
                    "end": w["end"]
                })
        else:
            # Fallback: split segment text
            text_words = seg["text"].split()
            if text_words:
                dur = seg["duration"] / len(text_words)
                for j, tw in enumerate(text_words):
                    words.append({
                        "word": tw.strip(".,!?\"'"),
                        "start": seg["start"] + j * dur,
                        "end": seg["start"] + (j + 1) * dur
                    })

    caption_y = int(HEIGHT * 0.78)
    frame_data = []

    for i, word_info in enumerate(words):
        word = word_info["word"]
        if not word:
            continue

        is_kw = word.lower() in KEYWORDS

        # Create pill image
        pill = create_word_pill(word, is_kw, font_size=FONT_SIZE)

        # Save frame
        frame_path = f"{output_dir}/caption_{i:04d}.png"
        pill.save(frame_path)

        frame_data.append({
            "path": frame_path,
            "start": word_info["start"],
            "end": word_info["end"],
            "word": word,
            "is_keyword": is_kw
        })

    return frame_data


def create_karaoke_overlay(
    segments: list,
    output_path: str,
    video_duration: float
) -> bool:
    """
    Create a video overlay with animated karaoke-style captions.
    Words pop in as they're spoken, with keywords highlighted.
    """
    tmp_dir = f"/tmp/reels_captions/karaoke_{os.getpid()}"
    os.makedirs(tmp_dir, exist_ok=True)

    # Generate caption frames
    frames = generate_caption_frames(segments, f"{tmp_dir}/frames")

    if not frames:
        return False

    # Build filter complex for all captions
    # Each caption: fade in, position, fade out
    filter_parts = []
    inputs = []

    # Create a transparent background first
    inputs.extend(["-f", "lavfi", "-i", f"color=c=black@0:s={WIDTH}x{HEIGHT}:d={video_duration}"])

    for i, f in enumerate(frames):
        duration = f["end"] - f["start"]
        if duration < 0.05:
            continue

        # Add caption image as input
        inputs.extend(["-loop", "1", "-i", f["path"]])
        input_idx = len(inputs) - 1

        # Calculate timing
        fade_in_dur = min(0.1, duration * 0.3)
        fade_out_dur = min(0.1, duration * 0.3)

        # Scale and position
        # Pills are created at word size, need to overlay centered
        filter_parts.append(
            f"[{input_idx}:v]scale=iw:ih[cap{i}]"
        )

    # Simpler approach: create single caption strip video
    # Then overlay on main video
    list_file = f"{tmp_dir}/captions_list.txt"

    # Build video from frames using concat
    with open(list_file, "w") as f:
        for frame in frames:
            dur = frame["end"] - frame["start"]
            if dur > 0:
                f.write(f"file '{frame['path']}'\n")
                f.write(f"duration {dur}\n")

    # Create caption video strip
    caption_video = f"{tmp_dir}/captions_strip.mp4"
    cmd = [
        "ffmpeg",
        "-f", "concat", "-safe", "0",
        "-i", list_file,
        "-vf", f"scale={WIDTH}:{HEIGHT},format=yuva420p",
        "-c:v", "libx264",
        "-pix_fmt", "yuva420p",
        "-y", caption_video
    ]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        return False

    # Now overlay captions on transparent background at correct Y position
    # This is a simplified version - full karaoke needs per-word timing
    print(f"    Generated {len(frames)} caption frames")
    return True


def add_captions_to_video(
    video_path: str,
    segments: list,
    output_path: str,
    style: str = "pop"
) -> bool:
    """
    Add animated captions to video.

    Styles:
    - pop: Words pop in one at a time
    - karaoke: Current word highlighted, others dim
    - full: All words visible, current word bright
    """
    tmp_dir = f"/tmp/reels_captions/style_{style}_{os.getpid()}"
    os.makedirs(tmp_dir, exist_ok=True)

    video_dur = get_duration(video_path)
    if video_dur == 0:
        return False

    # Get word timestamps
    words = []
    for seg in segments:
        seg_words = seg.get("words", [])
        if seg_words:
            for w in seg_words:
                word = w["word"].strip(".,!?\"'")
                if word:
                    words.append({
                        "word": word,
                        "start": w["start"],
                        "end": w["end"],
                        "is_keyword": w["word"].lower().strip() in KEYWORDS
                    })
        else:
            text_words = seg["text"].split()
            if text_words:
                dur = seg["duration"] / len(text_words)
                for j, tw in enumerate(text_words):
                    word = tw.strip(".,!?\"'")
                    if word:
                        words.append({
                            "word": word,
                            "start": seg["start"] + j * dur,
                            "end": seg["start"] + (j + 1) * dur,
                            "is_keyword": tw.lower() in KEYWORDS
                        })

    if not words:
        # No captions to add
        cmd = ["ffmpeg", "-i", video_path, "-c", "copy", "-y", output_path]
        r = subprocess.run(cmd, capture_output=True)
        return r.returncode == 0

    # Create filter for animated captions
    # Using drawtext with enable_between for timing

    filter_parts = []
    font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

    # Build drawtext filters for each word
    caption_y = int(HEIGHT * 0.78)

    for i, w in enumerate(words):
        color = "yellow" if w["is_keyword"] else "white"
        enable = f"between(t,{w['start']},{w['end']})"

        # Pop animation: scale from 0 to 1
        scale_expr = f"if(lt(t-{w['start']},0.1),0.5+0.5*(t-{w['start']})/0.1,1)"

        filter_parts.append(
            f"drawtext=text='{w['word']}':"
            f"fontfile='{font_path}':"
            f"fontsize={FONT_SIZE}:"
            f"fontcolor={color}:"
            f"x=(w-text_w)/2:y={caption_y}:"
            f"enable='{enable}':"
            f"box=1:boxcolor=black@0.7:boxborderw=20:boxrounding={18}:"
            f"scale={scale_expr}:{scale_expr}"
        )

    # Join filters
    full_filter = ",".join(filter_parts)

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", full_filter,
        "-c:a", "copy",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)

    if r.returncode != 0:
        # Fallback: try simpler filter
        print("    (falling back to simple captions)")
        return add_simple_captions(video_path, segments, output_path)

    return True


def add_simple_captions(
    video_path: str,
    segments: list,
    output_path: str
) -> bool:
    """
    Add simple static captions (fallback method).
    """
    font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

    # Build filter for all segments
    filter_parts = []
    for i, seg in enumerate(segments):
        y_pos = int(HEIGHT * 0.78)
        enable = f"between(t,{seg['start']},{seg['end']})"

        # Escape text for FFmpeg
        text = seg["text"].replace("'", "\\'").replace(":", "\\:")

        filter_parts.append(
            f"drawtext=text='{text}':"
            f"fontfile='{font_path}':"
            f"fontsize={FONT_SIZE}:"
            f"fontcolor=white:"
            f"x=(w-text_w)/2:y={y_pos}:"
            f"enable='{enable}':"
            f"box=1:boxcolor=black@0.7:boxborderw=20:boxrounding=18"
        )

    full_filter = ",".join(filter_parts)

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", full_filter,
        "-c:a", "copy",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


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
