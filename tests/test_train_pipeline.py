"""
Integration test: train.py -> evaluate.py on fixture clips in temp dirs.

This proves the whole training pipeline executes (windowing, signer split,
baselines, torch training, ONNX export, reports) and that evaluate.py
reproduces train.py's test numbers exactly. Fixture clips are synthetic
plumbing data in a temp tree — accuracy values are never interpreted and
nothing touches data/ or backend/models/.
"""

import json
from pathlib import Path

import numpy as np
import pytest

import config as C


TEMPLATE = np.array([
    [0.00, 0.00], [-0.05, -0.03], [-0.08, -0.07], [-0.10, -0.11], [-0.12, -0.15],
    [-0.04, -0.09], [-0.04, -0.15], [-0.04, -0.20], [-0.04, -0.24],
    [0.00, -0.10], [0.00, -0.17], [0.00, -0.23], [0.00, -0.28],
    [0.04, -0.09], [0.04, -0.15], [0.04, -0.20], [0.04, -0.24],
    [0.07, -0.08], [0.08, -0.13], [0.09, -0.17], [0.09, -0.21],
])


def _hand(cx, cy, label, rng):
    lm = np.zeros((21, 3))
    lm[:, :2] = TEMPLATE
    lm[:, 0] += cx + rng.normal(0, 0.004, 21)
    lm[:, 1] += cy + rng.normal(0, 0.004, 21)
    return {"label": label, "landmarks": lm.tolist()}


@pytest.fixture(scope="module")
def pipeline(tmp_path_factory):
    """Fixture data + train + evaluate, run once for this module."""
    from backend import collection as COL
    from backend.signs import load_signs, signs_by_id

    base = tmp_path_factory.mktemp("pipe")
    monkey = pytest.MonkeyPatch()
    monkey.setattr(C, "DATA_DIR", base / "data")
    monkey.setattr(C, "RAW_DIR", base / "data" / "raw")
    monkey.setattr(C, "METADATA_CSV", base / "data" / "metadata.csv")

    rng = np.random.default_rng(0)
    signs = {s.id: s for s in load_signs(C.SIGNERS_CSV)}
    chosen = ["001", "002"]
    for signer in ("p1", "p2", "p3"):
        for sid in chosen:
            for _ in range(4):
                frames = []
                for t in range(40):
                    jitter = 0.04 * np.sin(t / 5.0)
                    hands = [_hand(0.35 + jitter, 0.55, "Right", rng)]
                    if signs[sid].hands == 2:
                        hands.append(_hand(0.65 - jitter, 0.55, "Left", rng))
                    frames.append({"hands": hands, "w": 640, "h": 480,
                                   "pose": None})
                COL.save_clip(COL.frames_to_clip(frames), signer_id=signer,
                              sign_id=sid, gloss=signs[sid].gloss)
        for _ in range(2):                       # idle / UNKNOWN clips
            frames = [{"hands": [], "w": 640, "h": 480, "pose": None}
                      for _ in range(40)]
            COL.save_clip(COL.frames_to_clip(frames), signer_id=signer,
                          sign_id="_unknown", gloss="UNKNOWN")

    out = base / "model"
    from backend import train as T

    rc = T.main([
        "--out", str(out),
        "--window", "16",
        "--window-stride", "8",
        "--epochs", "1",
        "--aug", "0",
        "--svm-max", "300",
    ])
    yield rc, out

    monkey.undo()


def test_train_exits_zero_and_writes_artifacts(pipeline):
    rc, out = pipeline
    assert rc == 0
    for name in ("meta.json", "labels.json", "model.onnx", "splits.json",
                 "metrics.json", "report.txt", "confusion_matrix.png",
                 "baseline_rf.pkl"):
        assert (out / name).exists(), name


def test_meta_and_labels_agree_and_include_unknown(pipeline):
    _, out = pipeline
    meta = json.loads((out / "meta.json").read_text("utf-8"))
    labels = json.loads((out / "labels.json").read_text("utf-8"))["labels"]
    assert meta["labels"] == labels
    assert "UNKNOWN" in labels
    assert meta["model_type"] == "onnx"
    assert meta["feature_dim"] == 235
    assert meta["window_t"] == 16


def test_bundle_loads_and_predicts(pipeline):
    import numpy as np  # noqa: F811

    from backend.predictor import ModelBundle

    _, out = pipeline
    b = ModelBundle(out)
    win = np.zeros((16, 235), dtype=np.float32)
    proba = b.predict_proba(win)
    assert proba.shape == (len(b.labels),)
    assert np.isclose(proba.sum(), 1.0)
    assert np.all(proba >= 0)


def test_metrics_cover_protocol_requirements(pipeline):
    _, out = pipeline
    m = json.loads((out / "metrics.json").read_text("utf-8"))
    assert "serving_model" in m and "test_accuracy" in m["serving_model"]
    assert m["serving_model"]["latency"]["p95_ms"] > 0
    assert "accuracy_by_type" in m and "accuracy_by_hands" in m
    assert "top10_confused_pairs" in m
    assert "per_class" in m and "failing_signs" in m
    assert m["n_val"] > 0 and m["n_test"] > 0
    # signer independence: no signer appears in two splits
    splits = json.loads((out / "splits.json").read_text("utf-8"))
    def signers(key):
        return {entry.split("|", 1)[1] for entry in splits[key]}
    assert not (signers("train") & signers("test"))
    assert not (signers("val") & signers("test"))
    assert not (signers("train") & signers("val"))


def test_evaluate_reproduces_train_numbers(pipeline):
    _, out = pipeline
    from backend import evaluate as E

    rc = E.main(["--model-dir", str(out)])
    assert rc == 0
    eval_path = out / "eval_temporal_cnn_bigru.json"
    if not eval_path.exists():
        names = list(out.glob("eval_*.json"))
        assert names, "evaluate.py wrote no eval_*.json"
        eval_path = names[0]
    ev = json.loads(eval_path.read_text("utf-8"))
    m = json.loads((out / "metrics.json").read_text("utf-8"))
    assert ev["n_test"] == m["n_test"]
    assert ev["accuracy"] == m["serving_model"]["test_accuracy"], (
        "evaluate.py must reproduce train.py's test accuracy exactly"
    )


def test_evaluate_alternate_baseline(pipeline):
    _, out = pipeline
    from backend import evaluate as E

    rc = E.main(["--model-dir", str(out), "--alt", "baseline_rf"])
    assert rc == 0
    ev = json.loads((out / "eval_baseline_rf.json").read_text("utf-8"))
    assert ev["name"] == "baseline_rf"
    assert 0.0 <= ev["accuracy"] <= 1.0
