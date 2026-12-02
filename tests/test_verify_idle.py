"""
Tests for backend/verify_idle.py (idle / no-false-trigger verification).
Uses a stub model and a temp clip — no accuracy is measured.
"""

import config as C


class StubBundle:
    """Always predicts the same word with high confidence."""

    def __init__(self, gloss="HI", conf=0.95, labels=None):
        self.labels = labels or [gloss, "OTHER"]
        self.window_t = 5

    def top_k(self, window, k=3):
        return [("HI", 0.95), ("OTHER", 0.05)][:k]


def _save_idle_clip(tmp_path, monkeypatch, n_frames=30):
    from backend import collection as COL

    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(C, "METADATA_CSV", tmp_path / "metadata.csv")
    frames = [{"hands": [], "w": 640, "h": 480, "pose": None}
              for _ in range(n_frames)]
    return COL.save_clip(COL.frames_to_clip(frames), signer_id="t1",
                         sign_id="_unknown", gloss="UNKNOWN")


def test_verify_clip_counts_triggers(tmp_path, monkeypatch):
    from backend.verify_idle import verify_clip

    path = _save_idle_clip(tmp_path, monkeypatch, n_frames=30)
    monkeypatch.setattr(C, "WINDOW_T", 5)
    monkeypatch.setattr(C, "WINDOW_STRIDE", 1)
    monkeypatch.setattr(C, "K_CONSECUTIVE", 2)

    res = verify_clip(path, StubBundle())
    assert res["frames"] == 30
    assert res["triggers"], "confident stub should fire the gate at least once"
    assert all(t["word"] == "HI" for t in res["triggers"])
    assert res["mean_latency_ms"] is not None


def test_verify_clip_silent_when_confidence_low(tmp_path, monkeypatch):
    from backend.verify_idle import verify_clip

    path = _save_idle_clip(tmp_path, monkeypatch, n_frames=30)
    monkeypatch.setattr(C, "WINDOW_T", 5)
    monkeypatch.setattr(C, "WINDOW_STRIDE", 1)

    class LowBundle(StubBundle):
        def top_k(self, window, k=3):
            return [("HI", 0.3), ("OTHER", 0.7)][:k]

    res = verify_clip(path, LowBundle())
    assert res["triggers"] == [], "below-threshold confidences must not emit"


def test_main_exits_2_without_model(tmp_path, monkeypatch):
    from backend.verify_idle import main

    monkeypatch.setattr(C, "MODEL_DIR", tmp_path / "empty-model")
    assert main([]) == 2


def test_main_exits_2_without_idle_clips(tmp_path, monkeypatch):
    from backend.verify_idle import main
    from tests.test_inference import make_bundle_dir

    # a genuinely loadable model, but no recorded clips
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    make_bundle_dir(model_dir)
    monkeypatch.setattr(C, "MODEL_DIR", model_dir)
    monkeypatch.setattr(C, "RAW_DIR", tmp_path / "raw")   # does not exist
    assert main([]) == 2


def test_main_survives_corrupt_model(tmp_path, monkeypatch):
    """Corrupt model file must fall back to 'not loaded' (exit 2), not crash."""
    import json

    from backend.verify_idle import main

    model = tmp_path / "corrupt"
    model.mkdir()
    (model / "meta.json").write_text(json.dumps({
        "model_type": "sklearn", "model_file": "m.pkl",
        "input_kind": "pooled", "labels": ["A", "B"],
        "feature_dim": 235, "window_t": 5,
    }), "utf-8")
    (model / "m.pkl").write_bytes(b"this is not a pickle")
    monkeypatch.setattr(C, "MODEL_DIR", model)
    assert main([]) == 2
