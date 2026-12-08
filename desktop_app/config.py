"""User settings for VisionAssist desktop app."""
import json
from pathlib import Path
CONFIG_PATH = Path(__file__).with_name("settings.json")
DEFAULTS = {"confidence":0.40,"cooldown_seconds":5.0,"speech_rate":175,"speech_volume":1.0,"verbosity":"normal","beeps_enabled":False,"muted":False,"camera_index":0,"near_box_ratio":0.18}
def load_settings():
    try:
        return {**DEFAULTS, **json.loads(CONFIG_PATH.read_text(encoding="utf-8"))}
    except (OSError, ValueError, TypeError):
        return DEFAULTS.copy()
def save_settings(settings):
    CONFIG_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
