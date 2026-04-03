"""
templates.py — Template loading and validation for reels_editor.
Templates define edit styles that control captions, transitions, color grading, audio, and scene preferences.
"""

import os
import json

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")
DEFAULT_TEMPLATE = "viral"

# Ensure templates dir exists
os.makedirs(TEMPLATES_DIR, exist_ok=True)


def load_template(name: str) -> dict:
    """Load a template JSON file by name."""
    path = os.path.join(TEMPLATES_DIR, f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Template '{name}' not found at {path}")
    with open(path) as f:
        return json.load(f)


def get_template(name: str = None) -> dict:
    """Get template by name, falling back to default if not found."""
    name = name or DEFAULT_TEMPLATE
    try:
        return load_template(name)
    except FileNotFoundError:
        return load_template(DEFAULT_TEMPLATE)


def validate_template(template: dict) -> bool:
    """Validate that a template has all required fields."""
    required_sections = ["name", "caption", "transitions", "color_grade", "audio"]
    for section in required_sections:
        if section not in template:
            return False

    # Validate caption section
    caption = template.get("caption", {})
    if "theme" not in caption:
        return False

    # Validate audio section
    audio = template.get("audio", {})
    required_audio = ["music_volume", "voice_boost", "ducking_level"]
    for field in required_audio:
        if field not in audio:
            return False

    return True


def merge_with_defaults(template: dict) -> dict:
    """Fill in missing fields with defaults from the viral template."""
    defaults = get_template(DEFAULT_TEMPLATE)
    merged = json.loads(json.dumps(defaults))  # Deep copy

    # Merge top-level keys
    for key, value in template.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key].update(value)
        else:
            merged[key] = value

    return merged


def list_templates() -> list:
    """Return list of available template names."""
    if not os.path.exists(TEMPLATES_DIR):
        return [DEFAULT_TEMPLATE]
    return [f.replace(".json", "") for f in os.listdir(TEMPLATES_DIR) if f.endswith(".json")]


def get_caption_theme(template: dict) -> str:
    """Extract caption theme from template."""
    return template.get("caption", {}).get("theme", "bold")


def get_transitions(template: dict) -> list:
    """Extract transition list from template."""
    return template.get("transitions", ["cross_dissolve"])


def get_transition_duration(template: dict) -> float:
    """Extract transition duration from template."""
    return template.get("transition_duration", 0.15)


def get_audio_config(template: dict) -> dict:
    """Extract audio config from template."""
    return template.get("audio", {})


def get_color_grade(template: dict) -> dict:
    """Extract color grade settings from template."""
    return template.get("color_grade", {})


def get_scene_preferences(template: dict) -> dict:
    """Extract scene preferences from template."""
    return template.get("scene_preferences", {})
