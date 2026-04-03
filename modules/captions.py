import os
from PIL import Image, ImageDraw, ImageFont
from moviepy import VideoFileClip, ImageClip, CompositeVideoClip

def get_font(size: int, bold: bool = False):
    paths = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold
        else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_pill(text: str, is_keyword: bool,
              font_size: int = 72) -> Image.Image:
    from config import PILL_BG, PILL_TEXT, PILL_HIGHLIGHT
    from config import PILL_PADDING_X, PILL_PADDING_Y, PILL_RADIUS

    font  = get_font(font_size, bold=True)
    dummy = Image.new("RGBA", (1, 1))
    d     = ImageDraw.Draw(dummy)
    bbox  = d.textbbox((0, 0), text, font=font)
    tw    = bbox[2] - bbox[0]
    th    = bbox[3] - bbox[1]

    w = tw + PILL_PADDING_X * 2
    h = th + PILL_PADDING_Y * 2

    img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Dark pill background
    draw.rounded_rectangle(
        [(0, 0), (w, h)],
        radius=PILL_RADIUS,
        fill=PILL_BG
    )

    # Text color — yellow for keywords, white for normal
    color = PILL_HIGHLIGHT if is_keyword else PILL_TEXT
    draw.text(
        (PILL_PADDING_X, PILL_PADDING_Y),
        text, font=font, fill=color
    )

    return img

def get_word_timestamps(segments: list) -> list:
    words = []
    for seg in segments:
        seg_words = seg.get("words", [])
        if seg_words:
            for w in seg_words:
                words.append({
                    "word":  w["word"].strip(),
                    "start": w["start"],
                    "end":   w["end"]
                })
        else:
            # Fallback: distribute words evenly across segment
            text_words = seg["text"].split()
            if not text_words:
                continue
            dur = seg["duration"] / len(text_words)
            for j, w in enumerate(text_words):
                words.append({
                    "word":  w.strip(),
                    "start": seg["start"] + j * dur,
                    "end":   seg["start"] + (j + 1) * dur
                })
    return words

def add_word_captions(video_clip, segments: list,
                      video_width: int, video_height: int):
    from config import KEYWORDS, FONT_SIZE

    words      = get_word_timestamps(segments)
    caption_y  = int(video_height * 0.72)
    clips      = [video_clip]

    print(f"  Adding {len(words)} word captions...")

    for word_info in words:
        word     = word_info["word"].strip(".,!?\"'")
        start    = word_info["start"]
        end      = word_info["end"]
        duration = max(end - start, 0.1)

        if not word:
            continue

        is_kw   = word.lower() in KEYWORDS
        pill    = make_pill(word, is_kw, FONT_SIZE)

        # Center horizontally
        x = (video_width - pill.width) // 2
        y = caption_y

        # Save pill as temp PNG
        tmp_path = f"/tmp/pill_{hash(word+str(start))}.png"
        pill.save(tmp_path)

        clip = (
            ImageClip(tmp_path)
            .with_start(start)
            .with_duration(duration)
            .with_position((x, y))
        )
        clips.append(clip)

    return CompositeVideoClip(clips, size=(video_width, video_height))