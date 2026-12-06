"""Settings for the bird camera.

Everything lives in one YAML file (config.yaml in the data folder). The web
Settings page edits that same file, so there is only one source of truth.
Missing keys are filled from DEFAULTS, so an old config keeps working after
an update adds new settings.
"""
from __future__ import annotations

import copy
import os
import secrets
import string
import threading
from pathlib import Path

import yaml

DATA_DIR = Path(os.environ.get("BIRDCAM_DATA", Path.home() / "birdcam-data"))
CONFIG_PATH = DATA_DIR / "config.yaml"

DEFAULTS: dict = {
    "notifications": {
        "enabled": True,
        "ntfy_server": "https://ntfy.sh",
        "ntfy_topic": "",            # filled in by the installer
        "include_photo": True,
        "cooldown_minutes": 15,      # per species
        "max_per_hour": 12,          # safety cap across all species
        "quiet_hours_enabled": False,
        "quiet_start": "21:00",
        "quiet_end": "07:00",
    },
    "detection": {
        "species_confidence": 0.70,  # how sure the bird ID must be (0-1)
        "detector_confidence": 0.40, # how sure "this is a bird" must be
        "confirm_frames": 2,         # same species seen this many times...
        "confirm_window_seconds": 8, # ...within this many seconds
        "feeder_box": [0.30, 0.30, 0.70, 0.70],  # x1, y1, x2, y2 (0-1)
        "motion_sensitivity": "medium",          # low / medium / high
        "daylight_only": True,
    },
    "camera": {
        # Clockwise rotation applied to the picture: 0, 90, 180 or 270.
        # The kit's case mounts the camera with its ribbon connector at the top,
        # which turns the picture upside down, so this starts at 180.
        "rotation": 180,
    },
    "general": {
        "feeder_name": "your feeder",
        "keep_days": 60,
        "base_url": "http://birdcam.local",
        "theme": "auto",             # auto (match the device), light or dark
    },
}

_lock = threading.Lock()


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def new_topic() -> str:
    """A hard-to-guess ntfy topic. On ntfy.sh the topic name is the password."""
    alphabet = string.ascii_lowercase + string.digits
    return "birdcam-" + "".join(secrets.choice(alphabet) for _ in range(16))


def load(path: Path | None = None) -> dict:
    path = path or CONFIG_PATH
    with _lock:
        raw = {}
        if path.exists():
            raw = yaml.safe_load(path.read_text()) or {}
        _migrate(raw)
        return _merge(DEFAULTS, raw)


ROTATIONS = (0, 90, 180, 270)


def _migrate(raw: dict) -> None:
    """Upgrade settings saved by older versions."""
    cam = raw.get("camera") or {}
    if "rotate_180" in cam:  # v1.0 had a single upside-down checkbox
        old = cam.pop("rotate_180")
        cam.setdefault("rotation", 180 if old else 0)
        raw["camera"] = cam


def save(cfg: dict, path: Path | None = None) -> None:
    path = path or CONFIG_PATH
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            "# Bird camera settings. You can change these on the Settings page\n"
            "# at http://birdcam.local/settings instead of editing this file.\n"
            + yaml.safe_dump(cfg, sort_keys=False)
        )
        tmp.replace(path)  # atomic: a power cut never leaves a half-written file


def ensure_exists(path: Path | None = None) -> dict:
    cfg = load(path)
    if not cfg["notifications"]["ntfy_topic"]:
        cfg["notifications"]["ntfy_topic"] = new_topic()
    save(cfg, path)
    return cfg
