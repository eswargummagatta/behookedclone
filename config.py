import os
from dotenv import load_dotenv
load_dotenv()

# ── API Keys ───────────────────────────────────────────────────
GROQ_API_KEY    = os.getenv("GROQ_API_KEY")
PEXELS_API_KEY  = os.getenv("PEXELS_API_KEY")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY")

# ── Visual Effects ──────────────────────────────────────────────
CINEMATIC_VFX = True
VFX_INTENSITY  = 1.0
LIGHT_LEAKS    = True

# ── Video dimensions ───────────────────────────────────────────
WIDTH           = 1080
HEIGHT          = 1920
FPS             = 25

# ── Caption style ──────────────────────────────────────────────
FONT_SIZE       = 80
FONT_COLOR      = (255, 255, 255)
HIGHLIGHT_COLOR = (255, 220, 0)
SHADOW_COLOR    = (0, 0, 0)

# ── Caption pill style ─────────────────────────────────────────
PILL_BG         = (10, 10, 10, 210)
PILL_TEXT       = (255, 255, 255)
PILL_HIGHLIGHT  = (255, 220, 0)
PILL_PADDING_X  = 40
PILL_PADDING_Y  = 20
PILL_RADIUS     = 18

# ── Keywords ───────────────────────────────────────────────────
KEYWORDS = {
    "ai","agents","automation","download","plug","scale",
    "coding","code","repo","model","gpt","llm","tool","build",
    "deploy","run","launch","api","free","open","source",
    "boom","zero","copy","install","clone","github","python",
    "script","money","million","billion","startup","founder",
    "growth","revenue","profit","raised","funded","users"
}

# ── Scene types ────────────────────────────────────────────────
SCENE_FULL_FACE  = "full_face"
SCENE_SPLIT      = "split"
SCENE_FULL_BROLL = "full_broll"
SCENE_STAT_CARD  = "stat_card"
SCENE_TWEET      = "tweet"
SCENE_RAPID      = "rapid_cuts"
SCENE_SLOW_MOTION = "slow_motion"
SCENE_ZOOM_BLUR   = "zoom_blur"
SCENE_COUNTDOWN   = "countdown"
SCENE_MIRROR     = "mirror"
SCENE_GLITCH_EFFECT = "glitch_effect"
SCENE_LIGHT_LEAK = "light_leak"
SCENE_FILM_BURN  = "film_burn"
SCENE_MATCH_CUT  = "match_cut"
SCENE_LOWER_THIRD = "lower_third"

# ── Library ───────────────────────────────────────────────────
LIBRARY_DIR     = "broll_library"

# ── Audio Settings ─────────────────────────────────────────────
MUSIC_VOLUME    = 0.18
VOICE_BOOST     = 1.4
DUCKING_LEVEL   = 0.08
SFX_VOLUME      = 0.5
AUDIO_FADE      = 0.4
TRANSITION_DURATION = 0.35

# ── Beat Detection ─────────────────────────────────────────────
BEAT_DETECTION_ENABLED = True
BEAT_SENSITIVITY = 0.25
BEAT_WINDOW_SEC  = 4.0

# ── Smooth Editing Settings ─────────────────────────────────────
MIN_SCENE_DURATION = 1.5   # Minimum 1.5s per scene
MAX_SCENE_DURATION = 4.0   # Maximum 4s per scene before cutting
TRANSITION_FADE_IN = 0.15  # Fade in at start of each scene
TRANSITION_FADE_OUT = 0.15 # Fade out at end of each scene

# ── Color Grading per Scene Type ──────────────────────────────
# More punchy, cinematic grades for professional look
SCENE_GRADES = {
    "full_face":     {"contrast": 1.15,  "brightness": 1.08, "saturation": 1.15, "sharpness": 1.2},
    "split":         {"contrast": 1.2,   "brightness": 1.05,  "saturation": 1.25, "sharpness": 1.15},
    "full_broll":    {"contrast": 1.25,  "brightness": 1.12,  "saturation": 1.35, "sharpness": 1.1},
    "stat_card":     {"contrast": 1.35,  "brightness": 1.18,  "saturation": 1.45, "sharpness": 1.0},
    "tweet":         {"contrast": 1.15,  "brightness": 1.02,  "saturation": 1.0,  "sharpness": 1.1},
    "rapid_cuts":    {"contrast": 1.3,   "brightness": 1.12,  "saturation": 1.4,  "sharpness": 1.25},
    "slow_motion":   {"contrast": 1.1,   "brightness": 1.05,  "saturation": 1.1,  "sharpness": 1.0},
    "glitch_effect": {"contrast": 1.45,  "brightness": 0.95,  "saturation": 1.55, "sharpness": 1.3},
    "light_leak":    {"contrast": 1.2,   "brightness": 1.22,  "saturation": 1.3,  "sharpness": 1.0},
    "film_burn":     {"contrast": 1.15,  "brightness": 0.98,  "saturation": 0.88, "sharpness": 1.0},
    "mirror":        {"contrast": 1.05,  "brightness": 1.0,   "saturation": 1.05, "sharpness": 1.0},
    "zoom_blur":     {"contrast": 1.25,  "brightness": 1.12,  "saturation": 1.2,  "sharpness": 1.15},
}

# ── Caption Themes ─────────────────────────────────────────────
DEFAULT_CAPTION_THEME = "bold"
CAPTION_THEMES = {
    "bold": {
        "font_name": "sf_compact_rounded", "font_size": 80,
        "min_size": 48, "max_size": 100,
        "color": "#FFFFFF", "highlight": "#FFD60A",
        "shadow": True, "shadow_alpha": 0.45,
        "pill_bg": (10, 10, 10, 210), "pill_radius": 18,
        "animation": "pop", "y_position": 0.78,
        "auto_size": True, "padding_x": 40, "padding_y": 20,
    },
    "neon": {
        "font_name": "sf_compact_rounded", "font_size": 88,
        "min_size": 52, "max_size": 108,
        "color": "#00FFFF", "highlight": "#FF00FF",
        "shadow": True, "shadow_alpha": 0.6,
        "glow": True, "glow_color": "#00FFFF",
        "pill_bg": (0, 0, 0, 180), "pill_radius": 12,
        "animation": "bounce", "y_position": 0.78,
        "auto_size": True, "padding_x": 40, "padding_y": 20,
    },
    "retro": {
        "font_name": "helvetica_neue", "font_size": 72,
        "min_size": 44, "max_size": 90,
        "color": "#FFE4B5", "highlight": "#FF6B35",
        "shadow": False, "vignette": True, "grain": True,
        "pill_bg": (80, 50, 20, 200), "pill_radius": 8,
        "animation": "typewriter", "y_position": 0.82,
        "auto_size": True, "padding_x": 40, "padding_y": 20,
    },
    "minimal": {
        "font_name": "helvetica", "font_size": 64,
        "min_size": 40, "max_size": 84,
        "color": "#FFFFFF", "highlight": "#FFFFFF",
        "shadow": False, "pill_bg": (0, 0, 0, 0), "pill_radius": 0,
        "underline": True, "underline_color": "#FFD60A",
        "animation": "slide_fade", "y_position": 0.85,
        "auto_size": True, "padding_x": 20, "padding_y": 10,
    },
    "gradient": {
        "font_name": "sf_compact_rounded", "font_size": 84,
        "min_size": 50, "max_size": 104,
        "color": "#FFFFFF", "highlight": "#FFD60A",
        "gradient_start": "#FF6B6B", "gradient_end": "#4ECDC4",
        "shadow": True, "shadow_alpha": 0.3,
        "pill_bg": (0, 0, 0, 160), "pill_radius": 20,
        "animation": "pop", "y_position": 0.78,
        "auto_size": True, "padding_x": 40, "padding_y": 20,
    },
    "behooked": {
        "font_name": "sf_compact_rounded", "font_size": 85,
        "min_size": 55, "max_size": 115,
        "color": "#FFFFFF", "highlight": "#00FFFF",  # BeHooked Cyan
        "shadow": True, "shadow_alpha": 0.6,
        "pill_bg": (0, 0, 0, 185), "pill_radius": 22,
        "animation": "grouped_pop", "y_position": 0.72,
        "auto_size": True, "padding_x": 45, "padding_y": 22,
        "words_per_line": 3
    },
}

# ── Transition Defaults ─────────────────────────────────────────
DEFAULT_TRANSITION = "cross_dissolve"
TRANSITION_DURATIONS = {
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

# ── Audio Effects ────────────────────────────────────────────────
EQ_PRESETS = {
    "speech":    "eq=f=300:width_type=h:width=0.5:g=3,eq=f=3000:width_type=h:width=0.5:g=-2",
    "warm":      "eq=f=200:width_type=o:g=2,eq=f=2000:width_type=o:g=1",
    "crisp":     "eq=f=1000:width_type=o:g=2,eq=f=4000:width_type=o:g=3",
    "broadcast": "loudnorm=I=-16:TP=-1.5:LRA=11,eq=f=300:width_type=h:width=0.5:g=2",
}
REVERB_PRESETS = {
    "room":  "aecho=0.8:0.88:60:0.4",
    "hall":  "aecho=0.8:0.9:1000:0.3",
    "plate": "aecho=0.8:0.85:500:0.5",
}
DEFAULT_EQ = "speech"
DEFAULT_REVERB = "room"

# ── SFX Library ──────────────────────────────────────────────────
SFX_PATHS = {
    "whoosh":    "sfx/whoosh.wav",
    "impact":    "sfx/impact.wav",
    "glitch":    "sfx/glitch.wav",
    "transition":"sfx/transition.wav",
    "beat":      "sfx/beat.wav",
    "reveal":    "sfx/reveal.wav",
}

# ── Overlay Settings ─────────────────────────────────────────────
LOWER_THIRD_HEIGHT = 120
CTA_BUTTON_SIZE = (300, 80)
PROGRESS_BAR_HEIGHT = 6
EMOJI_SIZE = 64

# ── B-Roll Semantic Scoring ─────────────────────────────────────
BROLL_RELEVANCE_THRESHOLD = 0.6
