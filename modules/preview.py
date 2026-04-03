"""
preview.py — Preview mode for reels_editor.
Generates low-res preview of decisions before full render.
"""

import os
import subprocess
from modules.broll import get_broll
from modules.overlays import make_stat_card, make_tweet_card
from config import WIDTH, HEIGHT


def generate_preview(
    decisions: list,
    video_path: str,
    segments: list,
    output_path: str = "preview.mp4",
    max_scenes: int = 5
) -> bool:
    """
    Generate a low-res preview of first N scenes.
    Quick validation before full render.

    Args:
        decisions: list of AI director decisions
        video_path: input video path
        segments: transcript segments
        output_path: preview output path
        max_scenes: maximum scenes to preview

    Returns:
        True if preview generated successfully
    """
    print(f"\n[Preview] Building {max_scenes}-scene preview...")

    preview_decisions = decisions[:max_scenes]
    tmp_dir = "/tmp/reels_preview"
    os.makedirs(tmp_dir, exist_ok=True)

    scene_paths = []

    for i, d in enumerate(preview_decisions):
        seg = d["segment"]
        scene = d["scene"]
        start = seg["start"]
        duration = max(seg["duration"], 0.5)
        text = seg["text"]
        keyword = d.get("broll_keyword", text)

        scene_tmp = f"{tmp_dir}/scene_{i:02d}"
        os.makedirs(scene_tmp, exist_ok=True)

        # Build simple scene — just full face or full broll
        if scene == "full_face" or scene == "split":
            path = _build_preview_face(video_path, start, duration, scene_tmp)
        elif scene == "stat_card":
            path = _build_preview_stat(text, keyword, duration, d, scene_tmp)
        elif scene == "tweet":
            path = _build_preview_tweet(text, keyword, duration, d, scene_tmp)
        else:
            path = _build_preview_broll(text, keyword, duration, scene_tmp)

        if path and os.path.exists(path):
            scene_paths.append(path)

    if not scene_paths:
        print("  [Preview] No scenes built!")
        return False

    # Concatenate scenes
    list_file = f"{tmp_dir}/list.txt"
    with open(list_file, "w") as f:
        for p in scene_paths:
            f.write(f"file '{p}'\n")

    # Simple concat at low-res for speed
    cmd = [
        "ffmpeg", "-f", "concat", "-safe", "0",
        "-i", list_file,
        "-vf", f"scale={WIDTH//2}:{HEIGHT//2}",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode == 0:
        print(f"  [Preview] Saved → {output_path}")
        return True
    else:
        print(f"  [Preview] Failed: {r.stderr}")
        return False


def _build_preview_face(video_path, start, duration, tmp):
    """Build a simple face-only preview scene."""
    output = f"{tmp}/scene.mp4"
    cmd = [
        "ffmpeg", "-i", video_path,
        "-ss", str(start), "-t", str(duration),
        "-vf", f"scale={WIDTH//2}:{HEIGHT//2}",
        "-c:v", "libx264",
        "-y", output
    ]
    r = subprocess.run(cmd, capture_output=True)
    return output if r.returncode == 0 else None


def _build_preview_broll(text, keyword, duration, tmp):
    """Build a preview scene with B-roll."""
    output = f"{tmp}/scene.mp4"
    broll_path = f"{tmp}/broll.mp4"

    # Try to get B-roll
    got = get_broll(keyword, duration, broll_path, 0, WIDTH//2, HEIGHT//2)
    if not got:
        # Fallback to solid color
        cmd = [
            "ffmpeg", "-f", "lavfi",
            "-i", f"color=c=black:s={WIDTH//2}x{HEIGHT//2}:d={duration}",
            "-y", output
        ]
        r = subprocess.run(cmd, capture_output=True)
        return output if r.returncode == 0 else None

    cmd = [
        "ffmpeg", "-i", broll_path,
        "-t", str(duration),
        "-vf", f"scale={WIDTH//2}:{HEIGHT//2}",
        "-c:v", "libx264",
        "-y", output
    ]
    r = subprocess.run(cmd, capture_output=True)
    return output if r.returncode == 0 else None


def _build_preview_stat(text, keyword, duration, decision, tmp):
    """Build a preview stat card scene."""
    return _build_preview_broll(text, keyword, duration, tmp)


def _build_preview_tweet(text, keyword, duration, decision, tmp):
    """Build a preview tweet scene."""
    return _build_preview_broll(text, keyword, duration, tmp)
