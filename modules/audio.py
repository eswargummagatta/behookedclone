import os
import subprocess
import tempfile
from config import (
    MUSIC_VOLUME, VOICE_BOOST, DUCKING_LEVEL,
    SFX_VOLUME, AUDIO_FADE, TRANSITION_DURATION,
    EQ_PRESETS, REVERB_PRESETS, DEFAULT_EQ, DEFAULT_REVERB
)

os.makedirs("/tmp/reels_audio", exist_ok=True)


def extract_audio(video_path: str, output_path: str) -> bool:
    """Extract audio from video file."""
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vn", "-acodec", "pcm_s16le",
        "-ar", "48000", "-ac", "2",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def boost_voice(audio_path: str, output_path: str, factor: float = 1.3) -> bool:
    """Apply volume boost to audio."""
    cmd = [
        "ffmpeg", "-i", audio_path,
        "-af", f"volume={factor}",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def get_audio_duration(audio_path: str) -> float:
    """Get duration of audio file in seconds."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except:
        return 0.0


def get_video_duration(video_path: str) -> float:
    """Get duration of video file in seconds."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except:
        return 0.0


def add_background_music(
    voice_audio: str,
    music_path: str,
    output_path: str,
    music_volume: float = MUSIC_VOLUME,
    ducking: float = DUCKING_LEVEL
) -> bool:
    """
    Mix voice audio with background music.
    Applies ducking: lowers music volume when voice is present.
    """
    voice_dur = get_audio_duration(voice_audio)
    music_dur = get_audio_duration(music_path)

    if voice_dur == 0:
        return False

    # Loop music if shorter than voice
    loop_count = max(1, int(voice_dur / music_dur) + 1)

    # Complex filter for ducking
    # When voice amplitude > threshold, reduce music volume
    duck_filter = (
        f"[1:a]aloop=loop={loop_count}:size=2e+09[music];"
        f"[0:a][music]sidechaincompress="
        f"threshold=0.01:ratio=10:attack=5:release=50:"
        f"gain={music_volume}:level_sc=off[merged]"
    )

    cmd = [
        "ffmpeg",
        "-i", voice_audio,
        "-i", music_path,
        "-filter_complex", duck_filter,
        "-map", "[merged]",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def add_background_music_simple(
    voice_audio: str,
    music_path: str,
    output_path: str,
    music_volume: float = MUSIC_VOLUME
) -> bool:
    """
    Simple mix: voice + background music at fixed volume ratio.
    No ducking, just basic mixing.
    """
    voice_dur = get_audio_duration(voice_audio)

    if voice_dur == 0:
        return False

    # Create trimmed/looped music
    music_trimmed = "/tmp/reels_audio/music_trimmed.wav"

    # Loop music to match voice duration
    cmd = [
        "ffmpeg", "-stream_loop", "-1",
        "-i", music_path,
        "-t", str(voice_dur),
        "-af", f"volume={music_volume}",
        "-y", music_trimmed
    ]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        return False

    # Mix voice and music
    cmd = [
        "ffmpeg",
        "-i", voice_audio,
        "-i", music_trimmed,
        "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=2[out]",
        "-map", "[out]",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)

    try:
        os.remove(music_trimmed)
    except:
        pass

    return r.returncode == 0


def apply_audio_fade(audio_path: str, output_path: str,
                     fade_in: float = AUDIO_FADE,
                     fade_out: float = AUDIO_FADE) -> bool:
    """Apply fade in/out to audio."""
    cmd = [
        "ffmpeg", "-i", audio_path,
        "-af", f"afade=t=in:st=0:d={fade_in},"
               f"afade=t=out:st={get_audio_duration(audio_path) - fade_out}:d={fade_out}",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_whoosh_sfx(output_path: str, duration: float = 0.3) -> bool:
    """Generate a whoosh transition sound effect."""
    # Synthesize a filtered noise burst
    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", f"brownnoise=d={duration}",
        "-af", f"highpass=f=200,lowpass=f=2000,"
               f"volume=0.5,"
               f"afade=t=in:st=0:d=0.05,"
               f"afade=t=out:st={duration - 0.1}:d=0.1",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_impact_sfx(output_path: str, duration: float = 0.2) -> bool:
    """Generate an impact/hit sound effect."""
    # Synthesize a low thump
    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", f"sine=f=80:d={duration}",
        "-af", f"volume=0.6,"
               f"afade=t=in:st=0:d=0.01,"
               f"afade=t=out:st={duration - 0.05}:d=0.05",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def add_transition_sfx(
    video_path: str,
    sfx_type: str = "whoosh",
    output_path: str = None
) -> str:
    """
    Add transition SFX at the beginning of a video clip.
    Returns path to new video with SFX, or original path if failed.
    """
    if output_path is None:
        output_path = f"/tmp/reels_audio/sfx_{os.path.basename(video_path)}"

    # Generate SFX
    sfx_path = f"/tmp/reels_audio/{sfx_type}_sfx.wav"
    if sfx_type == "whoosh":
        generate_whoosh_sfx(sfx_path, TRANSITION_DURATION)
    elif sfx_type == "impact":
        generate_impact_sfx(sfx_path, TRANSITION_DURATION)
    else:
        return video_path

    if not os.path.exists(sfx_path):
        return video_path

    # Mix SFX with video audio
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-i", sfx_path,
        "-filter_complex", f"[1:a]volume={SFX_VOLUME}[sfx];[0:a][sfx]amix=inputs=2:duration=first[out]",
        "-map", "0:v",
        "-map", "[out]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-shortest",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)

    try:
        os.remove(sfx_path)
    except:
        pass

    if r.returncode == 0:
        return output_path
    return video_path


def normalize_audio(input_path: str, output_path: str,
                    target_loudness: float = -16.0) -> bool:
    """
    Normalize audio to target loudness (LUFS).
    -16 LUFS is standard for YouTube/online video.
    """
    cmd = [
        "ffmpeg", "-i", input_path,
        "-af", f"loudnorm=I={target_loudness}:TP=-1.5:LRA=11",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def mix_all_audio(
    voice_audio: str,
    music_path: str,
    output_path: str,
    use_ducking: bool = True
) -> bool:
    """
    Complete audio mixing pipeline:
    1. Boost voice
    2. Add background music (with optional ducking)
    3. Apply final fade
    4. Normalize
    """
    boosted = "/tmp/reels_audio/voice_boosted.wav"
    mixed = "/tmp/reels_audio/voice_music_mixed.wav"
    faded = "/tmp/reels_audio/voice_faded.wav"

    # Step 1: Boost voice
    if not boost_voice(voice_audio, boosted, VOICE_BOOST):
        return False
    print("    ✓ Voice boosted")

    # Step 2: Add music
    if use_ducking:
        if not add_background_music(boosted, music_path, mixed):
            return False
        print("    ✓ Music added (with ducking)")
    else:
        if not add_background_music_simple(boosted, music_path, mixed):
            return False
        print("    ✓ Music added (simple mix)")

    # Step 3: Fade in/out
    if not apply_audio_fade(mixed, faded):
        return False
    print("    ✓ Audio faded")

    # Step 4: Normalize
    if not normalize_audio(faded, output_path):
        return False
    print("    ✓ Audio normalized")

    # Cleanup
    for f in [boosted, mixed, faded]:
        try:
            os.remove(f)
        except:
            pass

    return True


# ─────────────────────────────────────────────
# ENHANCED AUDIO FUNCTIONS
# ─────────────────────────────────────────────

def apply_eq(audio_path: str, output_path: str,
             preset: str = "speech") -> bool:
    """
    Apply EQ preset to audio via FFmpeg.
    Presets: speech, warm, crisp, broadcast
    """
    eq_str = EQ_PRESETS.get(preset, EQ_PRESETS.get(DEFAULT_EQ, ""))
    if not eq_str:
        # No EQ — just copy
        subprocess.run(["ffmpeg", "-i", audio_path, "-c", "copy", "-y", output_path],
                     capture_output=True)
        return os.path.exists(output_path)

    cmd = [
        "ffmpeg", "-i", audio_path,
        "-af", eq_str,
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def apply_reverb(audio_path: str, output_path: str,
                 preset: str = "room") -> bool:
    """
    Apply reverb preset to audio via FFmpeg.
    Presets: room, hall, plate
    """
    reverb_str = REVERB_PRESETS.get(preset, REVERB_PRESETS.get(DEFAULT_REVERB, ""))
    if not reverb_str:
        subprocess.run(["ffmpeg", "-i", audio_path, "-c", "copy", "-y", output_path],
                     capture_output=True)
        return os.path.exists(output_path)

    cmd = [
        "ffmpeg", "-i", audio_path,
        "-af", reverb_str,
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_glitch_sfx(output_path: str, duration: float = 0.15) -> bool:
    """Generate a glitch/digital noise burst transition sound."""
    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", f"anoisesrc=d={duration}:c=pink",
        "-af", f"highpass=f=500,lowpass=f=5000,"
               f"volume=0.3,tremolo=f=50:d=0.3,"
               f"afade=t=in:st=0:d=0.02,"
               f"afade=t=out:st={duration-0.03}:d=0.03",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_transition_sfx(output_path: str, duration: float = 0.2) -> bool:
    """Generate a sweep up/down transition sound."""
    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", f"sine=f=440:d={duration}",
        "-af", f"volume=0.2,"
               f"tremolo=f=2:d=0.1,"
               f"highpass=f=100,lowpass=f=8000,"
               f"afade=t=in:st=0:d=0.03,"
               f"afade=t=out:st={duration-0.05}:d=0.05,"
               f"asetrate=44100*1.5,aresample=44100",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_beat_sfx(output_path: str, duration: float = 0.1) -> bool:
    """Generate a kick drum/beat hit transition sound."""
    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", f"sine=f=60:d={duration}",
        "-af", f"volume=0.7,"
               f"aecho=0.8:0.9:30:0.3,"
               f"afade=t=in:st=0:d=0.005,"
               f"afade=t=out:st={duration-0.03}:d=0.03",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_reveal_sfx(output_path: str, duration: float = 0.3) -> bool:
    """Generate a rising tone reveal sound effect."""
    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", f"sine=f=220:d={duration}",
        "-af", f"volume=0.3,"
               f"asetrate=220*sin(t*PI/2)+220,"
               f"aresample=44100,"
               f"tremolo=f=8:d=0.2,"
               f"highpass=f=200,lowpass=f=8000,"
               f"afade=t=in:st=0:d=0.05,"
               f"afade=t=out:st={duration-0.1}:d=0.1",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0


def generate_sfx(sfx_type: str, output_path: str,
                 duration: float = 0.3) -> bool:
    """
    Generate a sound effect by type.
    Types: whoosh, impact, glitch, transition, beat, reveal
    """
    generators = {
        "whoosh":    generate_whoosh_sfx,
        "impact":    generate_impact_sfx,
        "glitch":    generate_glitch_sfx,
        "transition": generate_transition_sfx,
        "beat":      generate_beat_sfx,
        "reveal":   generate_reveal_sfx,
    }
    generator = generators.get(sfx_type, generate_whoosh_sfx)
    return generator(output_path, duration)


def get_beat_timestamps_for_cuts(beats: list, cut_times: list,
                                window: float = 0.5) -> list:
    """Align cut times to nearest beats for rhythmic editing."""
    if not beats or not cut_times:
        return cut_times

    beat_list = [b["time"] for b in beats]
    aligned = []

    for cut in cut_times:
        nearest = min(beat_list, key=lambda b: abs(b - cut))
        if abs(nearest - cut) <= window:
            aligned.append(nearest)
        else:
            aligned.append(cut)

    return aligned


def mix_audio_advanced(
    voice_path: str,
    music_path: str,
    output_path: str,
    template: dict = None,
    beats: list = None
) -> bool:
    """
    Enhanced audio mixing with beat-sync, EQ, reverb.

    Args:
        template: dict with audio config (eq, reverb, music_volume, etc.)
        beats: list of beat timestamps for beat-sync
    """
    from modules.audio import boost_voice, add_background_music
    from modules.audio import apply_audio_fade, normalize_audio

    if template is None:
        template = {}

    audio_cfg = template.get("audio", {})
    eq_preset = audio_cfg.get("eq", "speech")
    reverb_preset = audio_cfg.get("reverb", "room")
    voice_boost_val = audio_cfg.get("voice_boost", VOICE_BOOST)
    music_vol = audio_cfg.get("music_volume", MUSIC_VOLUME)
    use_ducking = audio_cfg.get("ducking_level", DUCKING_LEVEL) < 0.5

    tmp_dir = "/tmp/reels_audio_adv"
    os.makedirs(tmp_dir, exist_ok=True)

    boosted = f"{tmp_dir}/voice_boosted.wav"
    eqed = f"{tmp_dir}/voice_eq.wav"
    reverbed = f"{tmp_dir}/voice_reverb.wav"
    mixed = f"{tmp_dir}/mixed.wav"
    faded = f"{tmp_dir}/faded.wav"

    # 1. Boost voice
    boost_voice(voice_path, boosted, voice_boost_val)

    # 2. Apply EQ
    apply_eq(boosted, eqed, eq_preset)

    # 3. Apply reverb
    apply_reverb(eqed, reverbed, reverb_preset)

    # 4. Mix with music
    if music_path and os.path.exists(music_path):
        if use_ducking:
            add_background_music(reverbed, music_path, mixed,
                                  music_volume=music_vol,
                                  ducking=use_ducking)
        else:
            add_background_music_simple(reverbed, music_path, mixed,
                                        music_volume=music_vol)
    else:
        subprocess.run(["ffmpeg", "-i", reverbed, "-c", "copy", "-y", mixed],
                     capture_output=True)

    # 5. Fade
    apply_audio_fade(mixed, faded)

    # 6. Normalize
    if not normalize_audio(faded, output_path):
        # Fallback: copy
        subprocess.run(["ffmpeg", "-i", faded, "-c", "copy", "-y", output_path],
                     capture_output=True)

    # Cleanup
    for f in [boosted, eqed, reverbed, mixed, faded]:
        try:
            os.remove(f)
        except:
            pass

    return os.path.exists(output_path)
