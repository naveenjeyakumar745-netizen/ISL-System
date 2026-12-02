"""
ISL Recognition System — Flask-SocketIO backend.

Pipeline:  browser (raw MediaPipe landmarks, 2 hands + optional pose)
        ->  features.py (single source of truth, 235-dim/frame)
        ->  sliding window (T frames, stride)
        ->  model bundle (ONNX / sklearn baseline)
        ->  majority-vote smoothing + confidence gating
        ->  sentence builder + TTS in the browser

Start:  python backend/app.py        (or python -m backend.app)
"""

from __future__ import annotations

import io
import mimetypes
import os
import sys
import time
from pathlib import Path

# Force UTF-8 output on Windows consoles
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402,F401  (kept: array utils used by extensions)
from flask import Flask, jsonify, request, send_from_directory  # noqa: E402
from flask_cors import CORS  # noqa: E402
from flask_socketio import SocketIO, emit  # noqa: E402

import config as C  # noqa: E402
from backend import collection  # noqa: E402
from backend import features as F  # noqa: E402
from backend.predictor import (  # noqa: E402
    SlidingWindowPredictor,
    WordGate,
    try_load_bundle,
)
from backend.signs import load_gloss_text, load_signs  # noqa: E402

# Correct MIME types for vendored MediaPipe ESM/WASM (offline app)
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/octet-stream", ".task")

# ── App setup ─────────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder=None)
app.config["SECRET_KEY"] = C.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB clip uploads

CORS(app, resources={r"/api/*": {"origins": "*"}})

socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="threading",
    ping_timeout=60,
    ping_interval=25,
)


@app.after_request
def add_cache_headers(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# ── Load sign list, gloss text, model ─────────────────────────────────────────
SIGNS = load_signs(C.SIGNERS_CSV)
SIGN_IDS = {s.id for s in SIGNS}
GLOSS_TEXT = load_gloss_text(C.GLOSS_TEXT_JSON, SIGNS)

MODE_8_DIR = ROOT / "backend" / "models" / "model_8"
MODE_100_DIR = ROOT / "backend" / "models" / "model_100"

# Default to 8-sign mode (or environment variable ISL_MODE)
CURRENT_MODE = os.environ.get("ISL_MODE", "8")
if CURRENT_MODE == "8" and MODE_8_DIR.exists():
    BUNDLE = try_load_bundle(MODE_8_DIR)
elif CURRENT_MODE == "100" and MODE_100_DIR.exists():
    BUNDLE = try_load_bundle(MODE_100_DIR)
else:
    BUNDLE = try_load_bundle(C.MODEL_DIR)

print(f"[config] port={C.PORT} origins={C.ALLOWED_ORIGINS} mode={CURRENT_MODE}")
print(f"[signs]  {len(SIGNS)} signs loaded from {C.SIGNERS_CSV.name}")
print(
    f"[model]  {'LOADED: ' + BUNDLE.model_type if BUNDLE else 'NOT TRAINED YET '
              f'(run: python backend/train.py)'} ({len(BUNDLE.labels) if BUNDLE else 0} classes)"
)


# ── Static / pages ────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(C.FRONTEND_DIR, "index.html")


@app.route("/collect")
def collect_page():
    return send_from_directory(C.FRONTEND_DIR, "collect.html")


@app.route("/<path:filename>")
def frontend_files(filename: str):
    return send_from_directory(C.FRONTEND_DIR, filename)


# ── JSON API ──────────────────────────────────────────────────────────────────
@app.route("/api/health")
def health():
    return jsonify(
        {
            "ok": True,
            "model_loaded": BUNDLE is not None,
            "mode": CURRENT_MODE,
            "signs": len(SIGNS),
            "classes": len(BUNDLE.labels) if BUNDLE else 0,
            "time": time.strftime("%H:%M:%S"),
        }
    )


@app.route("/api/mode", methods=["GET", "POST"])
def handle_mode():
    global CURRENT_MODE, BUNDLE
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        req_mode = str(data.get("mode", "8")).strip()
        if req_mode in ("8", "100"):
            target_dir = MODE_8_DIR if req_mode == "8" else MODE_100_DIR
            if not target_dir.exists():
                target_dir = C.MODEL_DIR
            new_bundle = try_load_bundle(target_dir)
            if new_bundle:
                BUNDLE = new_bundle
                CURRENT_MODE = req_mode
                _sessions.clear()
                socketio.emit(
                    "mode_changed",
                    {
                        "mode": CURRENT_MODE,
                        "labels": BUNDLE.labels,
                        "total": len(BUNDLE.labels),
                    },
                )
                print(f"[mode] switched to {CURRENT_MODE}-sign mode ({len(BUNDLE.labels)} classes)")
    return jsonify({
        "mode": CURRENT_MODE,
        "labels": BUNDLE.labels if BUNDLE else [],
        "total": len(BUNDLE.labels) if BUNDLE else 0,
        "available_modes": ["8", "100"],
    })


@app.route("/api/config")
def get_config():
    return jsonify(
        {
            "mode": CURRENT_MODE,
            "window_t": C.WINDOW_T,
            "stride": C.WINDOW_STRIDE,
            "confidence_threshold": C.CONFIDENCE_THRESHOLD,
            "k_consecutive": C.K_CONSECUTIVE,
            "cooldown_ms": C.COOLDOWN_MS,
            "smoothing_window": C.SMOOTHING_WINDOW,
            "pose_enabled": C.POSE_ENABLED,
            "clip_frames": C.CLIP_TARGET_FRAMES,
            "clip_min_frames": C.CLIP_MIN_FRAMES,
            "clip_max_frames": C.CLIP_MAX_FRAMES,
            "min_hand_visibility": C.COLLECT_MIN_HAND_VISIBILITY,
            "target_clips_per_sign": C.TARGET_CLIPS_PER_SIGN,
            "target_signers_per_sign": C.TARGET_SIGNERS_PER_SIGN,
            "feature_dim": F.FEATURE_DIM,
            "model_loaded": BUNDLE is not None,
            "model_type": BUNDLE.model_type if BUNDLE else None,
            "labels": BUNDLE.labels if BUNDLE else [],
        }
    )


@app.route("/api/signs")
def get_signs():
    active_labels = set(BUNDLE.labels) if BUNDLE else set()
    return jsonify(
        [
            {
                "id": s.id,
                "gloss": s.gloss,
                "type": s.type,
                "hands": s.hands,
                "category": s.category,
                "mirror_ok": s.mirror_ok,
                "notes": s.notes,
                "active": (s.gloss in active_labels) if active_labels else True,
            }
            for s in SIGNS
        ]
    )


@app.route("/api/glosses")
def get_glosses():
    return jsonify(GLOSS_TEXT)


@app.route("/api/progress")
def get_progress():
    return jsonify(collection.progress(SIGNS))


# ── Data collection ───────────────────────────────────────────────────────────
@app.route("/api/collect", methods=["POST"])
def collect_clip():
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"ok": False, "error": "JSON body required"}), 400

    frames = payload.get("frames") or []
    sign_id = str(payload.get("sign_id") or "").strip()
    signer_id = str(payload.get("signer_id") or "").strip()
    if not signer_id:
        return jsonify({"ok": False, "error": "signer_id is required"}), 400

    is_unknown = sign_id == "_unknown"
    if not is_unknown and sign_id not in SIGN_IDS:
        return jsonify({"ok": False, "error": f"unknown sign_id {sign_id!r}"}), 400

    gloss = "UNKNOWN" if is_unknown else next(
        s.gloss for s in SIGNS if s.id == sign_id
    )
    # unknown/idle clips: only the frame-count check applies (0-hand idle
    # footage is exactly what we want for the no-false-trigger class)
    required_hands = 1 if is_unknown else next(
        s.hands for s in SIGNS if s.id == sign_id
    )
    mirrored = bool(payload.get("mirrored", False))
    rows = collection.frames_to_clip(frames, frame_mirrored=mirrored)
    ok, detail = collection.quality_check(
        rows,
        required_hands=required_hands,
        min_visibility=0.0 if is_unknown else None,
    )
    if not ok:
        return jsonify({"ok": False, "error": "quality check failed",
                        "detail": detail}), 422
    assert rows is not None

    if len(rows) > C.CLIP_MAX_FRAMES:
        rows = rows[: C.CLIP_MAX_FRAMES]

    path = collection.save_clip(
        rows,
        signer_id=signer_id,
        sign_id=sign_id,
        gloss=gloss,
        lighting=str(payload.get("lighting") or ""),
        notes=str(payload.get("notes") or ""),
    )
    try:
        shown = str(path.relative_to(C.ROOT))
    except ValueError:   # data dir relocated outside the project (tests/env)
        shown = str(path)
    return jsonify(
        {
            "ok": True,
            "path": shown,
            "detail": detail,
            "gloss": gloss,
        }
    )


# ── Socket.IO: real-time recognition ──────────────────────────────────────────
_sessions: dict = {}


def _make_predictor() -> SlidingWindowPredictor:
    is_63 = getattr(BUNDLE, "feature_dim", F.FEATURE_DIM) == 63
    gate = WordGate(
        threshold=C.CONFIDENCE_THRESHOLD if not is_63 else 0.55,
        k=1 if is_63 else C.K_CONSECUTIVE,
        cooldown_ms=C.COOLDOWN_MS if not is_63 else 400,
    )
    return SlidingWindowPredictor(
        bundle=BUNDLE,
        window_t=C.WINDOW_T,
        stride=1 if is_63 else C.WINDOW_STRIDE,
        frame_mirrored=C.FRAME_MIRRORED,
        smoother_n=1 if is_63 else C.SMOOTHING_WINDOW,
        gate=gate,
    )


@socketio.on("connect")
def handle_connect():
    sid = request.sid  # type: ignore[attr-defined]
    _sessions[sid] = _make_predictor()
    print(f"[ws] client connected ({sid[:8]})")
    emit(
        "status",
        {
            "msg": "connected",
            "model_loaded": BUNDLE is not None,
            "mode": CURRENT_MODE,
            "labels": BUNDLE.labels if BUNDLE else [],
            "window_t": C.WINDOW_T,
        },
    )


@socketio.on("disconnect")
def handle_disconnect():
    sid = request.sid  # type: ignore[attr-defined]
    _sessions.pop(sid, None)
    print(f"[ws] client disconnected ({sid[:8]})")


@socketio.on("reset")
def handle_reset():
    sid = request.sid  # type: ignore[attr-defined]
    pred = _sessions.get(sid)
    if pred:
        pred.reset()
    emit("prediction", {"ready": False, "progress": 0.0, "reset": True})


@socketio.on("predict")
def handle_predict(data):
    """Frame in: {hands:[{label,landmarks}], w, h, pose?}. Prediction out."""
    sid = request.sid  # type: ignore[attr-defined]
    pred = _sessions.get(sid)
    if pred is None:
        pred = _sessions[sid] = _make_predictor()

    try:
        if not isinstance(data, dict):
            emit("prediction", {"error": "frame must be a dictionary"})
            return
        if "landmarks" in data and "hands" not in data:
            data = {
                "w": 640,
                "h": 480,
                "hands": [{"label": "Right", "landmarks": data["landmarks"]}],
            }
        elif "w" not in data or "h" not in data:
            emit("prediction", {"error": "frame must include w and h"})
            return
        result = pred.feed(data)
        if result.get("trigger"):
            result["word"] = result["trigger"]
            result["text"] = GLOSS_TEXT.get(result["trigger"], {}).get(
                "en", result["trigger"].lower()
            )
        emit("prediction", result)
    except (ValueError, TypeError, KeyError) as exc:
        emit("prediction", {"error": f"bad frame: {exc}"})
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[ERROR] predict failed: {exc}")
        emit("prediction", {"error": str(exc)})


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 62)
    print("  ISL Recognition System — backend")
    print(f"  UI:   http://localhost:{C.PORT}/")
    print(f"  Data: http://localhost:{C.PORT}/collect")
    print("=" * 62)

    import threading, webbrowser

    def _open_ui():
        time.sleep(1.2)
        webbrowser.open(f"http://127.0.0.1:{C.PORT}/")

    threading.Thread(target=_open_ui, daemon=True).start()

    socketio.run(
        app,
        host=C.HOST,
        port=C.PORT,
        debug=False,
        allow_unsafe_werkzeug=True,
    )
