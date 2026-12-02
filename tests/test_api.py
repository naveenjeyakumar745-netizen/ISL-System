"""
HTTP API + Socket.IO server tests (Flask test client — no real server needed).

Covers every route's contract and the collection validation paths. Clips are
written to a temp data tree; the real data/ directory is never touched.
"""

import json

import numpy as np
import pytest

import config as C


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(C, "METADATA_CSV", tmp_path / "metadata.csv")
    import backend.app as appmod

    appmod.app.config["TESTING"] = True
    return appmod.app.test_client()


# ── Static / pages ────────────────────────────────────────────────────────────
def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"text/html" in r.content_type.encode()
    assert b"Real-Time ISL" in r.data


def test_collect_page_served(client):
    r = client.get("/collect")
    assert r.status_code == 200
    assert b"Data Collection" in r.data


def test_static_js_and_css(client):
    for path, needle in (("/app.js", b"socket"), ("/style.css", b"{")):
        r = client.get(path)
        assert r.status_code == 200, path
        assert needle in r.data, path


def test_mjs_and_wasm_mime_types(client):
    r = client.get("/vendor/mediapipe/vision_bundle.mjs")
    assert r.status_code == 200
    assert "javascript" in r.content_type
    r = client.get("/vendor/mediapipe/wasm/vision_wasm_internal.wasm")
    assert r.status_code == 200
    assert "wasm" in r.content_type


def test_unknown_path_404(client):
    assert client.get("/definitely-not-here").status_code == 404


# ── JSON API ──────────────────────────────────────────────────────────────────
def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data["ok"] is True
    assert data["signs"] == 100
    assert isinstance(data["model_loaded"], bool)


def test_config_contract(client):
    data = client.get("/api/config").get_json()
    for key in ("window_t", "stride", "confidence_threshold", "k_consecutive",
                "cooldown_ms", "smoothing_window", "feature_dim",
                "clip_frames", "min_hand_visibility", "labels",
                "model_loaded"):
        assert key in data, key
    assert data["feature_dim"] == 235
    assert data["window_t"] == C.WINDOW_T


def test_signs_endpoint_lists_100(client):
    data = client.get("/api/signs").get_json()
    assert len(data) == 100
    row = data[0]
    for key in ("id", "gloss", "type", "hands", "category", "mirror_ok"):
        assert key in row, key
    assert row["hands"] in (1, 2)
    assert row["type"] in ("static", "dynamic")


def test_glosses_endpoint(client):
    data = client.get("/api/glosses").get_json()
    assert len(data) == 100
    first = next(iter(data.values()))
    assert "en" in first and "ta" in first and "hi" in first


def test_progress_endpoint(client):
    data = client.get("/api/progress").get_json()
    assert data["signs_total"] == 100
    assert len(data["per_sign"]) == 100
    assert data["unknown_clips"] == 0
    assert "target_clips" in data


# ── POST /api/collect ─────────────────────────────────────────────────────────
W, H = 640.0, 480.0
_TEMPLATE = np.array([
    [0.00, 0.00], [-0.05, -0.03], [-0.08, -0.07], [-0.10, -0.11], [-0.12, -0.15],
    [-0.04, -0.09], [-0.04, -0.15], [-0.04, -0.20], [-0.04, -0.24],
    [0.00, -0.10], [0.00, -0.17], [0.00, -0.23], [0.00, -0.28],
    [0.04, -0.09], [0.04, -0.15], [0.04, -0.20], [0.04, -0.24],
    [0.07, -0.08], [0.08, -0.13], [0.09, -0.17], [0.09, -0.21],
])


def _hand(cx, cy, label):
    lm = np.zeros((21, 3))
    lm[:, :2] = _TEMPLATE
    lm[:, 0] += cx
    lm[:, 1] += cy
    return {"label": label, "landmarks": lm.tolist()}


def _frames(n=40, hands=("Right",)):
    return [
        {"hands": [_hand(0.5, 0.5, l) for l in hands], "w": W, "h": H,
         "pose": None}
        for _ in range(n)
    ]


def test_collect_requires_json(client):
    r = client.post("/api/collect", data="not json",
                    content_type="text/plain")
    assert r.status_code == 400


def test_collect_requires_signer(client):
    r = client.post("/api/collect", json={"sign_id": "001", "frames": []})
    assert r.status_code == 400
    assert "signer_id" in r.get_json()["error"]


def test_collect_rejects_unknown_sign(client):
    r = client.post("/api/collect", json={
        "signer_id": "t1", "sign_id": "999", "frames": _frames()})
    assert r.status_code == 400
    assert "unknown sign_id" in r.get_json()["error"]


def test_collect_rejects_short_clip(client):
    r = client.post("/api/collect", json={
        "signer_id": "t1", "sign_id": "001", "frames": _frames(5)})
    assert r.status_code == 422
    assert "too few frames" in r.get_json()["detail"]["reason"]


def test_collect_rejects_missing_hand_visibility(client):
    frames = _frames(40)
    for i in range(30):                    # hand absent in 75% of frames
        frames[i]["hands"] = []
    r = client.post("/api/collect", json={
        "signer_id": "t1", "sign_id": "001", "frames": frames})
    assert r.status_code == 422


def test_collect_saves_valid_clip(client):
    r = client.post("/api/collect", json={
        "signer_id": "t1", "sign_id": "001", "lighting": "indoor",
        "frames": _frames(40)})
    assert r.status_code == 200, r.get_json()
    data = r.get_json()
    assert data["ok"] is True
    assert data["gloss"] == "A"
    saved = C.ROOT / data["path"]
    assert saved.exists()
    assert (C.METADATA_CSV).exists()
    # a second signer contributes to progress
    client.post("/api/collect", json={
        "signer_id": "t2", "sign_id": "001", "frames": _frames(40)})
    prog = client.get("/api/progress").get_json()
    row = next(r for r in prog["per_sign"] if r["id"] == "001")
    assert row["clips"] == 2 and row["signers"] == 2


def test_collect_unknown_idle_clip_without_hands(client):
    frames = [{"hands": [], "w": W, "h": H, "pose": None} for _ in range(40)]
    r = client.post("/api/collect", json={
        "signer_id": "t1", "sign_id": "_unknown", "frames": frames})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["gloss"] == "UNKNOWN"


# ── Socket.IO ─────────────────────────────────────────────────────────────────
def test_socket_connect_status_and_warmup():
    import backend.app as appmod

    client = appmod.socketio.test_client(appmod.app)
    received = client.get_received()
    statuses = [e for e in received if e["name"] == "status"]
    assert statuses, "no status event on connect"
    payload = statuses[0]["args"][0]
    assert payload["msg"] == "connected"
    assert payload["window_t"] == C.WINDOW_T
    assert isinstance(payload["model_loaded"], bool)

    client.emit("predict", {"hands": [], "w": W, "h": H})
    received = client.get_received()
    preds = [e for e in received if e["name"] == "prediction"]
    assert preds
    out = preds[0]["args"][0]
    # without a trained model the backend says so; with one it warms up
    expected = "model not loaded" if not payload["model_loaded"] else "warming up"
    assert out["ready"] is False and out["error"] == expected
    assert out["hands"] == 0 and out["hands_warning"] is True
    assert 0 < out["progress"] < 1
    client.disconnect()


def test_socket_rejects_malformed_frame():
    import backend.app as appmod

    client = appmod.socketio.test_client(appmod.app)
    client.get_received()
    client.emit("predict", {"nope": 1})
    received = client.get_received()
    out = [e for e in received if e["name"] == "prediction"][0]["args"][0]
    assert "error" in out and "w and h" in out["error"]
    client.disconnect()


def test_socket_reset_emits_reset_flag():
    import backend.app as appmod

    client = appmod.socketio.test_client(appmod.app)
    client.get_received()
    client.emit("predict", {"hands": [], "w": W, "h": H})
    client.get_received()
    client.emit("reset")
    received = client.get_received()
    out = [e for e in received if e["name"] == "prediction"][0]["args"][0]
    assert out.get("reset") is True and out["ready"] is False
    client.disconnect()
