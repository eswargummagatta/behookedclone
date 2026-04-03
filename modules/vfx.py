import os
import subprocess
import random
from config import WIDTH, HEIGHT

def apply_cinematic_vfx(input_path: str, output_path: str, intensity: float = 1.0) -> bool:
    """
    Apply a global cinematic look to the video:
    1. Film Grain (noise)
    2. Vignette (dark edges)
    3. Subtle Color Grade (warmer highlights)
    4. Motion Blur (if possible)
    """
    
    # ── FILTERS ──
    # grain: add soft noise
    # vignette: darkening corners
    # curves: adjust colors for cinematic look (slight S-curve)
    
    filters = [
        f"noise=alls=12:allf=t:all_seed={random.randint(1,1000)}", # Film Grain
        "vignette=PI/4", # Cinematic Vignette
        "curves=preset=vintage", # Quick color grade
        f"unsharp=5:5:0.5:5:5:0.0" # Sharpen for definition
    ]
    
    filter_complex = ",".join(filters)
    
    cmd = [
        "ffmpeg", "-i", input_path,
        "-vf", filter_complex,
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-c:a", "copy",
        "-y", output_path
    ]
    
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0

def add_light_leaks(input_path: str, output_path: str, duration: float) -> bool:
    """
    Generate dynamic, shifting light leaks (warm glows) and overlay them.
    This creates the 'BeHooked' professional aesthetic.
    """
    
    # Generate a shifting color plasma to simulate light leaks
    # We use 'mptestsrc' or 'geq' to create dynamic gradients
    cmd = [
        "ffmpeg", "-i", input_path,
        "-f", "lavfi", "-i", f"color=c=orange@0.2:s={WIDTH}x{HEIGHT}:d={duration}",
        "-f", "lavfi", "-i", f"color=c=red@0.15:s={WIDTH}x{HEIGHT}:d={duration}",
        "-filter_complex", 
        "[1:v]zoompan=z='1.5+0.1*sin(t*0.5)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920[leak1];"
        "[2:v]zoompan=z='1.4+0.2*cos(t*0.3)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920[leak2];"
        "[leak1][leak2]blend=all_mode='screen'[leaks];"
        "[0:v][leaks]blend=all_mode='lighten':all_opacity=0.4[outv]",
        "-map", "[outv]", "-map", "0:a",
        "-c:v", "libx264", "-c:a", "copy", "-y", output_path
    ]
    
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0
