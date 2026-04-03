import os
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from modules.broll import get_broll
from modules.audio import mix_all_audio, extract_audio
from modules.overlays import make_stat_card, make_tweet_card
from modules.transitions import smart_concat
from modules.captions_unified import composite_captions_onto_video
from modules.vfx import apply_cinematic_vfx, add_light_leaks
from modules.motions import get_motion_for_context
from config import (WIDTH, HEIGHT, FPS, TRANSITION_DURATION,
                    SCENE_GRADES, TRANSITION_FADE_IN, TRANSITION_FADE_OUT,
                    CINEMATIC_VFX, LIGHT_LEAKS)

SCENE_FULL_FACE  = "full_face"
SCENE_SPLIT      = "split"
SCENE_FULL_BROLL = "full_broll"
SCENE_STAT_CARD  = "stat_card"
SCENE_TWEET      = "tweet"
SCENE_MOTION_GFX = "motion_graphic"

os.makedirs("/tmp/reels_build", exist_ok=True)


# ── Easing Functions ───────────────────────────────────────────
def ease_out_cubic(t: float) -> float:
    """Smooth ease-out cubic for natural motion."""
    return 1 - (1 - t) ** 3

def ease_in_out(t: float) -> float:
    """Smooth ease-in-out for balanced motion."""
    return t * t * (3 - 2 * t)


# ── Smart Face Crop (rule of thirds + face focus) ──────────────
def _smart_crop_face(face_img: Image.Image, target_w: int, target_h: int, head_offset: float = 0.0) -> Image.Image:
    """Crop face video frame with rule of thirds and slight zoom. head_offset: shift crop up/down (-1.0 to 1.0)"""
    # First do a standard fill crop
    raw   = face_img.convert("RGB")
    scale = max(target_w / raw.width, target_h / raw.height)
    rw    = int(raw.width * scale)
    rh    = int(raw.height * scale)
    raw   = raw.resize((rw, rh), Image.LANCZOS)
    
    # Calculate crop area with vertical offset
    left  = (rw - target_w) // 2
    # Adjust top crop based on offset (negative shifts up, positive shifts down)
    top   = int((rh - target_h) // 2 + (head_offset * target_h))
    # Clamp top to valid range
    top   = max(0, min(top, rh - target_h))
    
    canvas = raw.crop((left, top, left + target_w, top + target_h))

    # Slight zoom for more cinematic feel (95%)
    zoom_factor = 0.95
    new_w = int(target_w * zoom_factor)
    new_h = int(target_h * zoom_factor)
    left_z = (target_w - new_w) // 2
    top_z = (target_h - new_h) // 2
    canvas = canvas.crop((left_z, top_z, left_z + new_w, top_z + new_h))
    canvas = canvas.resize((target_w, target_h), Image.LANCZOS)

    return canvas


# ── Color Grading ─────────────────────────────────────────────
def _apply_color_grade(img: Image.Image, scene_type: str) -> Image.Image:
    """Apply color grade based on scene type for cinematic look."""
    grade = SCENE_GRADES.get(scene_type, SCENE_GRADES.get("full_face", {}))

    # Apply contrast
    if grade.get("contrast", 1.0) != 1.0:
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(grade.get("contrast", 1.0))

    # Apply brightness
    if grade.get("brightness", 1.0) != 1.0:
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(grade.get("brightness", 1.0))

    # Apply saturation
    if grade.get("saturation", 1.0) != 1.0:
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(grade.get("saturation", 1.0))

    # Apply sharpness for more definition
    sharpness = grade.get("sharpness", 1.0)
    if sharpness and sharpness != 1.0:
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(sharpness)

    # Apply subtle sharpen for more definition
    img = img.filter(ImageFilter.UnsharpMask(radius=1, percent=20, threshold=2))

    return img

def fill_crop(img: Image.Image, w: int, h: int) -> Image.Image:
    raw   = img.convert("RGB")
    scale = max(w / raw.width, h / raw.height)
    rw    = int(raw.width * scale)
    rh    = int(raw.height * scale)
    raw   = raw.resize((rw, rh), Image.LANCZOS)
    left  = (rw - w) // 2
    top   = (rh - h) // 2
    return raw.crop((left, top, left + w, top + h))

def extract_frames(video_path: str, start: float,
                   duration: float, fps: int,
                   out_dir: str) -> list:
    os.makedirs(out_dir, exist_ok=True)
    cmd = [
        "ffmpeg", "-i", video_path,
        "-ss", str(start), "-t", str(duration),
        "-vf", f"fps={fps}",
        "-y", f"{out_dir}/frame_%04d.png"
    ]
    subprocess.run(cmd, capture_output=True)
    return sorted([
        f"{out_dir}/{f}"
        for f in os.listdir(out_dir)
        if f.endswith(".png")
    ])

def frames_to_video(frames_dir: str, output: str,
                    rfps: int) -> bool:
    cmd = [
        "ffmpeg", "-r", str(rfps),
        "-i", f"{frames_dir}/f_%04d.png",
        "-vf", f"fps={FPS}",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-y", output
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0

def _draw_capsule_caption(draw: ImageDraw.ImageDraw, text: str,
                          w: int, h: int, y_pos: int):
    """Draw high-end capsule captions (Ali Abdaal style)."""
    from modules.captions import get_font
    font_bold = get_font(size=72, bold=True)
    
    # Calculate text layout
    bbox = draw.textbbox((0, 0), text, font=font_bold)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    
    padding_x, padding_y = 50, 30
    cap_w = tw + (padding_x * 2)
    cap_h = th + (padding_y * 2)
    
    # Center capsule
    x = (w - cap_w) // 2
    y = y_pos - cap_h
    
    # Render translucent capsule shadow
    draw.rounded_rectangle(
        [x, y, x + cap_w, y + cap_h],
        radius=cap_h // 2,
        fill=(0, 0, 0, 190)
    )
    # Render bold white text
    draw.text((x + padding_x, y + padding_y - 8), text, font=font_bold, fill=(255, 255, 255))

def build_full_face(face_video: str, text: str,
                    start: float, duration: float, 
                    _word_times, tmp: str) -> str | None:
    RFPS   = 25  # Increased from 12 for smoother output
    output = f"{tmp}/scene.mp4"
    frames = extract_frames(
        face_video, start, duration, RFPS, f"{tmp}/face"
    )
    if not frames:
        return None
    comp = f"{tmp}/comp"
    os.makedirs(comp, exist_ok=True)
    for i, fp in enumerate(frames):
        # 1. Create dark canvas for 'Floating Card' look
        canvas = Image.new("RGB", (WIDTH, HEIGHT), (10, 10, 15))
        
        face = Image.open(fp).convert("RGB")
        # 2. Render Speaker Card (Rounded corners)
        card = _smart_crop_face(face, WIDTH - 60, HEIGHT - 120) 
        card = _apply_color_grade(card, "full_face")
        canvas.paste(card, (30, 60))

        # 3. Render Capsule Caption
        draw = ImageDraw.Draw(canvas, 'RGBA')
        _draw_capsule_caption(draw, text, WIDTH, HEIGHT, HEIGHT - 150)
        
        canvas.save(f"{comp}/f_{i:04d}.png")
    return output if frames_to_video(comp, output, RFPS) else None

def build_full_broll(text: str, start: float,
                     duration: float, _word_times,
                     broll_keyword: str, index: int,
                     tmp: str, speed_ramp: bool = False) -> str | None:
    RFPS       = 25  # Smooth 25fps
    output     = f"{tmp}/scene.mp4"
    broll_path = f"{tmp}/broll.mp4"
    # Try screenshot first for AI/tech content
    from modules.screenshot import get_screenshot_visual
    got = get_screenshot_visual(text, duration, broll_path,
                                WIDTH, HEIGHT)
    if not got:
        keyword = broll_keyword or text
        got     = get_broll(keyword, duration, broll_path,
                            index, WIDTH, HEIGHT)
    if not got:
        return None
    frames = extract_frames(
        broll_path, 0, duration, RFPS, f"{tmp}/broll"
    )
    if not frames:
        return None
    comp = f"{tmp}/comp"
    os.makedirs(comp, exist_ok=True)
    for i, bf in enumerate(frames):
        broll       = Image.open(bf)
    if not broll_frames:
        return None
    comp = f"{tmp}/comp"
    os.makedirs(comp, exist_ok=True)
    for i, bp in enumerate(broll_frames):
        # 1. Create dark canvas for 'Floating Card' look
        canvas = Image.new("RGB", (WIDTH, HEIGHT), (10, 10, 15))
        
        broll = Image.open(bp).convert("RGB")
        # 2. Render B-roll Card (Rounded corners)
        card = _smart_crop_face(broll, WIDTH - 60, HEIGHT - 120)
        card = _apply_color_grade(card, "full_broll")
        canvas.paste(card, (30, 60))

        # 3. Render Capsule Caption
        draw = ImageDraw.Draw(canvas, 'RGBA')
        _draw_capsule_caption(draw, text, WIDTH, HEIGHT, HEIGHT - 150)
        
        canvas.save(f"{comp}/f_{i:04d}.png")
    return output if frames_to_video(comp, output, RFPS) else None

def build_split(face_video: str, text: str,
                start: float, duration: float,
                _word_times, broll_keyword: str,
                index: int, tmp: str,
                speed_ramp: bool = False) -> str | None:
    RFPS   = 25  # Smooth 25fps
    output = f"{tmp}/scene.mp4"
    
    # ── EXACT PLACEMENT RATIOS ──
    # Top 50% for Visuals, Bottom 50% for Speaker
    TOP_H  = int(HEIGHT * 0.48)
    GAP    = int(HEIGHT * 0.04) # Clean separation gap
    BOT_H  = HEIGHT - TOP_H - GAP

    face_frames = extract_frames(
        face_video, start, duration, RFPS, f"{tmp}/face"
    )
    if not face_frames:
        return None

    broll_path = f"{tmp}/broll.mp4"

    # Try high-end motion graphic first for top half
    got_broll = get_motion_for_context(
        broll_keyword or text, text, duration, broll_path
    )

    # Fallback to screenshot/B-roll
    if not got_broll:
        from modules.screenshot import get_screenshot_visual
        got_broll = get_screenshot_visual(text, duration, broll_path, WIDTH, TOP_H)
    if not got_broll:
        got_broll = get_broll(broll_keyword or text, duration, broll_path, index, WIDTH, TOP_H)
    
    broll_frames = []
    if got_broll:
        broll_frames = extract_frames(broll_path, 0, duration, RFPS, f"{tmp}/broll")

    comp = f"{tmp}/comp"
    os.makedirs(comp, exist_ok=True)

    for i, fp in enumerate(face_frames):
        # Create a premium dark canvas
        canvas = Image.new("RGB", (WIDTH, HEIGHT), (10, 10, 15))
        
        # 1. TOP VISUAL (With professional 'contained' look)
        if broll_frames:
            bi = min(i, len(broll_frames) - 1)
            b_frame = Image.open(broll_frames[bi])
            top_visual = _smart_crop_face(b_frame, WIDTH - 60, TOP_H - 40) # Boxed with padding
            # Add subtle rounded corners and border
            top_visual = _apply_color_grade(top_visual, "full_broll")
            canvas.paste(top_visual, (30, 20)) # Centered on top half

        # 2. BOTTOM SPEAKER (Full frame focus)
        face = Image.open(fp)
        # Higher crop to match user reference (more headroom)
        bot_speaker = _smart_crop_face(face, WIDTH, BOT_H, head_offset=0.1) 
        bot_speaker = _apply_color_grade(bot_speaker, "full_face")
        canvas.paste(bot_speaker, (0, TOP_H + GAP))

        # 3. CAPSULE CAPTIONS (Exactly at bottom of speaker card)
        draw = ImageDraw.Draw(canvas, 'RGBA')
        _draw_capsule_caption(draw, text, WIDTH, HEIGHT, HEIGHT - 100)

        canvas.save(f"{comp}/f_{i:04d}.png")

    return output if frames_to_video(comp, output, RFPS) else None

def build_stat_card(text: str, start: float,
                    duration: float, _word_times,
                    decision: dict, broll_keyword: str,
                    index: int, tmp: str) -> str | None:
    RFPS       = 25  # Smooth 25fps
    output     = f"{tmp}/scene.mp4"
    broll_path = f"{tmp}/broll.mp4"

    got    = get_broll(broll_keyword or text, duration,
                       broll_path, index, WIDTH, HEIGHT)
    frames = []
    if got:
        frames = extract_frames(
            broll_path, 0, duration, RFPS, f"{tmp}/broll"
        )

    value    = decision.get("stat_value", "100M")
    label    = decision.get("stat_label", text[:30])
    card     = make_stat_card(value, label, WIDTH - 80)
    comp     = f"{tmp}/comp"
    os.makedirs(comp, exist_ok=True)
    n_frames = max(int(duration * RFPS), 1)

    for i in range(n_frames):
        if frames:
            bi     = min(i, len(frames) - 1)
            bg     = Image.open(frames[bi])
            canvas = fill_crop(bg, WIDTH, HEIGHT)
            # Apply color grade
            canvas = _apply_color_grade(canvas, "stat_card")
            ov     = Image.new("RGBA", (WIDTH, HEIGHT),
                               (0, 0, 0, 175))
            c      = canvas.convert("RGBA")
            c.paste(ov, (0, 0), ov)
            canvas = c.convert("RGB")
        else:
            canvas = Image.new("RGB", (WIDTH, HEIGHT),
                               (10, 10, 20))

        # Slide card in with ease-out
        progress = min(i / (RFPS * 0.3), 1.0)
        progress = ease_out_cubic(progress)  # Smooth easing
        card_x   = int(-card.width + (40 + card.width) * progress)
        card_y   = int(HEIGHT * 0.28)
        canvas.paste(card, (card_x, card_y), card)
        canvas.save(f"{comp}/f_{i:04d}.png")

    return output if frames_to_video(comp, output, RFPS) else None

def build_tweet(text: str, start: float,
                duration: float, _word_times,
                decision: dict, broll_keyword: str,
                index: int, tmp: str) -> str | None:
    RFPS       = 25  # Smooth 25fps
    output     = f"{tmp}/scene.mp4"
    broll_path = f"{tmp}/broll.mp4"

    got    = get_broll(broll_keyword or text, duration,
                       broll_path, index, WIDTH, HEIGHT)
    frames = []
    if got:
        frames = extract_frames(
            broll_path, 0, duration, RFPS, f"{tmp}/broll"
        )

    author   = decision.get("tweet_author", "Tech News")
    handle   = decision.get("tweet_handle", "technews")
    tweet    = decision.get("tweet_text", text)
    card     = make_tweet_card(author, handle, tweet, WIDTH - 80)
    comp     = f"{tmp}/comp"
    os.makedirs(comp, exist_ok=True)
    n_frames = max(int(duration * RFPS), 1)

    for i in range(n_frames):
        if frames:
            bi     = min(i, len(frames) - 1)
            bg     = Image.open(frames[bi])
            canvas = fill_crop(bg, WIDTH, HEIGHT)
            # Apply color grade
            canvas = _apply_color_grade(canvas, "full_broll")
            ov     = Image.new("RGBA", (WIDTH, HEIGHT),
                               (0, 0, 0, 165))
            c      = canvas.convert("RGBA")
            c.paste(ov, (0, 0), ov)
            canvas = c.convert("RGB")
        else:
            canvas = Image.new("RGB", (WIDTH, HEIGHT),
                               (15, 20, 30))

        # Slide card up from bottom with ease-out
        progress = min(i / (RFPS * 0.3), 1.0)
        progress = ease_out_cubic(progress)  # Smooth easing
        card_y   = int(HEIGHT - card.height * progress - HEIGHT * 0.1)
        canvas.paste(card, (40, card_y), card)
        canvas.save(f"{comp}/f_{i:04d}.png")

    return output if frames_to_video(comp, output, RFPS) else None

def build_motion_graphic(text: str, duration: float,
                         keyword: str, tmp: str) -> str | None:
    """Build a high-quality motion graphic scene using Playwright rendering."""
    output = f"{tmp}/scene.mp4"
    if get_motion_for_context(keyword, text, duration, output):
        return output
    return None

def compose(decisions: list, face_video: str,
            segments: list, output_path: str,
            template: dict = None, beats: list = None,
            audio_path: str = None):

    scene_paths = []

    print("\n[Building scenes...]")
    for i, d in enumerate(decisions):
        seg      = d["segment"]
        scene    = d["scene"]
        start    = seg["start"]
        duration = max(seg["duration"], 0.5)
        text     = seg["text"]
        keyword  = d.get("broll_keyword", text)
        emotion  = d.get("emotion", "informative")

        print(f"\n  [{i+1}/{len(decisions)}] {scene}")
        print(f"  '{text[:50]}'")
        print(f"  emotion={emotion}")

        tmp = f"/tmp/reels_build/seg_{i:02d}"
        os.makedirs(tmp, exist_ok=True)

        # Add speed ramp for dramatic scenes
        speed_ramp = emotion in ("excited", "dramatic", "urgent")
        duration_effective = duration

        if scene == SCENE_FULL_FACE:
            path = build_full_face(
                face_video, text, start, duration, None, tmp
            )
        elif scene == SCENE_FULL_BROLL:
            path = build_full_broll(
                text, start, duration, None,
                keyword, i, tmp, speed_ramp=speed_ramp
            )
        elif scene == SCENE_SPLIT:
            path = build_split(
                face_video, text, start, duration,
                None, keyword, i, tmp, speed_ramp=speed_ramp
            )
        elif scene == SCENE_STAT_CARD:
            path = build_stat_card(
                text, start, duration, None,
                d, keyword, i, tmp
            )
        elif scene == SCENE_TWEET:
            path = build_tweet(
                text, start, duration, None,
                d, keyword, i, tmp
            )
        elif scene == SCENE_MOTION_GFX:
            path = build_motion_graphic(
                text, duration, keyword, tmp
            )
        else:
            path = build_full_broll(
                text, start, duration, None,
                keyword, i, tmp, speed_ramp=speed_ramp
            )

        if path and os.path.exists(path):
            # Apply speed ramp if needed
            if speed_ramp and duration >= 2.0:
                ramped_path = f"/tmp/reels_build/ramped_{i:02d}.mp4"
                if apply_speed_ramp(path, ramped_path, duration):
                    scene_paths.append(ramped_path)
                    print(f"    ✓ done with speed ramp")
                else:
                    scene_paths.append(path)
                    print(f"    ✓ done")
            else:
                scene_paths.append(path)
                print(f"    ✓ done")
        else:
            print(f"    ✗ failed — fallback to full face")
            path = build_full_face(
                face_video, start, duration, None, tmp
            )
            if path and os.path.exists(path):
                scene_paths.append(path)
                print(f"    ✓ fallback done")

    if not scene_paths:
        print("No scenes built!")
        return False

    # Concatenate with DYNAMIC transitions
    print(f"\n[Concatenating {len(scene_paths)} scenes with dynamic transitions...]")
    concat_path = "/tmp/reels_build/concat.mp4"

    # Use dynamic transitions instead of boring cross-dissolve
    if len(scene_paths) >= 2:
        # Apply varied, dynamic transitions between scenes
        if concatenate_with_dynamic_transitions(scene_paths, concat_path, decisions):
            print("  ✓ Dynamic transitions applied")
        else:
            # Fallback to simple concat
            list_file = "/tmp/reels_build/list.txt"
            with open(list_file, "w") as f:
                for p in scene_paths:
                    f.write(f"file '{p}'\n")
            subprocess.run([
                "ffmpeg", "-f", "concat", "-safe", "0",
                "-i", list_file, "-c", "copy",
                "-y", concat_path
            ], capture_output=True)
    else:
        subprocess.run(["cp", scene_paths[0], concat_path], capture_output=True)

    # Extract original audio
    print("\n[Processing audio...]")
    original_audio = "/tmp/reels_build/original_audio.wav"
    extract_audio(face_video, original_audio)

    # Mix with background music if available
    music_path = os.getenv("MUSIC_PATH")
    final_audio = "/tmp/reels_build/final_audio.wav"

    if music_path and os.path.exists(music_path):
        print(f"  Adding background music: {music_path}")
        mix_all_audio(original_audio, music_path, final_audio)
    else:
        print("  (no background music - using original audio only)")
        final_audio = original_audio

    # Add captions to concatenated video (REMOVED PER USER REQUEST)
    video_with_captions = concat_path

    # Combine video with final audio
    print("\n[Finalizing output...]")
    r = subprocess.run([
        "ffmpeg",
        "-i", video_with_captions,
        "-i", final_audio,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-shortest", "-y", output_path
    ], capture_output=True)

    if r.returncode != 0:
        print(f"\n  [ERROR] Final assembly failed (exit code {r.returncode})")
        return False
        
    # ── STEP 4: CINEMATIC VFX ─────────────────────────────────────
    if CINEMATIC_VFX:
        print("\n[Applying Cinematic VFX...]")
        raw_final = output_path.replace(".mp4", "_raw.mp4")
        os.rename(output_path, raw_final)
        
        # Apply grain and vignette
        graded = output_path.replace(".mp4", "_graded.mp4")
        if apply_cinematic_vfx(raw_final, graded):
            # Apply dynamic light leaks
            if LIGHT_LEAKS:
                dur = get_clip_duration(graded)
                if add_light_leaks(graded, output_path, dur):
                    print("    ✓ Film Grain, Vignette, and Light Leaks applied")
                else:
                    os.rename(graded, output_path)
            else:
                os.rename(graded, output_path)
        else:
            os.rename(raw_final, output_path)
            
        # Cleanup
        try: os.remove(raw_final); os.remove(graded)
        except: pass

    # Cleanup
    try:
        os.remove("/tmp/reels_build/concat.mp4")
        os.remove("/tmp/reels_build/with_captions.mp4")
    except:
        pass

    print(f"\n✓ Done! → {output_path}")
    return True


# ─────────────────────────────────────────────────────────────────
# DYNAMIC TRANSITIONS - Makes editing look professional
# ─────────────────────────────────────────────────────────────────

def concatenate_with_dynamic_transitions(
    clip_paths: list,
    output_path: str,
    decisions: list,
    default_duration: float = 0.35
) -> bool:
    """
    Concatenate clips with DYNAMIC, VARIED transitions based on scene content.
    Uses zoom, whip, glitch, film_burn etc. instead of boring cross-dissolve.
    """
    if len(clip_paths) < 2:
        return False

    import random

    # Select transition for each cut based on scene types
    transitions_used = []
    for i in range(len(clip_paths) - 1):
        prev_scene = decisions[i]["scene"] if i < len(decisions) else "full_face"
        next_scene = decisions[i + 1]["scene"] if i + 1 < len(decisions) else "full_face"
        prev_emotion = decisions[i].get("emotion", "informative") if i < len(decisions) else "informative"

        # Pick transition based on scene combo
        trans = _pick_transition(prev_scene, next_scene, prev_emotion)
        transitions_used.append(trans)
        print(f"    Transition {i+1}: {trans} ({prev_scene} → {next_scene})")

    # NORMALIZE CLIPS FIRST (Fixes FFmpeg failures)
    normalized_clips = []
    for i, path in enumerate(clip_paths):
        norm = f"/tmp/reels_build/norm_{i}.mp4"
        cmd_norm = [
            "ffmpeg", "-i", path,
            "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=25",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2",
            "-preset", "ultrafast", # Speed up normalization
            "-y", norm
        ]
        subprocess.run(cmd_norm, capture_output=True)
        normalized_clips.append(norm)

    # Build transition chain
    inputs = []
    for path in normalized_clips:
        inputs.extend(["-i", path])

    # Video XFade logic
    filter_parts = []
    current_label = "0:v"
    
    # Ensure punchy transitions always
    transitions_used = [t if t != 'fade' else random.choice(['whip', 'zoom', 'glitch']) for t in transitions_used]

    for i, trans in enumerate(transitions_used):
        next_label = f"{i+1}:v"
        out_label = f"v{i+1}" if i < len(transitions_used) - 1 else "[outv]"
        dur = _get_transition_duration(trans)
        offset = sum(get_clip_duration(normalized_clips[j]) for j in range(i + 1)) - dur
        filter_parts.append(
            f"[{current_label}][{next_label}]xfade=transition={trans}:duration={dur}:offset={max(0, offset)}[{out_label}]"
        )
        current_label = out_label

    # Simplified Audio handling for FFmpeg 8.1 stability
    # (Avoid complex acrossfade which often fails on short clips)
    audio_concat = "".join(f"[{i}:a]" for i in range(len(normalized_clips)))
    filter_parts.append(f"{audio_concat}concat=n={len(normalized_clips)}:v=0:a=1[outa]")

    full_filter = ";".join(filter_parts)

    cmd = [
        "ffmpeg",
        *inputs,
        "-filter_complex", full_filter,
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-y", output_path
    ]

    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"    Transition failed, falling back to simple concat...")
        # Emergency fallback
        list_file = "/tmp/reels_build/fallback.txt"
        with open(list_file, "w") as f:
            for p in normalized_clips: f.write(f"file '{p}'\n")
        subprocess.run(["ffmpeg", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", "-y", output_path])
        return True
    
    # MIX SFX AFTER CONCAT
    return _mix_transition_sfx(output_path, normalized_clips, transitions_used)

def _mix_transition_sfx(video_path: str, clip_paths: list, transitions: list) -> bool:
    """Inject transition SFX into the final video audio stream at the correct timestamps."""
    from modules.audio import generate_sfx
    tmp_dir = "/tmp/reels_audio_sfx"
    os.makedirs(tmp_dir, exist_ok=True)
    
    # Calculate transition points
    offsets = []
    current_time = 0
    for i in range(len(clip_paths) - 1):
        dur = get_clip_duration(clip_paths[i])
        # Transition happens at the end of the clip minus its duration
        trans_dur = _get_transition_duration(transitions[i])
        current_time += dur - (trans_dur / 2)
        offsets.append((current_time, transitions[i]))
    
    # Generate SFX files
    sfx_inputs = []
    amix_parts = ["[0:a]"]
    
    for i, (offset, trans_type) in enumerate(offsets):
        sfx_path = f"{tmp_dir}/trans_{i}.wav"
        # Map transition type to SFX type
        sfx_type = "whoosh"
        if trans_type == "glitch": sfx_type = "glitch"
        elif trans_type in ("zoom", "whip"): sfx_type = "whoosh"
        elif trans_type == "impact": sfx_type = "impact"
        
        if generate_sfx(sfx_type, sfx_path, duration=0.4):
            sfx_inputs.extend(["-i", sfx_path])
            # Use adelay to place SFX at correct offset
            amix_parts.append(f"[{len(sfx_inputs)}:a]adelay={int(offset*1000)}|{int(offset*1000)}[a{i+1}]")

    if not sfx_inputs:
        return True # Nothing to mix

    # Build filter complex for audio mixing
    # [0:a] is original video audio, [a1][a2]... are delayed SFX
    mix_filter = "".join(amix_parts[1:])
    labels = "".join(f"[a{j+1}]" for j in range(len(offsets)))
    mix_filter += f"[0:a]{labels}amix=inputs={len(offsets)+1}:duration=first:dropout_transition=2[outa]"
    
    final_video = f"{video_path}_sfx.mp4"
    cmd = [
        "ffmpeg", "-i", video_path,
        *sfx_inputs,
        "-filter_complex", mix_filter,
        "-map", "0:v", "-map", "[outa]",
        "-c:v", "copy", "-c:a", "aac",
        "-y", final_video
    ]
    
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode == 0:
        subprocess.run(["mv", final_video, video_path])
        return True
    return False


def _pick_transition(prev_scene: str, next_scene: str, emotion: str) -> str:
    """Pick the best transition based on scene types and emotion."""
    import random

    # Emotion-based overrides
    if emotion == "excited":
        return random.choice(["whip", "zoom", "glitch"])
    elif emotion == "dramatic":
        return random.choice(["film_burn", "light_leak", "slow"])

    # Scene-based selection
    if prev_scene in ("stat_card", "tweet"):
        return random.choice(["zoom", "glitch", "whip"])
    elif next_scene in ("stat_card", "tweet"):
        return random.choice(["zoom", "glitch"])
    elif prev_scene == "full_broll" and next_scene == "full_face":
        return random.choice(["fade", "light_leak", "zoom"])
    elif prev_scene == "full_face" and next_scene == "full_broll":
        return random.choice(["fade", "light_leak"])
    elif prev_scene == "split" or next_scene == "split":
        return random.choice(["fade", "whip", "zoom"])
    elif prev_scene == next_scene:
        return random.choice(["fade", "zoom"])
    else:
        # Default to more dynamic transitions
        return random.choice(["fade", "fade", "whip", "zoom"])


def _get_transition_duration(trans: str) -> float:
    """Get appropriate duration for transition type."""
    durations = {
        "fade": 0.4,
        "whip": 0.2,
        "zoom": 0.25,
        "glitch": 0.15,
        "film_burn": 0.2,
        "light_leak": 0.25,
        "slow": 0.4,
    }
    return durations.get(trans, 0.3)


def get_clip_duration(clip_path: str) -> float:
    """Get duration of a clip in seconds."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        clip_path
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except:
        return 2.0  # fallback


def apply_speed_ramp(input_path: str, output_path: str,
                    duration: float, slowdown: float = 0.65) -> bool:
    """
    Apply speed ramp: slow-mo at end of clip for dramatic effect.
    Creates a smooth slowdown without jarring frame jumps.
    """
    dur = get_clip_duration(input_path)
    if dur <= 0:
        return False

    # Slow down last portion of clip
    ramp_start = dur * 0.6  # Start slowing at 60% of clip

    cmd = [
        "ffmpeg", "-i", input_path,
        "-filter_complex",
        f"[0:v]trim=0:{ramp_start},setpts=PTS-STARTPTS[v1];"
        f"[0:v]trim={ramp_start}:{dur},setpts={1/slowdown}*(PTS-STARTPTS)[v2];"
        f"[v1][v2]concat=n=2:v=1:a=0[outv]",
        "-map", "[outv]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-y", output_path
    ]

    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


# ─────────────────────────────────────────────────────────────────
# KEN BURNS EFFECT - Adds motion to static B-roll
# ─────────────────────────────────────────────────────────────────

def apply_ken_burns(input_path: str, output_path: str,
                   duration: float, zoom_in: bool = True) -> bool:
    """
    Apply Ken Burns effect (slow zoom + pan) to a still image or static clip.
    Makes static images look cinematic.
    """
    fps = 25
    # Convert duration to frames
    total_frames = int(duration * fps)

    # Calculate zoom range
    if zoom_in:
        start_zoom = 1.0
        end_zoom = 1.15  # 15% zoom in
    else:
        start_zoom = 1.15
        end_zoom = 1.0

    # Random pan direction
    import random
    direction = random.choice(["left", "right", "center"])
    if direction == "left":
        start_x = 0.1
        end_x = 0.0
    elif direction == "right":
        start_x = 0.0
        end_x = 0.1
    else:
        start_x = 0.05
        end_x = 0.05

    cmd = [
        "ffmpeg", "-i", input_path,
        "-vf",
        f"zoompan=z='min(zoom+0.0004,{end_zoom})':"
        f"d={fps}:"
        f"x='iw/2-(iw/zoom/2)+({start_x}+({end_x}-{start_x})*t/{duration})*iw':"
        f"y='ih/2-(ih/zoom/2)':"
        f"s=1080x1920:fps={fps}",
        "-c:v", "libx264",
        "-preset", "fast",
        "-t", str(duration),
        "-y", output_path
    ]

    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0