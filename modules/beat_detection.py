"""
beat_detection.py — Beat detection and audio analysis using librosa.
Detects beats, onsets, tempo, and energy for rhythm-synced video editing.
"""

import os
import subprocess
from config import BEAT_SENSITIVITY, FPS

_librosa_available = True
try:
    import librosa
    import numpy as np
except ImportError:
    _librosa_available = False


def is_available() -> bool:
    return _librosa_available


def detect_beats(audio_path: str, sensitivity: float = None, fps: int = None) -> dict:
    """
    Full beat analysis with onsets, tempo, beat frames.

    Returns:
        dict with keys:
        - tempo: float (beats per minute)
        - beats: list of {"time": float} — beat timestamps
        - onsets: list of {"time": float} — note onset timestamps
        - energy: list of {"time": float, "energy": float} — RMS energy over time
    """
    if not _librosa_available:
        print("  [beat_detection] librosa not available, beat sync disabled")
        return {"tempo": 120.0, "beats": [], "onsets": [], "energy": []}

    if sensitivity is None:
        sensitivity = BEAT_SENSITIVITY
    if fps is None:
        fps = FPS

    print(f"  [beat_detection] Analyzing audio (sensitivity={sensitivity})...")
    y, sr = librosa.load(audio_path, sr=None)

    # Beat tracking
    tempo, beats = librosa.beat.beat_track(
        y=y, sr=sr
    )
    if isinstance(tempo, np.ndarray):
        tempo = tempo[0]
    beat_times = librosa.frames_to_time(beats, sr=sr)
    beat_times = [float(t) for t in beat_times]

    # Onsets for precise cut alignment
    try:
        onset_frames = librosa.onset.onset_detect(y=y, sr=sr, units="time")
        onset_times = [float(t) for t in onset_frames]
    except Exception:
        onset_times = []

    # Energy envelope
    rms = librosa.feature.rms(y=y)[0]
    rms_times = librosa.times_like(rms, sr=sr)
    rms_times = [float(t) for t in rms_times]
    rms_normalized = [float(e) / (max(rms) + 1e-8) for e in rms]

    energy = [
        {"time": float(t), "energy": float(e)}
        for t, e in zip(rms_times, rms_normalized)
    ]

    result = {
        "tempo": float(tempo),
        "beats": [{"time": t} for t in beat_times],
        "onsets": [{"time": t} for t in onset_times],
        "energy": energy,
    }

    print(f"  [beat_detection] Detected {len(beat_times)} beats @ {float(tempo):.1f} BPM")
    return result


def detect_onsets(audio_path: str) -> list:
    """Detect precise note onset timestamps for cut alignment."""
    if not _librosa_available:
        return []

    y, sr = librosa.load(audio_path, sr=None)
    try:
        onset_frames = librosa.onset.onset_detect(y=y, sr=sr, units="time")
        return [float(t) for t in onset_frames]
    except Exception:
        return []


def align_cuts_to_beats(cut_times: list, beats: list, max_distance: float = 0.3) -> list:
    """
    Snap cut times to nearest beats for rhythmic editing.

    Args:
        cut_times: list of cut timestamps (floats)
        beats: list of {"time": float} beat timestamps
        max_distance: maximum distance (seconds) to snap a cut to a beat

    Returns:
        list of adjusted cut times
    """
    if not beats:
        return cut_times

    beat_list = [b["time"] for b in beats]
    aligned = []

    for cut in cut_times:
        nearest = min(beat_list, key=lambda b: abs(b - cut))
        if abs(nearest - cut) <= max_distance:
            aligned.append(nearest)
        else:
            aligned.append(cut)

    return aligned


def get_nearest_beat(time: float, beats: list) -> dict:
    """Find the nearest beat to a given time."""
    if not beats:
        return {"time": time, "distance": 0.0}

    beat_list = [b["time"] for b in beats]
    nearest = min(beat_list, key=lambda b: abs(b - time))
    return {"time": nearest, "distance": abs(nearest - time)}


def is_on_beat(time: float, beats: list, threshold: float = 0.15) -> bool:
    """Check if a time falls on or near a beat."""
    if not beats:
        return False
    return get_nearest_beat(time, beats)["distance"] <= threshold


def get_beat_strength_at(time: float, energy: list) -> float:
    """Get energy level at a specific time."""
    if not energy:
        return 0.5

    # Find nearest energy sample
    nearest = min(energy, key=lambda e: abs(e["time"] - time))
    return nearest.get("energy", 0.5)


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
