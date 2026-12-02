"""
Central configuration for the ISL recognition system.

All runtime values are read from the process environment, optionally
seeded by a `.env` file in the project root (never committed secrets).
See `.env.example` for the full list of supported keys.
"""

import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env parser (KEY=VALUE, '#' comments, optional quotes).

    Uses setdefault so real environment variables always win.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        if key:
            os.environ.setdefault(key, val)


_load_dotenv(ROOT / ".env")


def _get(key: str, default: str) -> str:
    return os.environ.get(key, default)


def _get_int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, str(default)))
    except ValueError:
        return default


def _get_float(key: str, default: float) -> float:
    try:
        return float(os.environ.get(key, str(default)))
    except ValueError:
        return default


def _get_bool(key: str, default: bool) -> bool:
    return _get(key, "true" if default else "false").strip().lower() in (
        "1", "true", "yes", "on",
    )


# ── Server ────────────────────────────────────────────────────────────────────
HOST = _get("ISL_HOST", "0.0.0.0")
PORT = _get_int("ISL_PORT", 8080)

# Secret key: read from env. The fallback is random per-process (sessions and
# Socket.IO auth will not survive a restart, which is fine for local use).
SECRET_KEY = _get("ISL_SECRET_KEY", "") or secrets.token_hex(32)

# CORS / allowed origins — restricted to the configured origin(s) only.
ALLOWED_ORIGINS = [
    o.strip()
    for o in _get(
        "ISL_ALLOWED_ORIGINS",
        f"http://localhost:{PORT},http://127.0.0.1:{PORT}",
    ).split(",")
    if o.strip()
]

# ── Model / inference ─────────────────────────────────────────────────────────
MODEL_DIR = ROOT / _get("ISL_MODEL_DIR", "backend/models/current")
SIGNERS_CSV = ROOT / _get("ISL_SIGNS_CSV", "signs.csv")
GLOSS_TEXT_JSON = ROOT / _get("ISL_GLOSS_TEXT", "glosses_to_text.json")

# Sliding window
WINDOW_T = _get_int("ISL_WINDOW_T", 45)          # frames per window (T)
WINDOW_STRIDE = _get_int("ISL_WINDOW_STRIDE", 7)  # frames between predictions
MIN_WINDOWS_FOR_PREDICT = _get_int("ISL_MIN_WINDOWS", 2)

# Smoothing + confidence gating
CONFIDENCE_THRESHOLD = _get_float("ISL_CONF_THRESHOLD", 0.55)
K_CONSECUTIVE = _get_int("ISL_K_CONSECUTIVE", 3)          # windows before trigger
COOLDOWN_MS = _get_int("ISL_COOLDOWN_MS", 1200)           # repeat suppression
SMOOTHING_WINDOW = _get_int("ISL_SMOOTHING_WINDOW", 5)    # majority vote depth

# Feature extraction switches
POSE_ENABLED = _get_bool("ISL_POSE_ENABLED", True)
# True only if the browser sends frames that were already mirrored (we default
# to feeding RAW frames to MediaPipe, so labels stay anatomically correct).
FRAME_MIRRORED = _get_bool("ISL_FRAME_MIRRORED", False)

# ── Data collection ───────────────────────────────────────────────────────────
DATA_DIR = ROOT / _get("ISL_DATA_DIR", "data")
RAW_DIR = DATA_DIR / "raw"
METADATA_CSV = DATA_DIR / "metadata.csv"
COLLECT_MIN_HAND_VISIBILITY = _get_float("ISL_MIN_HAND_VISIBILITY", 0.80)
CLIP_TARGET_FRAMES = _get_int("ISL_CLIP_FRAMES", 45)      # T for recording
CLIP_MIN_FRAMES = _get_int("ISL_CLIP_MIN_FRAMES", 30)
CLIP_MAX_FRAMES = _get_int("ISL_CLIP_MAX_FRAMES", 60)

# Collection progress target
TARGET_CLIPS_PER_SIGN = _get_int("ISL_TARGET_CLIPS", 60)
TARGET_SIGNERS_PER_SIGN = _get_int("ISL_TARGET_SIGNERS", 5)

# ── Misc ──────────────────────────────────────────────────────────────────────
FRONTEND_DIR = ROOT / "frontend"
LOG_LEVEL = _get("ISL_LOG_LEVEL", "INFO")
