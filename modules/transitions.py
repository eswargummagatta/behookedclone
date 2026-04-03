import os
import subprocess
import random
from config import TRANSITION_DURATION, FPS


def cross_dissolve(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = TRANSITION_DURATION
) -> bool:
    """
    Create cross-dissolve transition between two clips.
    Outputs combined video with transition baked in.
    """
    # Get clip durations
    dur1 = get_duration(clip1_path)
    dur2 = get_duration(clip2_path)

    if dur1 == 0 or dur2 == 0:
        return False

    # Overlap duration in seconds
    overlap = min(duration, dur1 * 0.3, dur2 * 0.3)

    cmd = [
        "ffmpeg",
        "-i", clip1_path,
        "-i", clip2_path,
        "-filter_complex",
        f"[0:v][1:v]xfade=transition=fade:duration={overlap}:offset={dur1 - overlap}[v]",
        "-map", "[v]",
        "-map", "0:a?",
        "-map", "1:a?",
        "-filter_complex",
        f"[0:a][1:a]acrossfade=d={overlap}:c1=tri:c2=tri[a]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def get_duration(media_path: str) -> float:
    """Get duration of media file in seconds."""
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


def concatenate_with_transitions(
    clip_paths: list,
    output_path: str,
    transition_duration: float = TRANSITION_DURATION
) -> bool:
    """
    Concatenate multiple clips with cross-dissolve transitions.
    """
    if not clip_paths:
        return False

    if len(clip_paths) == 1:
        # Just copy single clip
        cmd = ["ffmpeg", "-i", clip_paths[0], "-c", "copy", "-y", output_path]
        r = subprocess.run(cmd, capture_output=True)
        return r.returncode == 0

    # Build filter complex for multiple clips
    inputs = []
    filter_parts = []
    audio_parts = []

    for i, path in enumerate(clip_paths):
        inputs.extend(["-i", path])
        if i > 0:
            prev_out = f"v{i-1}" if i > 1 else "0:v"
            curr_in = f"{i}:v"
            out_label = f"v{i}" if i < len(clip_paths) - 1 else "outv"

            # Calculate offset (cumulative duration minus overlaps)
            offset = sum(get_duration(clip_paths[j]) for j in range(i)) - (i * transition_duration * 0.5)

            filter_parts.append(
                f"[{prev_out}][{curr_in}]xfade=transition=fade:duration={transition_duration}:offset={offset - transition_duration}[{out_label}]"
            )

    # Audio crossfades
    for i in range(len(clip_paths) - 1):
        if i == 0:
            audio_parts.append(f"[0:a][1:a]acrossfade=d={transition_duration}:c1=tri:c2=tri[a1]")
        else:
            audio_parts.append(f"[a{i}][{i+1}:a]acrossfade=d={transition_duration}:c1=tri:c2=tri[a{i+1}]")

    final_audio = f"[a{len(clip_paths)-1}]" if len(clip_paths) > 1 else "[0:a]"

    full_filter = ";".join(filter_parts + audio_parts)

    cmd = [
        "ffmpeg",
        *inputs,
        "-filter_complex", full_filter,
        "-map", f"v{len(clip_paths)-1}" if len(clip_paths) > 1 else "[outv]",
        "-map", final_audio,
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_path
    ]

    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def smart_concat(
    clip_paths: list,
    output_path: str,
    transition_duration: float = TRANSITION_DURATION
) -> bool:
    """
    Concatenate clips - uses simple concat for speed,
    but adds transitions if clips > 1.
    """
    if not clip_paths:
        return False

    if len(clip_paths) == 1:
        cmd = ["ffmpeg", "-i", clip_paths[0], "-c", "copy", "-y", output_path]
        r = subprocess.run(cmd, capture_output=True)
        return r.returncode == 0

    # Create concat list file
    list_file = "/tmp/reels_build/concat_list.txt"
    with open(list_file, "w") as f:
        for p in clip_paths:
            f.write(f"file '{p}'\n")

    # Try with transitions first
    if concatenate_with_transitions(clip_paths, output_path, transition_duration):
        return True

    # Fallback to simple concat
    print("    (falling back to simple concat)")
    cmd = [
        "ffmpeg", "-f", "concat", "-safe", "0",
        "-i", list_file,
        "-c", "copy",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def zoom_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = TRANSITION_DURATION
) -> bool:
    """
    Zoom transition: zoom in on clip1, zoom out from clip2.
    More dynamic than simple fade.
    """
    dur1 = get_duration(clip1_path)

    cmd = [
        "ffmpeg",
        "-i", clip1_path,
        "-i", clip2_path,
        "-filter_complex",
        f"[0:v]scale=110:110,zoompan=z='min(zoom+0.05,1.2)':d={int(duration*FPS)}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'[z1];"
        f"[z1][1:v]xfade=transition=fade:duration={duration}:offset={dur1 - duration}[out]",
        "-map", "[out]",
        "-map", "0:a?",
        "-map", "1:a?",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def whip_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = TRANSITION_DURATION
) -> bool:
    """
    Whip pan transition using motion blur simulation.
    Creates a quick swipe effect.
    """
    dur1 = get_duration(clip1_path)

    # Simulate whip with directional blur and fade
    cmd = [
        "ffmpeg",
        "-i", clip1_path,
        "-i", clip2_path,
        "-filter_complex",
        f"[0:v]split[main][blur];"
        f"[blur]mestimate=scale=0.5,unsharp=5:5:-1.5:5:5:-1.5[blurred];"
        f"[main][blurred]xfade=transition=fade:duration={duration}:offset={dur1 - duration}[out]",
        "-map", "[out]",
        "-map", "0:a?",
        "-map", "1:a?",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


# ─────────────────────────────────────────────
# NEW TRANSITIONS
# ─────────────────────────────────────────────

def glitch_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = 0.12
) -> bool:
    """
    Glitch transition: RGB split + noise + horizontal displacement.
    Creates a digital glitch effect.
    """
    dur1 = get_duration(clip1_path)

    cmd = [
        "ffmpeg", "-i", clip1_path, "-i", clip2_path,
        "-filter_complex",
        f"[0:v]split=3[main][r][b];"
        f"[r]fftfilt=real='if(eq(mod(n,3),0),1,0)*0.3':imag='if(eq(mod(n,3),0),0.3,0)'[r_off];"
        f"[b]fftfilt=real='if(eq(mod(n,3),2),1,0)*0.3':imag='if(eq(mod(n,3),2),-0.3,0)'[b_off];"
        f"[main][r_off][b_off]hstack=3[rgb];"
        f"[rgb]noise=c0_str=50:c1_str=50:c2_str=50:c0_flags=random[c_noisy];"
        f"[c_noisy][1:v]xfade=transition=fade:duration={duration}:offset={dur1 - duration}[out]",
        "-map", "[out]",
        "-map", "0:a?", "-map", "1:a?",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def film_burn_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = 0.18
) -> bool:
    """
    Film burn: clip2 brightens and burns through clip1.
    Classic film transition effect.
    """
    cmd = [
        "ffmpeg", "-i", clip1_path, "-i", clip2_path,
        "-filter_complex",
        f"[1:v]eq=brightness=0.4:saturation=1.5[burn];"
        f"[0:v][burn]blend=all_expr='A+(B*A)':shortest=1[out]",
        "-map", "[out]",
        "-map", "0:a?", "-map", "1:a?",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def light_leak_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = 0.2
) -> bool:
    """
    Light leak: colored light bleeds in from edge.
    Simulates film light leak effect.
    """
    cmd = [
        "ffmpeg", "-i", clip1_path, "-i", clip2_path,
        "-filter_complex",
        f"[0:v]split=2[c1][c2];"
        f"[c1]colorchannelmixer=rr=1:rg=0.3:rb=0.2:gr=0.1:gg=0.8:gb=0.2:br=0.1:bg=0.3:bb=1[leak];"
        f"[c2][leak]xfade=transition=fade:duration={duration}[out]",
        "-map", "[out]",
        "-map", "0:a?", "-map", "1:a?",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def motion_blur_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    duration: float = 0.15
) -> bool:
    """
    Motion blur whip effect between clips.
    Creates directional blur simulating fast motion.
    """
    dur1 = get_duration(clip1_path)

    cmd = [
        "ffmpeg", "-i", clip1_path, "-i", clip2_path,
        "-filter_complex",
        f"[0:v]split=2[blur1][orig];"
        f"[blur1]crop=iw:ih/2:0:ih/2[blurred];"
        f"[orig][blurred][1:v]xfade=transition=wiperight:duration={duration}:offset={dur1 - duration}[out]",
        "-map", "[out]",
        "-map", "0:a?", "-map", "1:a?",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def speed_ramp_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    ramp_duration: float = 0.25,
    slowdown_factor: float = 0.5
) -> bool:
    """
    Speed ramp: slow-mo at end of clip1, speed-up at start of clip2.
    Creates dramatic action feel.
    """
    dur1 = get_duration(clip1_path)
    dur2 = get_duration(clip2_path)

    slow_start = max(0, dur1 - ramp_duration * 2)

    cmd = [
        "ffmpeg", "-i", clip1_path, "-i", clip2_path,
        "-filter_complex",
        f"[0:v]trim=0:{slow_start},setpts=PTS-STARTPTS[v1_pre];"
        f"[0:v]trim={slow_start}:{dur1},setpts={1/slowdown_factor}*(PTS-STARTPTS)[v1_slow];"
        f"[1:v]trim=0:{ramp_duration},setpts={slowdown_factor}*(PTS-STARTPTS)[v2_fast];"
        f"[1:v]trim={ramp_duration}:{dur2},setpts=PTS-STARTPTS[v2_rest];"
        f"[v1_pre][v1_slow][v2_fast][v2_rest]concat=n=4:v=1:a=0[outv];"
        f"[0:a]atrim=0:{slow_start}[a1_pre];"
        f"[0:a]atrim={slow_start}:{dur1},atempo={slowdown_factor}[a1_slow];"
        f"[1:a]atrim=0:{ramp_duration},atempo={1/slowdown_factor}[a2_fast];"
        f"[1:a]atrim={ramp_duration}:{dur2}[a2_rest];"
        f"[a1_pre][a1_slow][a2_fast][a2_rest]concat=n=4:v=0:a=1[outa]",
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def match_cut_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    match_geometry: bool = True
) -> bool:
    """
    Match cut: cut on similar composition between clips.
    Uses histogram matching to smooth the visual transition.
    """
    dur1 = get_duration(clip1_path)

    cmd = [
        "ffmpeg", "-i", clip1_path, "-i", clip2_path,
        "-filter_complex",
        f"[0:v][1:v]blend=all_expr='if(lt(t,{dur1-0.05}),A,B)':shortest=1[out]",
        "-map", "[out]",
        "-map", "0:a?", "-map", "1:a?",
        "-c:v", "libx264", "-c:a", "aac",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


# ─────────────────────────────────────────────
# BEAT-SYNCED TRANSITION SELECTION
# ─────────────────────────────────────────────

def select_transition_for_cut(
    previous_scene: str,
    next_scene: str,
    transition_type: str = "cross_dissolve"
) -> str:
    """
    Given scene types, select the most appropriate transition.
    """
    if previous_scene == "rapid_cuts" or next_scene == "rapid_cuts":
        return random.choice(["whip", "motion_blur", "glitch"])
    elif previous_scene in ("full_face", "split") and next_scene == "full_broll":
        return random.choice(["cross_dissolve", "light_leak"])
    elif previous_scene == "full_broll" and next_scene in ("full_face", "split"):
        return "match_cut"
    elif previous_scene == "stat_card" or next_scene == "stat_card":
        return random.choice(["glitch", "speed_ramp"])
    elif previous_scene in ("slow_motion", "zoom_blur"):
        return "film_burn"
    else:
        return transition_type


def beat_synced_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    beat_times: list,
    scene_start: float,
    transition_type: str = "cross_dissolve",
    transition_duration: float = None
) -> bool:
    """
    Select transition type and timing based on nearest beat.
    """
    if transition_duration is None:
        transition_duration = TRANSITION_DURATION

    if not beat_times:
        return _run_transition(
            clip1_path, clip2_path, output_path,
            transition_type, transition_duration
        )

    nearest_beat = min(beat_times, key=lambda b: abs(b["time"] - scene_start))
    offset = abs(nearest_beat["time"] - scene_start)

    if offset < 0.15:
        selected = select_transition_for_cut("", "", transition_type)
    else:
        selected = transition_type

    return _run_transition(
        clip1_path, clip2_path, output_path,
        selected, transition_duration
    )


def _run_transition(
    clip1_path: str,
    clip2_path: str,
    output_path: str,
    transition_type: str,
    duration: float
) -> bool:
    """Dispatch to appropriate transition function."""
    transition_map = {
        "cross_dissolve": cross_dissolve,
        "zoom": zoom_transition,
        "whip": whip_transition,
        "glitch": glitch_transition,
        "film_burn": film_burn_transition,
        "light_leak": light_leak_transition,
        "motion_blur": motion_blur_transition,
        "speed_ramp": speed_ramp_transition,
        "match_cut": match_cut_transition,
    }

    func = transition_map.get(transition_type, cross_dissolve)
    return func(clip1_path, clip2_path, output_path, duration)


# ─────────────────────────────────────────────
# TRANSITION DURATION PRESETS
# ─────────────────────────────────────────────

TRANSITION_DURANCES = {
    "cross_dissolve": 0.15,
    "zoom": 0.2,
    "whip": 0.15,
    "glitch": 0.12,
    "film_burn": 0.18,
    "light_leak": 0.2,
    "motion_blur": 0.15,
    "speed_ramp": 0.25,
    "match_cut": 0.0,
}

def get_transition_duration(transition_type: str) -> float:
    """Get default duration for a transition type."""
    return TRANSITION_DURANCES.get(transition_type, TRANSITION_DURATION)
