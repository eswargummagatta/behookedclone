import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def burn_captions_pil(input_video: str, segments: list, output_path: str) -> bool:
    from config import WIDTH, HEIGHT, FONT_SIZE, KEYWORDS

    # Extract frames from video
    frames_dir = "/tmp/caption_frames"
    os.makedirs(frames_dir, exist_ok=True)

    print("  Extracting frames...")
    subprocess.run([
        "ffmpeg", "-i", input_video,
        "-vf", f"scale={WIDTH}:{HEIGHT}",
        "-r", "30",
        f"{frames_dir}/frame_%06d.png",
        "-y"
    ], capture_output=True)

    # Get all frame files
    frames = sorted([
        f for f in os.listdir(frames_dir)
        if f.endswith(".png")
    ])

    if not frames:
        print("  No frames extracted!")
        return False

    print(f"  Processing {len(frames)} frames...")

    # Try to load a font
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", FONT_SIZE)
        font_bold = ImageFont.truetype(
            "/System/Library/Fonts/Helvetica.ttc", FONT_SIZE
        )
    except:
        font = ImageFont.load_default()
        font_bold = font

    # Process each frame
    for i, fname in enumerate(frames):
        frame_time = i / 30.0
        frame_path = os.path.join(frames_dir, fname)

        img = Image.open(frame_path).convert("RGB")
        draw = ImageDraw.Draw(img)

        # Find active segment
        active_seg = None
        for seg in segments:
            if seg["start"] <= frame_time <= seg["end"]:
                active_seg = seg
                break

        if active_seg:
            text = active_seg["text"]
            words = text.split()

            # Build colored word line
            x = 60
            y = HEIGHT - 180

            # Draw shadow first
            full_text = text
            draw.text(
                (62, y + 2), full_text,
                font=font, fill=(0, 0, 0, 180)
            )

            # Draw each word with color
            cursor_x = 60
            for word in words:
                clean = word.lower().strip(".,!?'\"")
                if clean in KEYWORDS:
                    color = (255, 215, 0)   # yellow
                    f = font_bold
                else:
                    color = (255, 255, 255)  # white
                    f = font

                draw.text((cursor_x, y), word, font=f, fill=color)
                bbox = draw.textbbox((cursor_x, y), word + " ", font=f)
                cursor_x = bbox[2]

        img.save(frame_path)

    # Reassemble video
    print("  Reassembling video...")
    subprocess.run([
        "ffmpeg",
        "-r", "30",
        "-i", f"{frames_dir}/frame_%06d.png",
        "-i", input_video,
        "-map", "0:v",
        "-map", "1:a",
        "-c:v", "libx264",
        "-c:a", "copy",
        "-shortest",
        "-y", output_path
    ], capture_output=True)

    # Cleanup
    import shutil
    shutil.rmtree(frames_dir)

    if os.path.exists(output_path):
        print(f"  Captions burned: {output_path}")
        return True
    else:
        print("  Failed!")
        return False